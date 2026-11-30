import csv
import shutil
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
from ingestion import extract, load_inventory


def test_real_pdf_extraction_preserves_acl_page_and_vector_diagram(tmp_path):
    root=Path(__file__).resolve().parents[1]
    rows=load_inventory(root/'corpus')
    selected=[r for r in rows if r['document_id'] in {'batterie_schema','recharge_schema'}]
    corpus=tmp_path/'corpus'
    corpus.mkdir()
    for row in selected:
        target=corpus/row['fichier']
        target.parent.mkdir(parents=True,exist_ok=True)
        shutil.copyfile(root/'corpus'/row['fichier'],target)
    with (corpus/'inventaire.csv').open('w',encoding='utf-8',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(selected[0]));w.writeheader();w.writerows(selected)
    elements=extract(corpus,tmp_path/'output')
    assert {e['document_id'] for e in elements}=={'batterie_schema','recharge_schema'}
    assert all(e['page']==1 and e['version'] and e['equipement_id'] for e in elements)
    assert all('techniciens_'+e['famille'] in e['groupes_acces'] for e in elements)
    assert any(e['type_element']=='text' for e in elements)
    assert any(e['type_element']=='page' for e in elements)
    assert any(e['type_element']=='table' for e in elements)
    assert all((tmp_path/'output'/e['asset_key']).is_file() for e in elements)


def test_scans_really_have_no_text_layer():
    import pymupdf
    root=Path(__file__).resolve().parents[1]
    for row in load_inventory(root/'corpus'):
        if row['format']=='pdf_scanne':
            with pymupdf.open(root/'corpus'/row['fichier']) as pdf:
                assert all(not p.get_text().strip() for p in pdf)
