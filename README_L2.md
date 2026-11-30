# MaintiDoc L2 - KHARROUBI-LOULIDI

Ilyas Kharroubi et Ilyas Loulidi. Recherche documentaire multimodale avec contrôle d'accès. Version de remise : `v0.2-L2`. Les mesures et captures finales sont produites depuis un clone neuf par le workflow GitHub « Validation et ZIP L2 » et conservées dans `eval/`.

## Installation

Prérequis : Git, Docker Desktop ou Docker Engine actif et Python 3.12. Le profil livré utilise le CPU ; la RTX 4060 de 8 Go de la machine de développement n'est pas nécessaire. Les caractéristiques de la machine des mesures finales sont enregistrées dans `eval/environnement.json`.

```bash
git clone --branch v0.2-L2 https://github.com/Ilyasjr3654/MaintiDoc.git
cd MaintiDoc
python scripts/init_env.py
docker compose up -d --build
docker compose exec -T api python scripts/warm_models.py
docker compose exec -T api python scripts/ingest.py --corpus corpus/
docker compose exec -T api python scripts/evaluer_recherche.py
docker compose exec -T api pytest tests/ -q
```

Sur Windows, si BuildKit échoue à cause d'un chemin accentué, construire les images en envoyant un contexte compressé :

```powershell
python scripts/build_images.py --component all
docker compose up -d --no-build
```

MinIO est construit depuis sa version source officielle figée `RELEASE.2025-10-15T17-29-55Z`, ses anciennes images publiques n'étant plus accessibles. Les autres composants imposés restent Qdrant, PostgreSQL, PyMuPDF, FastAPI et Streamlit.

L'interface est sur http://localhost:8501 et la documentation de l'API sur http://localhost:8000/docs. Le script `init_env.py` crée des jetons locaux aléatoires dans `.env`, ignoré par Git. Saisir le jeton voulu dans Streamlit ; ne pas copier les secrets dans le dépôt ou dans les captures. Les groupes sont définis côté serveur dans `config/utilisateurs.yaml`.

## Recherche et accès aux sources

`POST /search` reçoit un formulaire `question`, `mode` (`text` ou `multimodal`) et une `photo` facultative. L'en-tête `Authorization: Bearer <jeton>` est obligatoire. Le mode multimodal combine texte-vers-texte, question-vers-image et, si une photo existe, image-vers-image, par RRF (k=60). Les cinq résultats contiennent document, version, page, type d'élément, extrait et score.

Les routes `/elements/{element_id}/image` et `/elements/{element_id}/document` exigent aussi le jeton et vérifient les droits avant de charger l'objet. Un technicien recharge ne peut pas ouvrir une page batterie. Le groupe n'est jamais accepté depuis un paramètre fourni par le client ; MinIO est privé.

## Corpus et index

Le corpus L2 contient trente documents originaux de simulation, quinze batterie et quinze recharge, deux scans sans couche texte, une paire contradictoire et une injection de test. BANC-BATT-01 et BANC-CHARGE-01 sont des références fictives, sans spécification constructeur BMW. Les anciens fichiers ajoutés par l'équipe dans `data/bmw_i3/` restent distincts du corpus L2 `corpus/`.

Les PDF et l'inventaire sont contrôlés dans les deux sens. PyMuPDF extrait les textes, tableaux, figures et rendus de pages ; l'OCR local complète les scans. Les passages sont bornés à la page, limités à 1 200 caractères avec 180 caractères de chevauchement. Les figures originales, pages et PDF sont stockés dans MinIO ; PostgreSQL conserve leurs métadonnées ; Qdrant contient deux index.

Texte : `BAAI/bge-m3` dense (512 tokens maximum). Visuel A : texte `sentence-transformers/clip-ViT-B-32-multilingual-v1` et image `sentence-transformers/clip-ViT-B-32`. Visuel B : OpenCLIP XLM-RoBERTa ViT-B/32. La sélection mesurée est dans `eval/choix_outils.json`, les révisions immuables dans `config/modeles.lock.yaml`. `scripts/lock_models.py` sert à préparer une nouvelle révision ; ne pas le relancer pour reproduire le tag figé.

Le manifeste d'indexation enregistre les modèles, collections, compteurs et temps total. La copie du manifeste final est dans `eval/index_manifest.json`. Après une nouvelle ingestion, redémarrer l'API pour qu'elle utilise les nouvelles collections : `docker compose restart api`.

## Benchmarks et évaluation

```bash
docker compose exec -T api python scripts/benchmark_outils.py --kind all
docker compose exec -T api python scripts/evaluer_recherche.py
```

Deux OCR et deux encodeurs sont comparés sur les mêmes données et la même machine. Les poids sont préchargés avant chronométrage. Les résultats indiquent qualité (CER ou Hit@5), secondes, pic RSS, licence et décision. Les mesures sont propres au petit corpus synthétique ; elles ne constituent pas une évaluation d'atelier réel.

`eval/questions_test.csv` contient vingt questions, dont cinq avec image et trois cas ambigus ou contradictoires. Le script produit quarante observations pour les deux configurations et calcule Recall@5 selon la définition du cours (au moins une page attendue dans les cinq premiers résultats), ainsi que MRR@10. Les défauts de classement réellement observés sont analysés dans `eval/analyse_echecs.md`.

Les images de requête sont des recadrages inclinés de panneaux synthétiques ; cette proximité avec les sources limite la généralisation des scores. Aucun reranker ni générateur VLM n'intervient au L2.

## Preuves et remise

La suite de tests vérifie l'extraction réelle, les métriques, RRF, les permissions et les routes HTTP. La livraison finale exige zéro test ignoré. Le rapport JUnit, les trois captures Streamlit et les métriques sont dans `eval/`. Les sources de la veille et leur registre sont dans `docs/veille/` ; les schémas dans `docs/diagrammes/`.

Les productions et vérifications par Codex sont attribuées explicitement à l'assistant. Aucune relecture humaine n'est inventée au nom d'un étudiant. L'équipe reste responsable du contenu rendu.

Le workflow construit les rapports à partir des mesures, puis le script `package_l2.py` contrôle les preuves avant de produire `L2_MaintiDoc_KHARROUBI-LOULIDI.zip`. L'archive a un dossier racine unique contenant le rapport, la veille, le lien GitHub avec le tag, ce README et les résultats. Le corpus reste dans GitHub.
