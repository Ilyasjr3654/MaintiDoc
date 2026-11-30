"""L2 retrieval API. All object bytes pass through authenticated authorization."""
import io
import os
from functools import lru_cache
from pathlib import Path

from fastapi import FastAPI, Depends, File, Form, HTTPException, UploadFile
from fastapi.responses import Response
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from PIL import Image, UnidentifiedImageError

from acces import authenticate, AccessDenied, require_access

app = FastAPI(title='MaintiDoc L2', version='0.2.0')
bearer = HTTPBearer()


def identity(credentials: HTTPAuthorizationCredentials = Depends(bearer)):
    try:
        return authenticate(credentials.credentials)
    except AccessDenied as exc:
        raise HTTPException(401, str(exc))


@lru_cache
def runtime():
    import json
    import yaml
    from qdrant_client import QdrantClient
    from indexation import Encoders, Store, Metadata, Objects
    from recherche import Search
    config = yaml.safe_load(Path('config/modeles.lock.yaml').read_text(encoding='utf-8'))
    encoder = Encoders(config)
    manifest = json.loads(Path('work/index_manifest.json').read_text(encoding='utf-8'))
    names = manifest['collections']
    return Search(encoder, Store(QdrantClient(url=os.environ['QDRANT_URL']), names['text'], names['image'])), Metadata(), Objects()


@app.get('/health')
def health():
    return {'status': 'alive', 'retrieval_ready': Path('work/index_manifest.json').is_file()}


@app.post('/search')
async def search(question: str = Form(..., min_length=1, max_length=2000),
                 mode: str = Form('multimodal'), photo: UploadFile | None = File(None), user=Depends(identity)):
    if mode not in {'text', 'multimodal'}:
        raise HTTPException(422, 'Mode inconnu')
    image = None
    if photo:
        data = await photo.read(10 * 1024 * 1024 + 1)
        if len(data) > 10 * 1024 * 1024:
            raise HTTPException(413, 'Image limitee a 10 Mo')
        try:
            image = Image.open(io.BytesIO(data))
            if image.width * image.height > 20_000_000:
                raise HTTPException(413, 'Image trop grande')
            image = image.convert('RGB')
        except (UnidentifiedImageError, Image.DecompressionBombError):
            raise HTTPException(422, 'Image invalide')
    engine, _, _ = runtime()
    try:
        return {'results': engine.run(question, user, image, mode), 'mode': mode}
    except AccessDenied:
        raise HTTPException(403, 'Acces refuse')


@app.get('/elements/{element_id}/image')
def image(element_id: str, user=Depends(identity)):
    _, metadata, objects = runtime()
    row = metadata.get(element_id)
    # Same response for missing and forbidden: no metadata leakage.
    try:
        require_access(user, row or {})
    except AccessDenied:
        raise HTTPException(403, 'Acces refuse')
    return Response(objects.get(row['asset_key']), media_type='image/png',
                    headers={'Cache-Control': 'no-store'})


@app.get('/elements/{element_id}/document')
def document(element_id: str, user=Depends(identity)):
    _, metadata, objects = runtime()
    row = metadata.get(element_id)
    try:
        require_access(user, row or {})
    except AccessDenied:
        raise HTTPException(403, 'Acces refuse')
    return Response(objects.get('originals/' + row['document_id'] + '.pdf'),
                    media_type='application/pdf', headers={'Cache-Control': 'no-store'})
