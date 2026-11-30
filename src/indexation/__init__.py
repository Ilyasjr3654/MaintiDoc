"""Pinned model revisions and persistent Qdrant/PostgreSQL/MinIO storage."""
from __future__ import annotations

import io
import json
import os
from pathlib import Path
from uuid import uuid5, NAMESPACE_URL


VISUAL_TYPES = {'page', 'figure', 'image', 'schema'}


class Encoders:
    def __init__(self, config: dict, visual_option: str | None = None, text_enabled=True):
        from sentence_transformers import SentenceTransformer
        visual_option = visual_option or config.get('selected_visual', 'multilingual_clip')
        self.config, self.visual_option = config, visual_option
        device = os.getenv('MODEL_DEVICE', 'cpu')
        t = config['text']
        self.text = SentenceTransformer(t['id'], revision=t['revision'], device=device) if text_enabled else None
        if self.text is not None:
            self.text.max_seq_length = 512
        self.openclip = OpenClipEncoder(config['xlm_clip']) if visual_option=='xlm_clip' else None
        if self.openclip is not None:
            return
        v = config[visual_option]
        # The multilingual distilled text encoder and CLIP image teacher share a space.
        self.visual_text = SentenceTransformer(v['text_id'], revision=v['text_revision'], device=device)
        # Older CLIP Sentence-Transformers modules resolve a local subfolder;
        # materialize the pinned snapshot first so its weights are present.
        from huggingface_hub import snapshot_download
        image_snapshot = snapshot_download(v['image_id'], revision=v['image_revision'],
                                           ignore_patterns=['onnx/*', 'openvino/*'])
        self.visual_image = SentenceTransformer(image_snapshot, device=device)

    def encode_text(self, texts):
        return self.text.encode(texts, normalize_embeddings=True, batch_size=4, show_progress_bar=False)

    def encode_visual_text(self, texts):
        if self.openclip is not None:
            return self.openclip.encode_visual_text(texts)
        return self.visual_text.encode(texts, normalize_embeddings=True, batch_size=4, show_progress_bar=False)

    def encode_images(self, images):
        if self.openclip is not None:
            return self.openclip.encode_images(images)
        return self.visual_image.encode(images, normalize_embeddings=True, batch_size=4, show_progress_bar=False)


class OpenClipEncoder:
    """Independent multilingual CLIP baseline for the visual benchmark."""
    def __init__(self, config):
        import open_clip
        import torch
        from huggingface_hub import hf_hub_download
        self.torch = torch
        checkpoint = hf_hub_download(config['repo_id'], 'open_clip_pytorch_model.bin', revision=config['revision'])
        self.model, _, self.preprocess = open_clip.create_model_and_transforms(
            config['model'], pretrained=checkpoint, device='cpu')
        self.model.eval()
        self.tokenizer = open_clip.get_tokenizer(config['model'])

    def encode_visual_text(self, texts):
        with self.torch.no_grad():
            vector = self.model.encode_text(self.tokenizer(texts))
            return (vector / vector.norm(dim=-1, keepdim=True)).cpu().numpy()

    def encode_images(self, images):
        with self.torch.no_grad():
            tensors = self.torch.stack([self.preprocess(image) for image in images])
            vector = self.model.encode_image(tensors)
            return (vector / vector.norm(dim=-1, keepdim=True)).cpu().numpy()


class Store:
    def __init__(self, client, text_collection='maintidoc_text', image_collection='maintidoc_image'):
        self.client, self.text_collection, self.image_collection = client, text_collection, image_collection

    def create(self, text_dim: int, image_dim: int):
        from qdrant_client import models
        for name, dim in [(self.text_collection, text_dim), (self.image_collection, image_dim)]:
            if not self.client.collection_exists(name):
                self.client.create_collection(name, vectors_config=models.VectorParams(size=dim, distance=models.Distance.COSINE))
            else:
                actual = self.client.get_collection(name).config.params.vectors.size
                if actual != dim:
                    raise ValueError(f'Dimension incompatible dans {name}; utiliser un nouvel index')

    def upsert(self, rows, vectors, visual=False):
        from qdrant_client import models
        name = self.image_collection if visual else self.text_collection
        self.client.upsert(name, points=[models.PointStruct(
            id=str(uuid5(NAMESPACE_URL, row['element_id'])), vector=vector.tolist() if hasattr(vector, 'tolist') else vector,
            payload=row) for row, vector in zip(rows, vectors)], wait=True)

    def search(self, vector, user, *, visual=False, limit=10):
        from acces import group_filter
        name = self.image_collection if visual else self.text_collection
        result = self.client.query_points(collection_name=name,
            query=vector.tolist() if hasattr(vector, 'tolist') else vector,
            query_filter=group_filter(user), limit=limit, with_payload=True)
        return [dict(p.payload, score=p.score) for p in result.points]


class Objects:
    def __init__(self):
        from minio import Minio
        self.client = Minio(os.environ['MINIO_ENDPOINT'], access_key=os.environ['MINIO_ROOT_USER'],
                            secret_key=os.environ['MINIO_ROOT_PASSWORD'], secure=os.getenv('MINIO_SECURE', 'false') == 'true')
        self.bucket = os.getenv('MINIO_BUCKET', 'maintidoc')

    def put(self, key, path):
        if not self.client.bucket_exists(self.bucket):
            self.client.make_bucket(self.bucket)
        self.client.fput_object(self.bucket, key, str(path))

    def get(self, key):
        response = self.client.get_object(self.bucket, key)
        try:
            return response.read()
        finally:
            response.close()
            response.release_conn()


class Metadata:
    def __init__(self):
        import psycopg
        self.conn = psycopg.connect(os.environ['POSTGRES_DSN'])
        self.conn.execute('CREATE TABLE IF NOT EXISTS elements (element_id TEXT PRIMARY KEY, payload JSONB NOT NULL)')
        self.conn.execute('CREATE TABLE IF NOT EXISTS index_runs (run_id TEXT PRIMARY KEY, manifest JSONB NOT NULL)')
        self.conn.commit()

    def upsert(self, rows):
        from psycopg.types.json import Jsonb
        with self.conn.cursor() as cur:
            cur.executemany('INSERT INTO elements VALUES (%s, %s) ON CONFLICT (element_id) DO UPDATE SET payload=EXCLUDED.payload',
                            [(r['element_id'], Jsonb(r)) for r in rows])
        self.conn.commit()

    def get(self, element_id):
        row = self.conn.execute('SELECT payload FROM elements WHERE element_id=%s', (element_id,)).fetchone()
        return row[0] if row else None


def index_elements(elements, output: Path, encoders, store: Store, metadata, objects):
    from PIL import Image
    texts = [e for e in elements if e['type_element'] not in VISUAL_TYPES]
    visuals = [e for e in elements if e['type_element'] in VISUAL_TYPES]
    if not texts or not visuals:
        raise ValueError('Le corpus doit fournir texte et images')
    tv = encoders.encode_text([r['text'] for r in texts])
    images = [Image.open(output / r['asset_key']).convert('RGB') for r in visuals]
    iv = encoders.encode_images(images)
    store.create(len(tv[0]), len(iv[0]))
    # Upload private objects and metadata before exposing references in Qdrant.
    for key in sorted({r['asset_key'] for r in elements}):
        objects.put(key, output / key)
    metadata.upsert(elements)
    for start in range(0, len(texts), 64):
        store.upsert(texts[start:start+64], tv[start:start+64])
    for start in range(0, len(visuals), 64):
        store.upsert(visuals[start:start+64], iv[start:start+64], visual=True)
    return {'text_elements': len(texts), 'visual_elements': len(visuals)}
