"""Measured OCR/visual baselines, separate processes and sampled peak RSS.

An unavailable option records status=error with empty metrics, never fake results.
"""
import _bootstrap
import argparse
import csv
import json
import os
from pathlib import Path
import subprocess
import sys
import time


def edit_distance(a,b):
    prev=list(range(len(b)+1))
    for i,x in enumerate(a,1):
        row=[i]
        for j,y in enumerate(b,1): row.append(min(row[-1]+1,prev[j]+1,prev[j-1]+(x!=y)))
        prev=row
    return prev[-1]


def worker(option):
    from PIL import Image
    import pymupdf
    import numpy as np
    from ingestion import OCR,load_inventory
    corpus=Path('corpus')
    rows=load_inventory(corpus)
    if option in {'tesseract','easyocr'}:
        refs=json.loads((corpus/'references_ocr.json').read_text(encoding='utf-8'))
        engine=OCR(option)
        errors,total=0,0
        for row in rows:
            if row['format']!='pdf_scanne': continue
            with pymupdf.open(corpus/row['fichier']) as doc:
                for page in doc:
                    pix=page.get_pixmap(matrix=pymupdf.Matrix(2,2),alpha=False)
                    image=Image.frombytes('RGB',(pix.width,pix.height),pix.samples)
                    predicted=' '.join(engine.read(image).lower().split())
                    gold=' '.join(refs[row['document_id']].lower().split())
                    errors+=edit_distance(predicted,gold);total+=len(gold)
        return {'quality':errors/max(1,total),'quality_metric':'CER (lower better)','n':2}
    import yaml
    from indexation import Encoders,OpenClipEncoder
    config=yaml.safe_load(Path('config/modeles.lock.yaml').read_text(encoding='utf-8'))
    # Same CPU, corpus, page rendering, questions and filters for both candidates.
    os.environ['MODEL_DEVICE']='cpu'
    encoder=Encoders(config,visual_option='multilingual_clip',text_enabled=False) if option=='multilingual_clip' else OpenClipEncoder(config['xlm_clip'])
    imgs=[]
    for row in rows:
        with pymupdf.open(corpus/row['fichier']) as pdf:
            pix=pdf[0].get_pixmap(matrix=pymupdf.Matrix(1.5,1.5),alpha=False)
            imgs.append(Image.frombytes('RGB',(pix.width,pix.height),pix.samples))
    vectors=np.asarray(encoder.encode_images(imgs))
    with Path('eval/questions_test.csv').open(encoding='utf-8',newline='') as f: questions=list(csv.DictReader(f))
    from recherche.metrics import parse_expected
    users=yaml.safe_load(Path('config/utilisateurs.yaml').read_text(encoding='utf-8'))['users']
    hit=0
    for q in questions:
        if q['photo']:
            vector=encoder.encode_images([Image.open(Path('eval')/q['photo']).convert('RGB')])[0]
        else:
            vector=encoder.encode_visual_text([q['question']])[0]
        allowed=[i for i,r in enumerate(rows) if set(users[q['utilisateur']]['groups']).intersection(r['groupe_acces'].split(';'))]
        scores=vectors[allowed] @ np.asarray(vector)
        ids=[allowed[i] for i in np.argsort(-scores)[:5]]
        expected=parse_expected(q['elements_attendus'])
        hit+=int(any((rows[i]['document_id'],1) in expected for i in ids))
    return {'quality':hit/len(questions),'quality_metric':'Hit@5 visual','n':len(questions)}


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--worker',choices=['tesseract','easyocr','multilingual_clip','xlm_clip'])
    parser.add_argument('--kind',choices=['ocr','visual','all'],default='all')
    args=parser.parse_args()
    if args.worker:
        print(json.dumps(worker(args.worker)))
        return
    import psutil
    rows=[]
    options=(['tesseract','easyocr'] if args.kind in {'ocr','all'} else [])+(['multilingual_clip','xlm_clip'] if args.kind in {'visual','all'} else [])
    for option in options:
        start=time.perf_counter()
        import tempfile
        with tempfile.TemporaryFile(mode='w+',encoding='utf-8',errors='replace') as log:
            env=dict(os.environ, PYTHONIOENCODING='utf-8', HF_HUB_OFFLINE='1')
            process=subprocess.Popen([sys.executable,__file__,'--worker',option],stdout=log,stderr=log,text=True,env=env)
            peak=0
            while process.poll() is None:
                try:
                    proc=psutil.Process(process.pid)
                    rss=proc.memory_info().rss+sum(p.memory_info().rss for p in proc.children(recursive=True))
                    peak=max(peak,rss)
                except psutil.Error: pass
                time.sleep(.05)
            log.seek(0); output=log.read()
        result={'component':'ocr' if option in {'tesseract','easyocr'} else 'encodeur_texte_image',
                'option':option,'status':'ok' if process.returncode==0 else 'error',
                'quality':'','quality_metric':'','n':'','seconds':time.perf_counter()-start,
                'peak_rss_mb':peak/1024**2,'license':('Apache-2.0 texte; MIT image' if option=='multilingual_clip' else ('MIT' if option=='xlm_clip' else 'Apache-2.0')),
                'decision':'pending','notes':output[-1500:] if process.returncode else ''}
        if process.returncode==0:
            result.update(json.loads(output.strip().splitlines()[-1]))
        rows.append(result)
    with Path('eval/benchmark_outils.csv').open('w',encoding='utf-8',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
    print('Benchmarks measured. Errors retain empty quality fields.')


if __name__=='__main__': main()
