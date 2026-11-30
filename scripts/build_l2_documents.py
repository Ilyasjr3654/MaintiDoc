"""Create evidence-backed draft PDFs and the source register. Does not invent metrics."""
import _bootstrap
import csv
import json
from pathlib import Path
import re
import xml.etree.ElementTree as ET

from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import cm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, PageBreak, Table, TableStyle, Image

ROOT=_bootstrap.ROOT
TEAM='KHARROUBI-LOULIDI'
OUT=ROOT/'output'/'pdf'
BLUE=colors.HexColor('#183C57')
TEAL=colors.HexColor('#0E7F88')
regular='C:/Windows/Fonts/arial.ttf' if Path('C:/Windows/Fonts/arial.ttf').exists() else '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'
bold='C:/Windows/Fonts/arialbd.ttf' if Path('C:/Windows/Fonts/arialbd.ttf').exists() else '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
pdfmetrics.registerFont(TTFont('ArialL2',regular))
pdfmetrics.registerFont(TTFont('ArialBoldL2',bold))
styles=getSampleStyleSheet()
styles.add(ParagraphStyle(name='BodyL2',fontName='ArialL2',fontSize=11,leading=16,spaceAfter=10))
styles.add(ParagraphStyle(name='SmallL2',fontName='ArialL2',fontSize=8,leading=10.8,spaceAfter=5))
styles.add(ParagraphStyle(name='H1L2',fontName='ArialBoldL2',fontSize=18,leading=23,textColor=BLUE,spaceAfter=14))
styles.add(ParagraphStyle(name='H2L2',fontName='ArialBoldL2',fontSize=11,leading=15,textColor=TEAL,spaceBefore=10,spaceAfter=7))
styles.add(ParagraphStyle(name='HeadL2',fontName='ArialBoldL2',fontSize=8,leading=11,textColor=colors.white))


def p(text,style='BodyL2'):
    from xml.sax.saxutils import escape
    return Paragraph(escape(text),styles[style])


def table(headers,rows,widths):
    data=[[p(x,'HeadL2') for x in headers]]+[[p(str(x),'SmallL2') for x in row] for row in rows]
    t=Table(data,colWidths=widths,repeatRows=1,hAlign='LEFT')
    t.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),BLUE),('ROWBACKGROUNDS',(0,1),(-1,-1),[colors.white,colors.HexColor('#EAF2F5')]),
                          ('VALIGN',(0,0),(-1,-1),'TOP'),('LEFTPADDING',(0,0),(-1,-1),6),('RIGHTPADDING',(0,0),(-1,-1),6),
                          ('TOPPADDING',(0,0),(-1,-1),6),('BOTTOMPADDING',(0,0),(-1,-1),6)]))
    return t


def footer(canvas,doc):
    w,h=A4
    canvas.setFillColor(BLUE);canvas.rect(0,h-30,w,30,fill=1,stroke=0)
    canvas.setFillColor(colors.white);canvas.setFont('ArialBoldL2',8)
    canvas.drawString(42,h-19,'MAINTIDOC L2 | KHARROUBI-LOULIDI | 29 NOVEMBRE 2026')
    canvas.setFillColor(colors.HexColor('#617381'));canvas.setFont('ArialL2',8)
    canvas.drawString(42,23,'Préparation - mesures et revue humaine en attente')
    canvas.drawRightString(w-42,23,str(doc.page))


def build_pdf(path,pages):
    story=[]
    for n,page in enumerate(pages):
        if n: story.append(PageBreak())
        story.extend(page)
    SimpleDocTemplate(str(path),pagesize=A4,leftMargin=42,rightMargin=42,topMargin=48,bottomMargin=44,
                      title=path.stem,author='Ilyas Kharroubi et Ilyas Loulidi').build(story,onFirstPage=footer,onLaterPages=footer)


def sources():
    data=[
     ('S1','M3-Embedding: Multi-Linguality, Multi-Functionality, Multi-Granularity Text Embeddings Through Self-Knowledge Distillation','Chen et al.','article','2024-02-05','https://arxiv.org/abs/2402.03216','indexation;multilingue'),
     ('S2','Retrieval-Augmented Generation for Large Language Models: A Survey','Gao et al.','article','2023-12-18','https://arxiv.org/abs/2312.10997','evaluation;architecture'),
     ('S3','ColPali: Efficient Document Retrieval with Vision Language Models','Faysse et al.','article','2024-06-27','https://arxiv.org/abs/2407.01449','multimodal;pages'),
     ('S4','Lost in the Middle: How Language Models Use Long Contexts','Liu et al.','article','2023-07-06','https://arxiv.org/abs/2307.03172','contexte;evaluation'),
     ('S5','Active Retrieval Augmented Generation','Jiang et al.','article','2023-05-11','https://arxiv.org/abs/2305.06983','generation;recherche_active'),
     ('S6','Filtering; Hybrid Queries','Qdrant','documentation','','https://qdrant.tech/documentation/search/filtering/','acces;fusion'),
     ('S7','Splitting recursively','LangChain','documentation','','https://docs.langchain.com/oss/python/integrations/splitters/recursive_text_splitter','decoupage'),
     ('S8','Page','PyMuPDF','documentation','','https://pymupdf.readthedocs.io/en/latest/page.html','extraction;tableaux'),
     ('S9','clip-ViT-B-32-multilingual-v1','Sentence Transformers','carte_modele','','https://huggingface.co/sentence-transformers/clip-ViT-B-32-multilingual-v1','multimodal;licence'),
     ('S10','CLIP-ViT-B-32-xlm-roberta-base-laion5B-s13B-b90k','LAION','carte_modele','','https://huggingface.co/laion/CLIP-ViT-B-32-xlm-roberta-base-laion5B-s13B-b90k','multimodal;licence'),
    ]
    target=ROOT/'docs'/'veille'/'sources_veille.csv'
    with target.open('w',encoding='utf-8',newline='') as f:
        w=csv.writer(f);w.writerow(['source_id','titre','auteur_ou_organisation','type','date_publication','url','themes','consulte_le','verifie_par'])
        for row in data: w.writerow([*row,'2026-11-29','Assistant IA (consultation ciblée) ; relecture équipe à faire'])


def veille():
    text=(ROOT/'docs'/'veille'/'veille_rag.md').read_text(encoding='utf-8')
    groups=[text[:text.index('## Fiche 2')],text[text.index('## Fiche 2'):text.index('## Fiche 4')],
            text[text.index('## Fiche 4'):text.index('## Synthèse')],text[text.index('## Synthèse'):]]
    pages=[]
    for group in groups:
        page=[];table_lines=[]
        for block in group.split('\n\n'):
            if block.startswith('|'):
                lines=block.splitlines()
                headers=[c.strip() for c in lines[0].strip('|').split('|')]
                rows=[[c.strip() for c in line.strip('|').split('|')] for line in lines[2:]]
                page.append(table(headers,rows,[137,45,128,201]))
            elif block.startswith('# '): page.append(p(block[2:],'H1L2'))
            elif block.startswith('## '): page.append(p(block[3:],'H2L2'))
            elif block.strip(): page.append(p(block.strip(),'SmallL2' if block.startswith('[S') else 'BodyL2'))
        pages.append(page)
    build_pdf(OUT/f'L2_MaintiDoc_{TEAM}_Veille.pdf',pages)


def report():
    testroot=ET.parse(ROOT/'eval'/'tests.xml').getroot()
    suites=list(testroot.iter('testsuite'))
    total=sum(int(s.get('tests',0)) for s in suites)
    skipped=sum(int(s.get('skipped',0)) for s in suites)
    failed=sum(int(s.get('failures',0))+int(s.get('errors',0)) for s in suites)
    passed=total-skipped-failed
    pages=[]
    def page(title,items):
        pages.append([p(title,'H1L2')]+[p(item) for item in items])
    page('1. Architecture et évolution du L1',[
        'Livrable 2 - RAG multimodal : ingestion, recherche et contrôle d’accès. Équipe : Ilyas Kharroubi et Ilyas Loulidi. Ce rapport documente une préparation fonctionnelle du code, avec des validations locales. L’exécution de la pile de services et des modèles reste bloquée par l’environnement ; aucune métrique de retrieval n’est annoncée.',
        'La chaîne prévue conserve les outils du cahier des charges : PyMuPDF, OCR local, BGE-M3, CLIP multilingue, Qdrant, PostgreSQL, MinIO, FastAPI, Streamlit et Docker Compose. La génération VLM et le reranking ne font pas partie de ce L2.',
        'Le L1 public excluait les documents BMW dont les droits n’étaient pas établis. Pour permettre une reproduction depuis un clone, le corpus L2 contient trente documents originaux de simulation sur deux familles conservées : batterie haute tension et recharge. Les références BANC-BATT-01 et BANC-CHARGE-01 sont fictives ; aucune spécification constructeur n’est affirmée.',
        'Flux : corpus et inventaire -> extraction/OCR -> passages, tableaux et images -> embeddings -> stockage privé et deux collections Qdrant. Une question authentifiée déclenche les recherches autorisées ; les listes sont fusionnées et les cinq premiers éléments sont restitués. Le schéma source est dans docs/diagrammes/l2_recherche.mmd.',
        'Matériel observé : NVIDIA GeForce RTX 4060, 8 188 Mio. Le profil Compose utilise le CPU ; une configuration GPU Linux/WSL sera mesurée ultérieurement. Le moteur Docker était inactif lors de cette préparation.'
    ])
    page('2. Résumé de la veille et décisions',[
        'La veille séparée traite découpage, représentations multimodales, fusion, contrôle d’accès et évaluation. Elle recense cinq articles de 2023 à 2025, des documentations officielles et deux cartes de modèles. Les liens et les sections utiles ont été consultés par l’assistant ; la relecture des étudiants reste à effectuer. Les références [S1]-[S10] sont définies dans le document de veille.',
        'Décision visible dans le code : conserver la page et la version à chaque étape. Les passages ne traversent pas une page et les tableaux restent des éléments distincts. Les pages rendues préservent aussi les schémas vectoriels que l’extraction d’images intégrées ne suffit pas à obtenir.',
        'La recherche RRF additionne les inverses des rangs plutôt que de comparer directement les scores de modèles différents. Cela fournit une fusion simple à tester. Son bénéfice sur le corpus n’est pas présumé : les vingt questions servent précisément à comparer texte seul et texte-images.',
        'Le filtre de groupe précède chaque top-k. La consultation des sources repasse par l’API et ne repose pas sur un lien public MinIO. La recherche lexicale et les pages multi-vecteurs sont reportées après ce L2 pour conserver une comparaison contrôlée.',
        'Les tests de formules et d’autorisation constituent des preuves locales. Ils ne remplacent pas les mesures du modèle, les tests d’intégration et les captures réelles. La veille souligne cette séparation entre configuration, observation et résultat établi.'
    ])
    page('3. Ingestion et métadonnées',[
        'Le corpus comporte quinze documents par famille, deux PDF scannés et une paire contradictoire sur l’archivage administratif. Une note de recharge contient une instruction hostile de test. Les deux scans n’ont aucune couche texte ; l’OCR d’ingestion doit donc réellement être exécuté.',
        'PyMuPDF extrait le texte, les tableaux et les images. Un rendu de page est conservé en plus des figures intégrées. Le script scripts/ingest.py --corpus corpus/ relance l’extraction, l’OCR et l’indexation. --extract-only sert au diagnostic, et non à remplacer le système complet.',
        'Découpage initial : 1 200 caractères, chevauchement de 180 caractères, priorité aux séparateurs de paragraphes et lignes, limite de page. Ce choix évite les fragments trop courts et garde un contexte limité ; il reste à comparer. Les tableaux sont conservés intacts. BGE-M3 limite son entrée à 512 tokens dans ce prototype.',
        'Exemple : element_id=batterie_schema_p001_page ; document_id=batterie_schema ; version=v1 (2026-11) ; page=1 ; type_element=page ; equipement_id=BANC-BATT-01 ; famille=batterie ; groupes_acces=[techniciens_batterie, responsables]. Le hash du PDF et le chemin de l’original sont conservés.',
        'La correspondance fichiers/inventaire, les identifiants, les chemins hors corpus et les groupes vides sont contrôlés. Un test extrait réellement deux PDF et vérifie les éléments texte, tableau, page ainsi que leurs métadonnées et fichiers visuels. Les noms de validateurs humains restent vides.'
    ])
    page('4. Indexation et recherche multimodale',[
        'L’index texte utilise BAAI/bge-m3 via Sentence Transformers. L’index image utilise provisoirement le couple clip-ViT-B-32-multilingual-v1 pour les questions françaises et clip-ViT-B-32 pour les images. Le second candidat visuel est OpenCLIP XLM-RoBERTa ViT-B/32. Le choix final dépend du benchmark, encore non réalisé.',
        'Qdrant conserve les vecteurs et les charges utiles. PostgreSQL conserve les métadonnées des éléments ; MinIO stocke les fichiers originaux et les images. Chaque ingestion utilise de nouvelles collections ; le manifeste actif est remplacé après succès des écritures, afin de ne pas conserver les documents retirés dans les résultats courants.',
        'Pour une question seule : BGE-M3 recherche des passages et CLIP recherche des images. Pour une photo : la même branche visuelle encode l’image et cherche les figures similaires. Les trois listes portent le filtre d’accès. La fusion utilise RRF avec k=60 et une clé stable par élément.',
        'Le top 5 retourne document, page, type, extrait ou image et score RRF. Le score n’est pas une probabilité. Plusieurs éléments d’une même page peuvent apparaître ; cela sera examiné dans l’analyse des échecs.',
        'Les modèles doivent être téléchargés et leurs révisions résolues avant indexation par scripts/lock_models.py. Le manifeste enregistrera les révisions et la durée réelle. Ni le temps d’indexation ni une qualité de recherche n’ont été mesurés lors de cette préparation.'
    ])
    page('5. Benchmarking des outils',[
        'Deux OCR sont prévus : Tesseract avec fra+eng et EasyOCR fr/en. Ils sont comparés sur les mêmes deux scans rasterisés à la même résolution. La transcription de référence est extraite avant la rasterisation par le générateur et n’est utilisée que pour le calcul d’erreur de caractères (CER). L’ingestion ne la lit jamais.',
        'Deux encodeurs visuels sont comparés sur les mêmes pages et vingt questions. Les requêtes avec photo utilisent les cinq recadrages inclinés. Les filtres d’accès sont conservés. La qualité initiale est la présence d’une page attendue dans le top 5 visuel ; temps et pic RSS du processus et de ses enfants sont échantillonnés.',
        'Les quatre tentatives ont réellement été lancées et sont enregistrées dans eval/benchmark_outils.csv avec status=error : modules OCR absents, puis fichier de révisions absent pour les encodeurs. Les colonnes qualité sont vides. Les secondes et la mémoire de ces échecs décrivent leur arrêt, pas les performances des outils.',
        'Les licences consultées sont Apache-2.0 pour les OCR et le texte CLIP multilingue, MIT pour les poids OpenCLIP considérés. Le choix d’un outil ne peut pas être justifié par la rapidité d’un processus qui n’a pas chargé le modèle. Les deux benchmarks doivent être relancés après installation et les décisions renseignées.',
        'La machine possède 8 Go de VRAM ; les profils comparatifs utilisent tous deux le CPU dans ce protocole. Les services imposés ne sont pas remplacés par des fichiers locaux présentés comme équivalents. Les tests unitaires emploient des doubles explicites et un test Qdrant facultatif.'
    ])
    page('6. Contrôle d’accès et résultats des tests',[
        f'Exécution locale observée : {passed} tests réussis, {skipped} ignorés et {failed} en échec. Le rapport JUnit est conservé dans eval/tests.xml. Les tests ignorés concernent le client Qdrant et les routes HTTP car les bibliothèques correspondantes sont absentes.',
        'Les groupes sont lus côté serveur depuis config/utilisateurs.yaml après validation du jeton. tech_batterie et tech_recharge n’ont pas les mêmes permissions ; responsable consulte les deux familles. Un jeton vide, incorrect ou non configuré est refusé. Le client ne transmet pas de liste de groupes à accepter.',
        'Les tests vérifient notamment : refus d’une page batterie au technicien recharge ; refus d’une figure interdite ; refus d’un utilisateur sans groupe ; refus des jetons invalides ; arrêt défensif lorsqu’un adaptateur retourne un document interdit malgré le filtre. Les cas autorisés sont également contrôlés.',
        'Le test Qdrant insère volontairement un document interdit plus similaire que l’autorisé. Le résultat attendu reste seulement le document autorisé, pour les deux collections. Ce test doit être exécuté sans skip dans l’environnement complet. Le test HTTP vérifie que les refus 403 empêchent tout chargement de l’objet MinIO.',
        'Les images et les originaux sont accessibles par des routes authentifiées qui consultent PostgreSQL. Le bucket MinIO n’est pas public. Les réponses interdites et les identifiants inexistants utilisent le même refus afin de limiter la fuite de métadonnées. Aucun test local ne constitue une garantie générale de sécurité.'
    ])
    page('7. Évaluation et captures à compléter',[
        'eval/questions_test.csv contient vingt questions avec utilisateur et pages attendues. Cinq ont une image ; une question compare les versions contradictoires et deux traitent des situations ambiguës. Les questions OCR ciblent séparément les deux scans. Les images sont synthétiques et proches des sources, ce qui limite la portée des futurs résultats.',
        'La comparaison attendue comporte quarante lignes : vingt questions pour texte seul, puis vingt pour la fusion multimodale. Les colonnes de résultats doivent provenir de scripts/evaluer_recherche.py, pas d’une appréciation inventée. Le script calcule Recall@5 selon la définition du cours et MRR@10.',
        'État observé : aucune des deux configurations n’a été exécutée sur les modèles. Recall@5 : non mesuré. MRR@10 : non mesuré. Les questions d’accès sans attendu sont traitées séparément pour éviter de gonfler les scores de récupération.',
        'Les trois analyses d’échec de retrieval ne sont pas encore disponibles : sans classement obtenu, aucune cause ne peut être déclarée observée. eval/analyse_echecs.md précise le format à remplir. Les erreurs d’installation ne sont pas utilisées pour prétendre satisfaire cette rubrique.',
        'Captures attendues : recherche_texte.png, recherche_photo.png, acces_refuse.png. Aucune capture de résultat n’est fabriquée. Les services doivent fonctionner, puis les trois situations doivent être réellement affichées et capturées. Le guide indique les questions et la route de refus à utiliser.'
    ])
    page('8. Reproduction, difficultés et organisation',[
        'Difficultés observées : Docker est installé mais son moteur ne répond pas ; PyTorch, Sentence Transformers, Qdrant, FastAPI et les OCR ne sont pas disponibles dans l’environnement de préparation. Le téléchargement demandé des dépendances a été refusé. La suite a donc été limitée aux bibliothèques déjà présentes et aux tests possibles.',
        'Pour terminer : démarrer Docker Desktop ; créer .env local avec scripts/init_env.py ; construire la pile Compose ; résoudre les révisions ; exécuter l’ingestion puis les benchmarks et l’évaluation. Rejouer pytest dans le conteneur sans ignorer les tests d’intégration. Examiner trois erreurs et effectuer les captures réelles.',
        'Le script de packaging doit contrôler toutes les preuves avant une archive finale. Le nom d’équipe reste KHARROUBI-LOULIDI. Le lien du dépôt est https://github.com/Ilyasjr3654/MaintiDoc ; le tag attendu est v0.2-L2. Ce tag n’est pas créé par cette préparation incomplète.',
        'Répartition proposée à confirmer : Ilyas Kharroubi relit corpus, annotations et sources de veille, puis analyse les échecs ; Ilyas Loulidi vérifie Compose, API, index et contrôle d’accès. Les deux exécutent la démonstration et contrôlent le ZIP. Aucune de ces tâches humaines n’est déclarée effectuée à leur place.',
        'Les sources du rapport, de la veille, les scripts, les questions et les tests sont fournis. Le présent PDF est un brouillon de préparation, pas la preuve d’un système complet déjà mesuré. Les éléments manquants sont signalés dans les résultats et doivent être complétés avant dépôt Classroom.'
    ])
    from reportlab.graphics.shapes import Drawing,Rect,String,Line
    drawing=Drawing(505,150)
    for x,y,label in [(0,100,'Corpus / inventaire'),(180,100,'Extraction et OCR'),(360,100,'Deux index Qdrant'),
                      (0,20,'Question et photo'),(180,20,'Filtre ACL + RRF'),(360,20,'Top 5 sourcé')]:
        drawing.add(Rect(x,y,145,35,rx=5,ry=5,fillColor=colors.HexColor('#EAF2F5'),strokeColor=TEAL))
        drawing.add(String(x+72,y+13,label,textAnchor='middle',fontName='ArialBoldL2',fontSize=9,fillColor=BLUE))
    for x1,y1,x2,y2 in [(145,117,180,117),(325,117,360,117),(430,100,250,55),(145,37,180,37),(325,37,360,37)]:
        drawing.add(Line(x1,y1,x2,y2,strokeColor=BLUE))
    pages[0]+=[Spacer(1,10),drawing]
    pages[1]+=[table(['Pratique','Décision L2'],[
        ('Provenance page / version','Implémentée dans chaque élément'),('Fusion par rangs','RRF k=60, trois branches'),
        ('Filtrage pré-recherche','Implémenté ; intégration à vérifier'),('Représentation visuelle des pages','Conservée en plus des figures'),
        ('Recherche lexicale / reranker','Reportés après le L2')],[210,301])]
    sample=ROOT/'tmp'/'corpus_generation'/'batterie_schema.png'
    if sample.is_file():
        pages[2]+=[p('Exemple d’illustration source du corpus (simulation, pas une capture de recherche).','SmallL2'),Image(str(sample),width=400,height=216)]
    pages[3]+=[p('Contrats des branches','H2L2'),table(['Branche','Entrée','Sortie'],[
        ('Texte','Question française','Passages / tableaux OCR'),('Question-image','Question française','Pages / figures'),
        ('Photo-image','Photo fournie','Figures similaires'),('Fusion','Rangs par élément','Cinq résultats avec citations')],[110,160,241])]
    with (ROOT/'eval'/'benchmark_outils.csv').open(encoding='utf-8',newline='') as f: bench=list(csv.DictReader(f))
    pages[4]+=[table(['Option','État observé','Qualité'],[(r['option'],r['status'],'Non mesurée') for r in bench],[180,140,191])]
    pages[5]+=[table(['Preuve','État'],[('Tests disponibles',f'{passed} réussites'),('Test réel Qdrant','Ignoré : client absent'),
        ('Module de tests HTTP','Ignoré : FastAPI absent'),('Extraction PDF, tables et pages','Test réel réussi'),('Scans sans couche texte','Test réel réussi')],[300,211])]
    pages[6]+=[table(['Configuration','Recall@5','MRR@10'],[('Texte seul','Non mesuré','Non mesuré'),('Texte et images fusionnés','Non mesuré','Non mesuré')],[235,138,138])]
    pages[7]+=[table(['Étape restante','Commande principale'],[('Démarrer la pile','docker compose up -d --build'),
        ('Verrouiller les modèles','python scripts/lock_models.py'),('Ingérer','python scripts/ingest.py --corpus corpus/'),
        ('Comparer les outils','python scripts/benchmark_outils.py'),('Mesurer le retrieval','python scripts/evaluer_recherche.py')],[145,366])]
    build_pdf(OUT/f'L2_MaintiDoc_{TEAM}_Rapport_BROUILLON.pdf',pages)


def main():
    OUT.mkdir(parents=True,exist_ok=True)
    sources();veille();report()
    print('Rapport de préparation et veille générés dans output/pdf/.')


if __name__=='__main__': main()
