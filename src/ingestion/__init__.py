"""Inventory-driven PDF, OCR, table and visual ingestion."""
from __future__ import annotations

import csv
import hashlib
import json
import re
from pathlib import Path


def load_inventory(corpus: Path) -> list[dict]:
    root = corpus.resolve()
    with (root / 'inventaire.csv').open(encoding='utf-8-sig', newline='') as handle:
        rows = list(csv.DictReader(handle))
    seen = set()
    for row in rows:
        ident = row['document_id']
        if not re.fullmatch(r'[a-z0-9_]+', ident) or ident in seen:
            raise ValueError(f'Identifiant invalide ou duplique : {ident}')
        seen.add(ident)
        source = (root / row['fichier']).resolve()
        if not source.is_relative_to(root) or not source.is_file():
            raise ValueError(f'Fichier absent ou hors corpus : {ident}')
        if not row['groupe_acces'].strip():
            raise ValueError(f'Groupes manquants : {ident}')
    listed = {(root / row['fichier']).resolve() for row in rows}
    actual = {p.resolve() for p in (root / 'documents').rglob('*.pdf')}
    if listed != actual:
        raise ValueError('Les fichiers et inventaire ne correspondent pas')
    return rows


def split_text(text: str, size: int = 1200, overlap: int = 180) -> list[str]:
    """Bounded page-local segments, prioritizing paragraph/line boundaries."""
    if size <= overlap or overlap < 0:
        raise ValueError('Taille > chevauchement >= 0 requis')
    text = text.strip()
    result, start = [], 0
    while start < len(text):
        end = min(start + size, len(text))
        if end < len(text):
            cut = max(text.rfind('\n\n', start + size // 2, end),
                      text.rfind('\n', start + size // 2, end))
            if cut > start:
                end = cut
        result.append(text[start:end].strip())
        if end == len(text):
            break
        start = max(start + 1, end - overlap)
    return [s for s in result if s]


class OCR:
    def __init__(self, name: str = 'tesseract'):
        self.name, self.reader = name, None

    def read(self, image):
        if self.name == 'tesseract':
            import pytesseract
            import os
            if os.getenv('TESSERACT_CMD'):
                pytesseract.pytesseract.tesseract_cmd = os.environ['TESSERACT_CMD']
            return pytesseract.image_to_string(image, lang='fra+eng', config='--psm 6')
        if self.name == 'easyocr':
            import easyocr
            import numpy as np
            if self.reader is None:
                self.reader = easyocr.Reader(['fr', 'en'], gpu=False)
            return '\n'.join(self.reader.readtext(np.asarray(image), detail=0))
        raise ValueError(f'OCR inconnu : {self.name}')


def extract(corpus: Path, output: Path, ocr_name: str = 'tesseract') -> list[dict]:
    import pymupdf
    from PIL import Image
    import io
    rows = load_inventory(corpus)
    output.mkdir(parents=True, exist_ok=True)
    assets = output / 'assets'
    assets.mkdir(exist_ok=True)
    ocr, elements = OCR(ocr_name), []
    for row in rows:
        source = corpus / row['fichier']
        with pymupdf.open(source) as document:
            for page_no, page in enumerate(document, 1):
                meta = {
                    'document_id': row['document_id'], 'titre': row['titre'],
                    'version': row['version'], 'page': page_no,
                    'equipement_id': row['equipement_id'],
                    'famille': row['famille_equipement'],
                    'groupes_acces': [s.strip() for s in row['groupe_acces'].split(';') if s.strip()],
                    'source_file': row['fichier'],
                    'source_sha256': hashlib.sha256(source.read_bytes()).hexdigest(),
                }
                prefix = f"{row['document_id']}_p{page_no:03}"
                page_image = page.get_pixmap(matrix=pymupdf.Matrix(1.5, 1.5), alpha=False)
                page_path = assets / f'{prefix}_page.png'
                page_image.save(page_path)
                text = page.get_text('text', sort=True).strip()
                scanned = row['format'] == 'pdf_scanne' or not text
                if scanned:
                    text = ocr.read(Image.open(page_path).convert('RGB')).strip()
                    if not text:
                        raise ValueError(f'OCR vide : {prefix}')
                for n, segment in enumerate(split_text(text), 1):
                    elements.append(dict(meta, element_id=f'{prefix}_text{n:03}',
                                         type_element='ocr' if scanned else 'text', text=segment,
                                         asset_key=f'assets/{page_path.name}'))
                # Tables stay intact; page-bounded provenance is retained.
                if not scanned:
                    for n, tab in enumerate(page.find_tables().tables, 1):
                        content = '\n'.join(' | '.join(str(c or '') for c in r) for r in tab.extract())
                        elements.append(dict(meta, element_id=f'{prefix}_table{n:03}',
                                             type_element='table', text=content,
                                             asset_key=f'assets/{page_path.name}'))
                # Full-page renders preserve vector diagrams even without embedded raster images.
                elements.append(dict(meta, element_id=f'{prefix}_page', type_element='page',
                                     text=text[:1200], asset_key=f'assets/{page_path.name}'))
                for n, info in enumerate(page.get_images(full=True), 1):
                    blob = document.extract_image(info[0])
                    if blob.get('width', 0) < 120 or blob.get('height', 0) < 90:
                        continue
                    image = Image.open(io.BytesIO(blob['image'])).convert('RGB')
                    key = f'{prefix}_figure{n:03}.png'
                    image.save(assets / key)
                    elements.append(dict(meta, element_id=f'{prefix}_figure{n:03}',
                                         type_element='figure', text=text[:600], asset_key=f'assets/{key}'))
    (output / 'elements.jsonl').write_text(''.join(json.dumps(e, ensure_ascii=False) + '\n' for e in elements), encoding='utf-8')
    return elements
