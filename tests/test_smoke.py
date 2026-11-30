from pathlib import Path
import pymupdf


def test_public_l2_corpus_is_available_after_clone():
    root = Path(__file__).resolve().parents[1]
    pdfs = list((root / 'corpus' / 'documents').rglob('*.pdf'))
    assert len(pdfs) == 30


def test_pdfs_are_readable():
    root = Path(__file__).resolve().parents[1]
    for pdf in (root / 'corpus' / 'documents').rglob('*.pdf'):
        with pymupdf.open(pdf) as doc:
            assert len(doc) == 1
