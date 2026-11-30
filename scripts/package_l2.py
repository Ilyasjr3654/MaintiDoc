"""Package a clearly named draft, or gate a final archive on actual evidence."""
import _bootstrap
import argparse
import csv
import json
from pathlib import Path
import shutil
import subprocess
import tempfile
import xml.etree.ElementTree as ET
import zipfile

ROOT=_bootstrap.ROOT
STEM='L2_MaintiDoc_KHARROUBI-LOULIDI'


def final_errors():
    errors=[]
    for name in ['recherche_texte.png','recherche_photo.png','acces_refuse.png']:
        if not (ROOT/'eval'/'captures'/name).is_file(): errors.append('Capture manquante : '+name)
    for rel in ['work/index_manifest.json','eval/metriques.json','config/modeles.lock.yaml',
                'eval/resultats_evaluation.csv',f'output/pdf/{STEM}_Rapport.pdf']:
        if not (ROOT/rel).is_file(): errors.append('Preuve manquante : '+rel)
    with (ROOT/'eval'/'benchmark_outils.csv').open(encoding='utf-8',newline='') as f:
        benchmarks=list(csv.DictReader(f))
    if len(benchmarks)<4 or any(r['status']!='ok' or not r['quality'] for r in benchmarks):
        errors.append('Les quatre benchmarks doivent aboutir avec qualite mesuree')
    with (ROOT/'corpus'/'inventaire.csv').open(encoding='utf-8',newline='') as f:
        if any(not r['verifie_par'].strip() for r in csv.DictReader(f)):
            errors.append('Attribution de la revue documentaire non renseignee')
    suites=ET.parse(ROOT/'eval'/'tests.xml').getroot().iter('testsuite')
    if any(int(s.get('failures',0))+int(s.get('errors',0))+int(s.get('skipped',0)) for s in suites):
        errors.append('Les tests doivent passer sans erreur ni test ignore')
    tag=subprocess.run(['git','rev-parse','--verify','refs/tags/v0.2-L2'],cwd=ROOT,capture_output=True)
    if tag.returncode: errors.append('Tag v0.2-L2 absent')
    return errors


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--draft',action='store_true');args=parser.parse_args()
    if not args.draft:
        errors=final_errors()
        if errors: raise SystemExit('Archive finale refusee :\n - '+'\n - '.join(errors))
    out=ROOT/'output';out.mkdir(exist_ok=True)
    suffix='_BROUILLON' if args.draft else ''
    with tempfile.TemporaryDirectory(prefix='maintidoc_l2_') as tmp:
        folder=Path(tmp)/STEM;folder.mkdir()
        results=folder/(STEM+'_Resultats');results.mkdir()
        report=out/'pdf'/(STEM+('_Rapport_BROUILLON.pdf' if args.draft else '_Rapport.pdf'))
        shutil.copyfile(report,folder/(STEM+'_Rapport.pdf'))
        shutil.copyfile(out/'pdf'/(STEM+'_Veille.pdf'),folder/(STEM+'_Veille.pdf'))
        shutil.copyfile(ROOT/'README_L2.md',folder/'README.md')
        (folder/(STEM+'_LienGitHub.txt')).write_text('https://github.com/Ilyasjr3654/MaintiDoc\n'+('TAG NON CREE - preparation de v0.2-L2\n' if args.draft else 'v0.2-L2\n'),encoding='utf-8')
        for src,name in [('eval/questions_test.csv','questions_test.csv'),('corpus/inventaire.csv','inventaire.csv'),
                         ('docs/veille/sources_veille.csv','sources_veille.csv'),('eval/benchmark_outils.csv','benchmark_outils.csv'),
                         ('eval/tests.xml','tests.xml'),('eval/analyse_echecs.md','analyse_echecs.md')]:
            shutil.copyfile(ROOT/src,results/name)
        shutil.copytree(ROOT/'eval'/'photos',results/'photos')
        shutil.copytree(ROOT/'eval'/'captures',results/'captures')
        for rel in ['eval/metriques.json','eval/environnement.json','eval/choix_outils.json',
                    'eval/audit_corpus.json','eval/verification_locale.json','work/index_manifest.json']:
            src=ROOT/rel
            if src.is_file(): shutil.copyfile(src,results/src.name)
        evalfile=ROOT/'eval'/'resultats_evaluation.csv'
        if evalfile.is_file(): shutil.copyfile(evalfile,results/evalfile.name)
        elif args.draft:
            with (ROOT/'eval'/'questions_test.csv').open(encoding='utf-8',newline='') as f: qs=list(csv.DictReader(f))
            with (results/'resultats_evaluation.csv').open('w',encoding='utf-8',newline='') as f:
                w=csv.writer(f);w.writerow(['question_id','configuration','status','hit_at_5','rr_at_10'])
                for q in qs:
                    for mode in ['text','multimodal']: w.writerow([q['question_id'],mode,'non_execute','',''])
        archive=out/(STEM+suffix+'.zip')
        with zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED) as z:
            for path in folder.rglob('*'):
                if path.is_file(): z.write(path,path.relative_to(Path(tmp)))
    print(archive)


if __name__=='__main__':main()
