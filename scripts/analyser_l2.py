"""Record three observed ranking defects, without inventing search failures."""
import _bootstrap
import csv
import json
from recherche.metrics import parse_expected

root=_bootstrap.ROOT
with (root/'eval/questions_test.csv').open(encoding='utf-8',newline='') as f:
    questions={q['question_id']:q for q in csv.DictReader(f)}
with (root/'eval/resultats_evaluation.csv').open(encoding='utf-8',newline='') as f:
    results=list(csv.DictReader(f))
cases=[]
for row in results:
    q=questions[row['question_id']]
    expected=parse_expected(q['elements_attendus'])
    ranked=json.loads(row['top10'])
    rank=next((i for i,r in enumerate(ranked,1) if (r['document_id'],r['page']) in expected),None)
    retrieved={(r['document_id'],r['page']) for r in ranked[:5]}
    missing=expected-retrieved
    severity=3 if not rank or rank>5 else (2 if missing else (1 if rank>1 else 0))
    if severity:
        cases.append((severity,row,q,rank,missing,ranked))
cases.sort(key=lambda c:(-c[0],c[1]['question_id'],c[1]['configuration']))
chosen=[];seen=set()
for case in cases:
    if case[2]['question_id'] in seen:continue
    chosen.append(case);seen.add(case[2]['question_id'])
    if len(chosen)==3:break
if len(chosen)<3:
    raise SystemExit('Moins de trois défauts observés : ne pas inventer des échecs.')
blocks=['# Analyse de trois défauts de recherche observés',
        'Les défauts ci-dessous viennent des listes réellement mesurées. Un mauvais rang 1 ou une récupération incomplète peut subsister même si Recall@5 vaut 1 pour la question.']
for severity,row,q,rank,missing,ranked in chosen:
    top=' ; '.join(f"{r['document_id']} p.{r['page']}" for r in ranked[:5])
    if q['type_question']=='ocr':
        cause='Texte OCR bruité et titre partagé avec un autre journal.'
        correction='Corriger les zones OCR et segmenter le journal par événement.'
    elif q['type_question'] in {'contradictoire','ambigu'}:
        cause='Proximité sémantique entre versions ou familles ; le score au moins-un ne garantit pas la couverture de toutes les sources attendues.'
        correction='Diversifier les pages et versions dans les candidats, puis contrôler la couverture des références.'
    elif q['photo'] or row['configuration']=='multimodal':
        cause='Panneaux synthétiques visuellement proches ; les pages et figures voisines renforcent des candidats génériques dans la fusion.'
        correction='Diversifier par page et tester des régions de figure plus discriminantes, sans modifier le filtre d’accès.'
    else:
        cause='Le texte contient des termes ou codes communs à plusieurs documents.'
        correction='Comparer une branche lexicale pour les codes exacts et un découpage plus ciblé.'
    description=('aucun attendu dans le top 5' if severity==3 else ('couverture incomplète des pages attendues' if severity==2 else 'premier résultat incorrect malgré un attendu présent plus bas'))
    blocks += [f"## {q['question_id']} - {row['configuration']}",
               f"Question : {q['question']} Attendus : {q['elements_attendus']}. Top 5 obtenu : {top}. Défaut : {description} ; rang du premier pertinent : {rank if rank else 'absent du top 10'}.",
               f'Cause probable : {cause} Piste de correction : {correction}']
(root/'eval/analyse_echecs.md').write_text('\n\n'.join(blocks)+'\n',encoding='utf-8')
print('Three observed ranking defects documented.')
