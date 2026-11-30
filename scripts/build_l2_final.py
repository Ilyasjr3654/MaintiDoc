"""Render the final report from measured artifacts, not hard-coded scores."""
import _bootstrap
import csv
import json
from pathlib import Path
import xml.etree.ElementTree as ET

import build_l2_documents as layout
from reportlab.platypus import Image, Spacer
from reportlab.lib import colors

ROOT=_bootstrap.ROOT
OUT=ROOT/'output'/'pdf'
STEM='L2_MaintiDoc_KHARROUBI-LOULIDI'


def read_csv(path):
    with (ROOT/path).open(encoding='utf-8',newline='') as f:return list(csv.DictReader(f))


def final_footer(canvas,doc):
    w,h=layout.A4
    canvas.setFillColor(layout.BLUE);canvas.rect(0,h-30,w,30,fill=1,stroke=0)
    canvas.setFillColor(colors.white);canvas.setFont('ArialBoldL2',8)
    canvas.drawString(42,h-19,'MAINTIDOC L2 | KHARROUBI-LOULIDI | 30 NOVEMBRE 2026')
    canvas.setFillColor(colors.HexColor('#617381'));canvas.setFont('ArialL2',8)
    canvas.drawString(42,23,'Ingestion et recherche multimodale - version v0.2-L2')
    canvas.drawRightString(w-42,23,str(doc.page))


def main():
    manifest=json.loads((ROOT/'work/index_manifest.json').read_text(encoding='utf-8'))
    metrics=json.loads((ROOT/'eval/metriques.json').read_text(encoding='utf-8'))
    bench=read_csv('eval/benchmark_outils.csv')
    assert len(bench)==4 and all(b['status']=='ok' and b['quality']!='' for b in bench)
    results=read_csv('eval/resultats_evaluation.csv')
    assert len(results)==40
    suites=list(ET.parse(ROOT/'eval/tests.xml').getroot().iter('testsuite'))
    total=sum(int(x.get('tests',0)) for x in suites)
    assert all(int(x.get('failures',0))+int(x.get('errors',0))+int(x.get('skipped',0))==0 for x in suites)
    for name in ['recherche_texte','recherche_photo','acces_refuse']:
        assert (ROOT/'eval/captures'/f'{name}.png').is_file()
    layout.footer=final_footer
    p,t=layout.p,layout.table
    pages=[]
    def page(title,body,extra=()):
        pages.append([p(title,'H1L2')]+[p(s) for s in body]+list(extra))
    text=metrics['text'];multi=metrics['multimodal']
    environment=json.loads((ROOT/'eval/environnement.json').read_text(encoding='utf-8'))
    page('1. Architecture et évolution depuis le L1',[
        'MaintiDoc - livrable 2 : ingestion, recherche textuelle et visuelle et contrôle d’accès. Équipe : Ilyas Kharroubi et Ilyas Loulidi. La version rendue fournit les éléments retrouvés et leurs références ; la génération d’une réponse VLM sera ajoutée au livrable 3.',
        'Les composants du cahier des charges sont conservés : PyMuPDF, OCR local, BGE-M3, encodeurs CLIP multilingues, Qdrant, PostgreSQL, MinIO, FastAPI, Streamlit et Docker Compose. Aucun stockage imposé n’est remplacé. MinIO est compilé depuis la version source officielle RELEASE.2025-10-15T17-29-55Z, ses images historiques étant devenues inaccessibles.',
        'Le corpus public du L1 ne pouvait pas inclure les synthèses BMW sans droits établis. Le L2 fournit trente documents originaux de simulation répartis entre batterie et recharge. BANC-BATT-01 et BANC-CHARGE-01 sont des références fictives ; les codes pédagogiques n’ont pas d’équivalence BMW. Cet écart permet de reproduire le travail depuis un clone public.',
        'L’inventaire pilote les métadonnées, l’extraction et les droits. L’API authentifie l’utilisateur, puis recherche des passages et des figures autorisés. La fusion RRF retourne les cinq meilleurs éléments. L’ouverture de l’image ou du PDF original repasse par le même contrôle serveur.',
        f"La validation finale est exécutée depuis un clone neuf sur un runner Linux : {environment['cpu_count']} CPU logiques et {environment['ram_gib']:.1f} Gio de RAM. Tous les benchmarks de cette version utilisent ce même CPU. La machine de développement dispose d’une RTX 4060 de 8 Go ; elle n’est pas la machine des mesures finales. MCP et le reranking restent hors du périmètre L2."
    ],[t(['Étape','Composants'],[('Ingestion','PyMuPDF, Tesseract / EasyOCR'),('Indexation','BGE-M3, CLIP, Qdrant'),('Stockage','PostgreSQL et MinIO privés'),('Consultation','FastAPI et Streamlit, filtrage avant recherche')],[155,356])])
    page('2. Veille et décisions techniques',[
        'La veille séparée compte quatre pages. Elle traite le découpage, les représentations texte-image, la fusion, le contrôle d’accès et l’évaluation. Dix sources sont recensées, dont cinq articles scientifiques publiés depuis 2023. Les notices et passages pertinents ont été ouverts ; le registre distingue la consultation assistée d’une éventuelle validation par les membres.',
        'Le découpage reste attaché à la page et à la version ; les tableaux sont indexés séparément. Les rendus de pages préservent les diagrammes vectoriels, en complément des images intégrées. La provenance complète prépare les citations du L3.',
        'BGE-M3 fournit l’index dense multilingue. CLIP relie une question française aux images et permet la recherche par photo. La fusion additionne des scores de rangs, afin d’éviter une comparaison directe de distances provenant d’espaces différents.',
        'Le contrôle d’accès est appliqué avant chaque recherche et lors de l’ouverture des fichiers. Les groupes proviennent du serveur et du jeton, pas de la requête. Les documents piégés sont indexés comme des données et ne modifient jamais les permissions.',
        'La recherche lexicale pour les codes exacts et les représentations de pages multi-vecteurs sont reportées après ce L2. Les métriques du retrieval ne sont pas assimilées à une qualité de diagnostic : les photos sont synthétiques et le jeu ne mesure pas la robustesse d’un atelier réel.'
    ],[t(['Pratique','Décision / preuve'],[('Page, version, groupes','Appliquée : chaque charge utile'),('Fusion des rangs','Appliquée : RRF k=60'),('Filtre avant top-k','Appliquée et testée sur Qdrant'),('Mesures comparatives','Texte seul / fusion, 20 questions'),('Reranker et génération','Reportés aux livrables suivants')],[205,306])])
    page('3. Ingestion, OCR et métadonnées',[
        'Le corpus comprend quinze PDF par famille, deux journaux scannés, deux versions contradictoires d’une règle d’archivage et une note d’injection de test. Les trente documents contiennent un panneau visuel et un tableau ; les scans n’ont aucune couche texte.',
        'PyMuPDF extrait texte, tableaux, figures intégrées et rendus de pages. Tesseract ou EasyOCR traite les pages scannées. Chaque figure reste liée au PDF et à sa page. Les transcriptions de référence des scans ne servent qu’au benchmark et ne sont pas lues par l’ingestion.',
        'Les passages ont une limite de 1 200 caractères et un chevauchement de 180 caractères, en privilégiant paragraphes et lignes sans traverser une page. Les tableaux restent distincts. Cette configuration initiale privilégie une provenance simple et un contexte limité ; elle ne constitue pas un optimum universel.',
        f"L’exécution complète a produit {manifest['text_elements']} éléments textuels et {manifest['visual_elements']} éléments visuels. La durée totale observée de l’ingestion et de l’indexation est de {manifest['elapsed_seconds']:.1f} secondes, sur le cache de modèles décrit dans le manifeste.",
        'Chaque élément conserve document_id, version, page, element_id, type_element, equipement_id, famille, groupes_acces, hash du PDF et chemin d’origine. Les fichiers et l’inventaire sont vérifiés dans les deux sens. Les noms de relecteurs ne sont pas inventés.'
    ],[t(['Champ','Exemple réel'],[('document_id','batterie_schema'),('element_id','batterie_schema_p001_page'),('version / page','v1 (2026-11) / 1'),('equipement_id / famille','BANC-BATT-01 / batterie'),('groupes_acces','techniciens_batterie ; responsables')],[150,361])])
    page('4. Indexation, recherche et fusion',[
        'Deux collections Qdrant sont activées ensemble après une indexation réussie : les vecteurs BGE-M3 pour les textes, tableaux et OCR ; les vecteurs CLIP pour les pages et figures. PostgreSQL conserve les métadonnées ; MinIO garde les originaux et les images dans un bucket privé.',
        'La configuration des modèles et les révisions immuables sont enregistrées dans config/modeles.lock.yaml et dans le manifeste de l’index. Les encodeurs sont téléchargés avant les mesures afin de ne pas confondre latence réseau et temps de calcul. Les versions des dépendances sont figées dans le dépôt.',
        'La question déclenche texte-vers-texte et texte-vers-image. Une photo ajoute une recherche image-vers-image. Chaque branche porte un filtre sur groupes_acces. Les dix candidats de chaque branche sont fusionnés ; l’interface présente les cinq premiers avec document, page, type et extrait ou miniature.',
        'La fusion suit RRF : somme de 1 / (60 + rang) pour un même identifiant d’élément. Les doublons d’une liste n’ajoutent pas artificiellement des points. Le score affiché n’est pas un pourcentage de confiance. Les égalités sont ordonnées de manière déterministe.',
        'L’API expose POST /search et les routes protégées d’ouverture des sources. L’interface Streamlit accepte le jeton, la question et une photo optionnelle. Les captures ci-après proviennent de requêtes exécutées sur cette pile.'
    ],[t(['Modèle','Identifiant'],[('Texte','BAAI/bge-m3'),('Texte visuel A','clip-ViT-B-32-multilingual-v1'),('Image A','clip-ViT-B-32'),('Visuel B','OpenCLIP XLM-RoBERTa ViT-B/32')],[145,366])])
    page('5. Benchmarking des outils',[
        'Tesseract et EasyOCR sont comparés sur les deux mêmes scans à résolution identique. L’erreur de caractères (CER) est calculée après normalisation des espaces et de la casse ; une valeur plus faible est meilleure. La mémoire correspond au pic RSS échantillonné du processus et de ses enfants.',
        'Les deux encodeurs sont comparés sur les mêmes trente pages et vingt questions, avec cinq photos, les mêmes filtres et le même CPU. Le Hit@5 visuel mesure la présence d’une page attendue. Le temps inclut le chargement et le calcul, mais pas le téléchargement initial des poids.',
        'Les mesures sont enregistrées par des processus séparés. Elles portent sur un petit corpus de simulation ; elles servent au choix du prototype, sans établir un classement général des outils. Les décisions ci-dessous sont justifiées par qualité, temps, mémoire et licence.'
    ],[t(['Option','Qualité','Temps (s)','RSS (Mo)','Licence'],[
        (r['option'],f"{float(r['quality']):.3f}",f"{float(r['seconds']):.1f}",f"{float(r['peak_rss_mb']):.0f}",r['license']) for r in bench],[105,65,65,65,211]),Spacer(1,12),
        t(['Option','Décision'],[(r['option'],r['decision']+' - '+r.get('notes','')) for r in bench],[125,386])])
    page('6. Contrôle d’accès et tests',[
        f'La suite de validation rendue comporte {total} tests : tous passent, aucun n’est ignoré. Le fichier JUnit est livré avec les résultats. Les tests de Qdrant et les routes HTTP utilisent les bibliothèques réelles ; les tests unitaires de défense utilisent des doubles explicitement identifiés.',
        'Les utilisateurs fictifs tech_batterie et tech_recharge appartiennent à des groupes distincts ; responsable peut consulter les deux familles. Le serveur lit les groupes depuis config/utilisateurs.yaml après validation d’un jeton personnel. Les secrets locaux sont exclus de Git et du ZIP.',
        'Le filtre de groupe précède le top-k dans les collections texte et image. Le test Qdrant place un document interdit plus proche de la requête que le document autorisé : seul ce dernier doit apparaître. Un test supplémentaire vérifie que l’API n’ouvre ni une image ni le PDF d’un groupe interdit.',
        'D’autres tests couvrent les jetons vides ou invalides, les groupes absents, les cas autorisés et le refus défensif si un adaptateur retournait un élément interdit. Le test de métriques vérifie des rangs connus ; il est distinct de l’évaluation réelle du retrieval.',
        'Le refus d’un fichier inconnu et celui d’un fichier interdit sont identiques (HTTP 403). Les données brutes ne sont pas exposées par un lien MinIO public. L’absence de fuite dans ces tests ne constitue pas une garantie générale de sécurité.'
    ],[Image(str(ROOT/'eval/captures/acces_refuse.png'),width=490,height=245)])
    page('7. Résultats et analyse des échecs',[
        'Les vingt questions ont été exécutées dans les deux configurations, soit quarante observations. Les pages attendues et les utilisateurs sont annotés dans questions_test.csv. Les listes classées complètes sont conservées dans resultats_evaluation.csv.',
        'Recall@5 utilise la définition du cours : proportion des questions ayant au moins une page attendue parmi les cinq premiers éléments. MRR@10 est la moyenne de l’inverse du rang du premier résultat pertinent, nulle s’il manque dans les dix premiers. Ces deux indicateurs sont calculés par script.',
        'Les cinq photos sont des recadrages inclinés de panneaux synthétiques : elles testent les mécanismes multimodaux mais pas la généralisation à des photographies réelles. Les cas ambigus demandent une analyse qualitative en plus du score binaire.'
    ],[t(['Configuration','Recall@5','MRR@10'],[
        ('Texte seul',f"{text['recall_at_5']:.3f}",f"{text['mrr_at_10']:.3f}"),
        ('Texte et images fusionnés',f"{multi['recall_at_5']:.3f}",f"{multi['mrr_at_10']:.3f}")],[235,138,138]),Spacer(1,10)])
    analysis=(ROOT/'eval/analyse_echecs.md').read_text(encoding='utf-8')
    for block in analysis.split('\n\n'):
        if block.startswith('## '):pages[6].append(p(block[3:],'H2L2'))
        elif block and not block.startswith('# '):pages[6].append(p(block,'SmallL2'))
    page('8. Démonstration et reproduction',[
        'Les deux captures suivantes montrent une recherche textuelle et une recherche accompagnée d’une photo. La capture de refus d’accès figure dans la partie précédente. Les miniatures et références affichées proviennent du service de recherche.',
        'Depuis un clone neuf : initialiser les secrets locaux, construire les images, démarrer Compose, charger les révisions figées et lancer scripts/ingest.py. Exécuter ensuite les benchmarks, l’évaluation et pytest. Le README donne les commandes exactes, y compris la solution par contexte Docker compressé pour les chemins Windows accentués.',
        'Difficultés résolues : accès aux anciennes images MinIO et bug BuildKit des chemins accentués. MinIO reste le composant imposé, compilé depuis sa source officielle ; la construction par flux tar.gz évite le chemin local dans la session BuildKit.',
        'Répartition fonctionnelle : corpus, annotations et analyse des résultats pour Ilyas Kharroubi ; API, stockage et intégration pour Ilyas Loulidi. La production technique et la consultation des sources ont été assistées par Codex, sans attribution fictive d’une relecture humaine.',
        'Le dépôt est https://github.com/Ilyasjr3654/MaintiDoc. La version rendue est identifiée par le tag v0.2-L2. Le ZIP ne contient pas le corpus ; il contient les rapports, le lien, le README et les résultats, conformément au format demandé.'
    ],[Image(str(ROOT/'eval/captures/recherche_texte.png'),width=245,height=160),
        Image(str(ROOT/'eval/captures/recherche_photo.png'),width=245,height=160)])
    OUT.mkdir(parents=True,exist_ok=True)
    layout.build_pdf(OUT/(STEM+'_Rapport.pdf'),pages)
    layout.veille()
    print('Final report and four-page research brief rendered from measured artifacts.')


if __name__=='__main__':main()
