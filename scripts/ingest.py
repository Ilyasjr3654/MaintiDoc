"""One entry point: extract, OCR, persist and index the inventory corpus."""
import _bootstrap
import argparse
import json
import os
import time
import uuid
from pathlib import Path

from ingestion import extract


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--corpus', type=Path, default=Path('corpus'))
    parser.add_argument('--output', type=Path, default=Path('work'))
    parser.add_argument('--ocr', choices=['tesseract', 'easyocr'], default='tesseract')
    parser.add_argument('--extract-only', action='store_true')
    args = parser.parse_args()
    start = time.perf_counter()
    elements = extract(args.corpus, args.output, args.ocr)
    manifest = {'status': 'extracted', 'elements': len(elements), 'ocr': args.ocr,
                'elapsed_seconds': time.perf_counter() - start}
    if not args.extract_only:
        import yaml
        from qdrant_client import QdrantClient
        from indexation import Encoders, Store, Metadata, Objects, index_elements
        config = yaml.safe_load(Path('config/modeles.lock.yaml').read_text(encoding='utf-8'))
        if config['text']['revision'] == 'main':
            raise ValueError('Resolve model revisions before indexing')
        encoders = Encoders(config)
        # Each complete run has new collections; old documents cannot linger after ACL changes.
        run_id = uuid.uuid4().hex[:12]
        names = {'text': f'maintidoc_text_{run_id}', 'image': f'maintidoc_image_{run_id}'}
        store = Store(QdrantClient(url=os.environ['QDRANT_URL']), names['text'], names['image'])
        metadata, objects = Metadata(), Objects()
        manifest.update(index_elements(elements, args.output, encoders, store, metadata, objects))
        for row in __import__('ingestion').load_inventory(args.corpus):
            objects.put('originals/' + row['document_id'] + '.pdf', args.corpus / row['fichier'])
        manifest.update(status='indexed', models=config, collections=names,
                        elapsed_seconds=time.perf_counter() - start)
        # Atomic activation only after all storage and index writes succeed.
        temp = args.output / 'index_manifest.tmp'
        temp.write_text(json.dumps(manifest, indent=2), encoding='utf-8')
        temp.replace(args.output / 'index_manifest.json')
    else:
        (args.output / 'extraction_manifest.json').write_text(json.dumps(manifest, indent=2), encoding='utf-8')
    print(json.dumps(manifest, indent=2))


if __name__ == '__main__':
    main()
