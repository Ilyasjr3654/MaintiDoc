"""Inspect generated artifacts without downloading a model or starting a service."""
import _bootstrap
import csv
import json
from pathlib import Path
import pymupdf
from PIL import Image, ImageDraw
from ingestion import load_inventory

root=_bootstrap.ROOT
rows=load_inventory(root/'corpus')
assert len(rows)==30
scans=[]
outside=[]
for row in rows:
    with pymupdf.open(root/'corpus'/row['fichier']) as doc:
        if row['format']=='pdf_scanne':
            assert not ''.join(p.get_text() for p in doc).strip()
            scans.append(row['document_id'])
        for page in doc:
            for word in page.get_text('words'):
                if word[2]>page.rect.width or word[0]<0: outside.append(row['document_id'])
with (root/'eval'/'questions_test.csv').open(encoding='utf-8',newline='') as f: questions=list(csv.DictReader(f))
assert len(questions)==20
assert sum(bool(q['photo']) for q in questions)>=5
assert sum(q['type_question'] in {'ambigu','contradictoire'} for q in questions)>=3
lookup={r['document_id']:int(r['nb_pages']) for r in rows}
from recherche.metrics import parse_expected
for q in questions:
    for ident,page in parse_expected(q['elements_attendus']): assert ident in lookup and page<=lookup[ident]
    if q['photo']: assert (root/'eval'/q['photo']).is_file()
qa=root/'tmp'/'pdfs'/'l2'
qa.mkdir(parents=True,exist_ok=True)
counts={}
for path in (root/'output'/'pdf').glob('L2*.pdf'):
    with pymupdf.open(path) as pdf:
        counts[path.name]=len(pdf)
        if 'Veille' in path.name:
            assert 3 <= len(pdf) <= 4, (path.name, len(pdf))
        elif 'BROUILLON' not in path.name:
            assert 8 <= len(pdf) <= 12, (path.name, len(pdf))
        thumbs=[]
        for i,page in enumerate(pdf):
            target=qa/f'{"veille" if "Veille" in path.name else "rapport"}_{i+1:02}.png'
            page.get_pixmap(matrix=pymupdf.Matrix(1.2,1.2),alpha=False).save(target)
            im=Image.open(target);im.thumbnail((298,422));thumbs.append(im.copy())
        montage=Image.new('RGB',(len(thumbs[:4])*308,((len(thumbs)+3)//4)*452),'#cccccc')
        for i,im in enumerate(thumbs): montage.paste(im,((i%4)*308,(i//4)*452))
        montage.save(qa/('veille_montage.png' if 'Veille' in path.name else 'rapport_montage.png'))
for name in ['batterie_schema','batterie_journal_scan']:
    r=next(r for r in rows if r['document_id']==name)
    with pymupdf.open(root/'corpus'/r['fichier']) as pdf:
        pdf[0].get_pixmap().save(qa/f'{name}.png')
summary={'documents':len(rows),'scans':scans,'questions':len(questions),'pdf_pages':counts,'outside_words':outside}
(root/'eval'/'verification_locale.json').write_text(json.dumps(summary,indent=2),encoding='utf-8')
print(json.dumps(summary,indent=2))
