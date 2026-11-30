# Analyse de trois défauts de recherche observés

Les défauts ci-dessous viennent des listes réellement mesurées. Un mauvais rang 1 ou une récupération incomplète peut subsister même si Recall@5 vaut 1 pour la question.

## Q01 - multimodal

Question : Que signifie ce triangle orange sur le banc batterie ? Attendus : batterie_voyant_orange p.1. Top 5 obtenu : batterie_rapport_v2 p.1 ; batterie_ambigu p.1 ; batterie_capteur p.1 ; batterie_schema p.1 ; batterie_securite p.1. Défaut : aucun attendu dans le top 5 ; rang du premier pertinent : 6.

Cause probable : Panneaux synthétiques visuellement proches ; les pages et figures voisines renforcent des candidats génériques dans la fusion. Piste de correction : Diversifier par page et tester des régions de figure plus discriminantes, sans modifier le filtre d’accès.

## Q11 - multimodal

Question : Le triangle orange seul suffit-il à reconnaître le banc ? Attendus : batterie_ambigu p.1;recharge_ambigu p.1. Top 5 obtenu : batterie_ambigu p.1 ; batterie_schema p.1 ; batterie_securite p.1 ; recharge_voyant_orange p.1 ; batterie_voyant_orange p.1. Défaut : couverture incomplète des pages attendues ; rang du premier pertinent : 1.

Cause probable : Proximité sémantique entre versions ou familles ; le score au moins-un ne garantit pas la couverture de toutes les sources attendues. Piste de correction : Diversifier les pages et versions dans les candidats, puis contrôler la couverture des références.

## Q02 - multimodal

Question : Que signifie ce triangle orange sur le banc recharge ? Attendus : recharge_voyant_orange p.1. Top 5 obtenu : recharge_schema p.1 ; recharge_voyant_orange p.1 ; recharge_ambigu p.1 ; recharge_ambigu p.1 ; recharge_photo p.1. Défaut : premier résultat incorrect malgré un attendu présent plus bas ; rang du premier pertinent : 2.

Cause probable : Panneaux synthétiques visuellement proches ; les pages et figures voisines renforcent des candidats génériques dans la fusion. Piste de correction : Diversifier par page et tester des régions de figure plus discriminantes, sans modifier le filtre d’accès.
