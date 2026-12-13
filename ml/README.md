# NAJDA v2 – dépistage en deux étages + agent de notification

```
élève (33 features)
   │
   ▼  ÉTAGE 1 – Machine learning (XGBoost, calibré, seuil orienté rappel)
 normal ──────────────► rien
   │ anormal
   ▼  ÉTAGE 2 – Deep learning (MLP multi-label, entraîné sur les anormaux)
 difficultés d'apprentissage │ bien-être psychologique │ situation sociale critique
   │
   ▼  AGENT – brouillons pour parents / enseignant / direction / spécialiste
 file d'attente ──► VALIDATION HUMAINE ──► (consentement parental pour le spécialiste) ──► envoi
```

## Démarrage (dans l'ordre)
```bash
pip install -r requirements.txt
python data/generate_dataset_v2.py 4000 data      # (déjà fourni) régénère dataset + contacts fictifs
python train.py                                    # entraîne les 2 étages, ~15 s -> outputs/
python -m pytest -q tests                          # 8 tests
python run_agent.py --limit 15                     # l'agent prépare les messages (rien n'est envoyé)
python outbox_cli.py list --status pending_review
python outbox_cli.py show 1 4
python outbox_cli.py approve 1 2 3 4 --by "Votre nom"
python outbox_cli.py send                          # SIMULATION -> outputs/dryrun/
python outbox_cli.py send --live                   # envoi SMTP réel (variables SMTP_*), à n'utiliser qu'avec de vraies données
python outbox_cli.py audit                         # journal de toutes les actions
```
Reformulation optionnelle par un LLM : `pip install anthropic`, définir `ANTHROPIC_API_KEY` (et éventuellement
`ANTHROPIC_MODEL`), puis `python run_agent.py --llm`. Le texte reformulé repasse par les garde-fous ; sinon le modèle de message est conservé.
(Ce chemin LLM est testé avec un faux client, pas avec l'API réelle.)

## Ce qui a changé dans la base de données
Nouveau générateur `data/generate_dataset_v2.py` : 3 catégories latentes (apprentissage, psychologique, social critique),
`label_abnormal` = au moins une catégorie, 4 nouvelles features issues de notes anonymisées / d'observations de l'enseignant
(`participation_drop`, `kw_anxiety_or_low_mood`, `kw_irritability_or_aggression`, `kw_family_hardship`).
Aucun champ de santé, genre ou revenu. Les contacts (`contacts_demo.csv`) sont dans une **table séparée** et **fictifs**.

## Les garde-fous (volontaires, à garder)
1. **Aucun envoi automatique** : l'agent crée des brouillons `pending_review`. Seuls les messages approuvés par une personne partent.
2. **Consentement parental** (`consent_health_referral = yes`) obligatoire avant tout message à un spécialiste ; sinon `held_no_consent`.
3. **Pas de diagnostic, pas de chiffres** : un linter bloque tout message contenant un terme diagnostique, un score ou un nom de variable.
4. **Minimisation** : le message au spécialiste n'a que l'identifiant pseudonyme, jamais le nom de l'élève.
5. **Journal d'audit** (SQLite) et **anti-doublon** (30 jours).
6. Chaque message précise qu'il s'agit d'un signal de vigilance, pas d'un diagnostic.

## À savoir avant de présenter ou d'utiliser
- Données **synthétiques** : les scores valident le pipeline, pas la performance réelle.
- Les trois sorties sont des **signaux de vigilance**. Un « problème psychique » ne se déduit pas de notes et d'absences : le modèle aide à repérer, un professionnel évalue.
- Avant toute vraie donnée d'élèves : accord de l'établissement, consentement des parents, conformité à la loi tunisienne sur la protection des données personnelles (INPDP), et un protocole d'urgence humain (le modèle ne détecte pas une détresse immédiate).
- Les spécialités et actions sont dans `agent/policy.py` : à faire valider par un psychologue scolaire / un médecin.
