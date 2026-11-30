"""Choose measured candidates, with quality first then elapsed time."""
import _bootstrap
import csv,json,os,platform
from pathlib import Path
import psutil
import yaml

root=_bootstrap.ROOT
with (root/'eval/benchmark_outils.csv').open(encoding='utf-8',newline='') as f: rows=list(csv.DictReader(f))
assert len(rows)==4 and all(r['status']=='ok' and r['quality']!='' for r in rows)
ocr=min([r for r in rows if r['component']=='ocr'],key=lambda r:(float(r['quality']),float(r['seconds'])))
visual=min([r for r in rows if r['component']!='ocr'],key=lambda r:(-float(r['quality']),float(r['seconds'])))
for r in rows:
    chosen=r['option'] in {ocr['option'],visual['option']}
    r['decision']='retenu' if chosen else 'ecarte'
    r['notes']='Qualité prioritaire ; temps utilisé pour départager une égalité. Mémoire et licence documentées.'
with (root/'eval/benchmark_outils.csv').open('w',encoding='utf-8',newline='') as f:
    w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
for name in ['modeles.yaml','modeles.lock.yaml']:
    path=root/'config'/name
    config=yaml.safe_load(path.read_text(encoding='utf-8'))
    config['selected_visual']=visual['option']
    path.write_text(yaml.safe_dump(config,allow_unicode=True),encoding='utf-8')
(root/'eval/choix_outils.json').write_text(json.dumps({'ocr':ocr['option'],'visual':visual['option']},indent=2),encoding='utf-8')
(root/'eval/environnement.json').write_text(json.dumps({'platform':platform.platform(),'cpu_count':os.cpu_count(),
    'ram_gib':psutil.virtual_memory().total/1024**3,'runner':os.getenv('RUNNER_NAME','local'),'device':'cpu'},indent=2),encoding='utf-8')
print('OCR retenu:',ocr['option'],'; encodeur retenu:',visual['option'])
