# Veille RAG multimodal - MaintiDoc L2

Équipe KHARROUBI-LOULIDI - 29 novembre 2026

## Méthode et périmètre de lecture

Questions de départ : comment conserver la page d'origine, retrouver un schéma avec une question française, empêcher une récupération interdite et comparer honnêtement texte seul et multimodal ? Les notices scientifiques et résumés des articles [S1]-[S5], les sections de documentation [S6]-[S8] et les cartes de modèles [S9]-[S10] ont été ouverts par l'assistant le 29 novembre 2026. Les articles datés de 2023 à 2025 apportent des pistes ; les documentations précisent les interfaces. Cette consultation ciblée n'est pas une lecture intégrale des articles. La relecture et la validation par les deux étudiants restent à effectuer ; aucune vérification humaine n'est attribuée à leur place.

## Fiche 1 - Découpage, pages et provenance

Problème : un passage arbitraire peut couper un tableau ou perdre le lien vers une figure. Approches : fenêtres de taille fixe avec chevauchement, découpage selon les séparateurs et la structure, ou représentation de la page entière. Le séparateur récursif de LangChain privilégie les paragraphes et lignes avant les mots [S7]. Cela facilite des segments lisibles mais ne reconstruit pas à lui seul la structure d'un tableau.

Choix MaintiDoc : PyMuPDF extrait le texte par page ; les passages de 1 200 caractères ont un chevauchement de 180 caractères et sont bornés à la page. Les tableaux sont des éléments distincts ; les rendus de pages conservent les schémas vectoriels. Ces valeurs sont une configuration initiale à comparer, pas un optimum démontré. Les métadonnées identifient document, version, page, élément, famille et groupes. Le hash du fichier facilite le diagnostic d'un index obsolète. Le formatage et les erreurs d'OCR peuvent encore brouiller l'ordre de lecture. L'équipe vérifiera visuellement deux scans et plusieurs tableaux avant d'interpréter les métriques.

## Fiche 2 - Représentations texte et image

Problème : les schémas et voyants ne sont pas toujours décrits dans les passages. BGE-M3 propose des représentations multilingues et plusieurs modes de recherche [S1]. Au L2, le code n'utilise que son embedding dense. Le résultat attendu reste un élément documentaire, pas une réponse générée.

Pour les images, deux familles CLIP multilingues sont prévues : texte multilingue distillé avec image CLIP ViT-B/32 [S9], et OpenCLIP avec XLM-RoBERTa [S10]. Elles permettent texte-vers-image et image-vers-image, mais une ressemblance n'établit ni une identité d'équipement ni une panne. Leur qualité doit être comparée sur les mêmes trente documents, vingt questions et cinq images de requête.

ColPali montre une autre direction : encoder directement les pages avec des représentations visuelles à interaction tardive [S3]. Cette option ne remplace pas silencieusement l'encodeur compatible CLIP exigé au L2. Elle est reportée à une étude ultérieure, après une mesure adaptée au matériel. Pour MaintiDoc, conserver les images originales et les rendus de pages prépare cette comparaison tout en évitant de perdre les schémas dessinés en vectoriel.

## Fiche 3 - Fusion et choix de récupération

Problème : les scores de deux modèles n'ont pas nécessairement la même échelle. Approches : normaliser les scores, pondérer les branches ou fusionner leurs rangs. La documentation Qdrant présente notamment la fusion RRF [S6]. MaintiDoc retient une somme des inverses de 60 plus le rang : une branche texte, une branche question-vers-image et, si une photo existe, une branche photo-vers-image. Les doublons d'une même liste ne renforcent pas un résultat ; les égalités sont départagées de façon stable par identifiant.

Avantage : la fusion ne dépend pas directement des scores bruts. Limite : elle ne garantit pas qu'une branche médiocre améliore les cinq premiers résultats ; plusieurs éléments d'une même page peuvent aussi occuper plusieurs places. Les deux configurations seront donc mesurées séparément. La recherche par mots-clés est reportée en semaine 5 pour les codes exacts ; elle n'est pas annoncée comme implémentée. Le panorama RAG distingue récupération, augmentation et génération [S2] : le périmètre L2 s'arrête ici à la récupération.

## Fiche 4 - Accès et ouverture des sources

Problème : masquer une source après la recherche peut divulguer des métadonnées et retire des candidats pertinents du top-k. Qdrant permet des conditions sur la charge utile [S6]. Le groupe provient de la configuration serveur liée au jeton ; le client ne peut pas fournir ses propres groupes.

Choix MaintiDoc : les deux recherches Qdrant portent le filtre groupes_acces avant le top-k. La consultation d'une image ou du PDF original repasse par une route authentifiée qui consulte les métadonnées PostgreSQL. MinIO reste privé. Un contrôle défensif refuse toute réponse d'adaptateur qui contient un élément interdit. Les utilisateurs fictifs batterie, recharge et responsable ont des permissions différentes. Les tests sans modèle vérifient ces règles ; le test utilisant réellement Qdrant est explicitement ignoré si son client n'est pas installé. Ce statut doit rester visible dans le rapport et ne prouve pas l'intégration complète. Une relecture des chemins, des secrets et des accès aux services internes reste nécessaire avant une exposition réseau.

## Fiche 5 - Évaluation et limites des preuves

Problème : un exemple convaincant ne mesure pas la robustesse. Le panorama RAG traite aussi l'évaluation [S2]. MaintiDoc compare les deux modes sur vingt questions annotées document/page. Recall@5 suit exactement la définition du cours : proportion de questions ayant au moins une page attendue parmi les cinq premiers résultats. MRR@10 est l'inverse du premier rang pertinent, nul s'il est absent. Les tests de métriques utilisent des rangs connus ; ils ne se substituent pas à une exécution des modèles.

Les photos sont des recadrages inclinés de panneaux synthétiques. Elles facilitent un test reproductible, mais elles ne représentent pas un atelier réel. Les cas ambigus et contradictoires nécessitent une analyse qualitative, car trouver une seule page n'établit pas que toutes les versions sont reconnues. Les travaux sur les longs contextes montrent que la présence d'information ne garantit pas son bon usage par un générateur [S4] ; le L3 devra donc évaluer séparément les réponses. La récupération active pendant la génération [S5] est reportée : elle dépasse le périmètre L2 et ajouterait des décisions difficiles à évaluer maintenant.

## Synthèse des décisions

| Bonne pratique | Sources | Décision | Traduction dans MaintiDoc |
|---|---|---|---|
| Passages bornés à la page et séparateurs | S7, S8 | appliquée | ingestion.split_text, page conservée |
| Conserver tableaux et pages rendues | S3, S8 | appliquée | éléments table, page et figure |
| Représentation texte multilingue | S1 | appliquée | BGE-M3 dense |
| Fusion par rangs | S6 | appliquée | recherche.rrf, k=60 |
| Filtrage avant top-k et ouverture protégée | S6 | appliquée | ACL serveur, Qdrant et routes privées |
| Comparaison texte / multimodal | S2 | appliquée | evaluer_recherche.py et métriques séparées |
| Recherche lexicale pour codes exacts | S2 | reportée semaine 5 | comparer BM25 et dense |
| Pages multi-vecteurs ColPali | S3 | reportée après L2 | benchmark distinct nécessaire |
| Recherche active durant la génération | S5 | écartée pour L2 | génération demandée en semaine 3 |
| Évaluer la réponse séparément du retrieval | S4 | reportée semaine 3 | contrôle citations et fidélité |

## Sources numérotées

[S1] Chen et al., M3-Embedding, 2024 (révision 2025). https://arxiv.org/abs/2402.03216

[S2] Gao et al., Retrieval-Augmented Generation for Large Language Models: A Survey, 2023 (révision 2024). https://arxiv.org/abs/2312.10997

[S3] Faysse et al., ColPali: Efficient Document Retrieval with Vision Language Models, 2024 (révision 2025). https://arxiv.org/abs/2407.01449

[S4] Liu et al., Lost in the Middle: How Language Models Use Long Contexts, 2023. https://arxiv.org/abs/2307.03172

[S5] Jiang et al., Active Retrieval Augmented Generation, 2023. https://arxiv.org/abs/2305.06983

[S6] Qdrant, Filtering et Hybrid Queries, documentation courante, date de publication non affichée. https://qdrant.tech/documentation/search/filtering/ ; https://qdrant.tech/documentation/search/hybrid-queries/

[S7] LangChain, Splitting recursively, documentation courante, date non affichée. https://docs.langchain.com/oss/python/integrations/splitters/recursive_text_splitter

[S8] PyMuPDF, Page, documentation courante, date non affichée. https://pymupdf.readthedocs.io/en/latest/page.html

[S9] Sentence Transformers, clip-ViT-B-32-multilingual-v1, carte de modèle. https://huggingface.co/sentence-transformers/clip-ViT-B-32-multilingual-v1

[S10] LAION, CLIP-ViT-B-32-xlm-roberta-base-laion5B-s13B-b90k, carte de modèle. https://huggingface.co/laion/CLIP-ViT-B-32-xlm-roberta-base-laion5B-s13B-b90k
