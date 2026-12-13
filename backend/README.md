# ATHAR — backend (M1)

API FastAPI + SQLite (SQLModel) : étudiants pseudonymisés, cas, sorties des agents 1 à 6, validateur de plan, 4 verrous humains, journal d'audit, vues du dashboard. Toutes les données sont **synthétiques**.

## Démarrer (5 minutes)

```bash
python -m venv .venv
source .venv/bin/activate          # Windows : .venv\Scripts\activate
pip install -r requirements.txt
python -m app.seed                 # crée athar.db : 30 étudiants, 15 ressources, 4 cas
uvicorn app.main:app --reload      # http://localhost:8000/docs
```

Tests : `pytest -q` (27 tests : parcours de démo complet, garde-fous, authentification et droits).

> Base créée avant la version avec authentification ? Relancez `python -m app.seed` : la base est recréée avec les nouvelles tables.

## Se connecter

Tous les appels (sauf `/health` et `/auth/*`) demandent un jeton. Dans `/docs`, cliquez **Authorize** et entrez un email de démo et le mot de passe `Athar2026!`.

| Rôle | Email | Page d'accueil (`home`) |
|---|---|---|
| Case manager | `cm1@athar.demo` (cas 1, 2, 4), `cm2@athar.demo` (cas 3) | `/cases` |
| Relecteur autorisé | `relecteur@athar.demo` | `/cases` |
| Enseignant | `t03@athar.demo`, `t07@athar.demo`, `t11@athar.demo` | `/me/classes` |
| Personnel d'appui | `ss01@athar.demo`, `ss02@athar.demo` | `/me/actions` |
| Famille / étudiant | `famille0002@athar.demo`, `famille0003@athar.demo`, `etudiant0002@athar.demo` | `/me/student` |
| Direction | `direction@athar.demo` | `/dashboard/trends` |
| Admin | `admin@athar.demo` | `/admin/users` |
| Agents + orchestrateur | `agents@athar.demo` (jeton de 12 h) | `/cases` |

En ligne de commande :

```bash
TOKEN=$(curl -s -X POST localhost:8000/auth/login -H 'Content-Type: application/json' \
  -d '{"email":"agents@athar.demo","password":"Athar2026!"}' | python -c 'import sys,json;print(json.load(sys.stdin)["access_token"])')
curl -s localhost:8000/cases -H "Authorization: Bearer $TOKEN"
```

Pour développer sans jeton : `ATHAR_AUTH_DISABLED=1 uvicorn app.main:app --reload` (tout est autorisé, jamais en démo).
Régénérer les contrats après un changement de modèle : `python -m app.seed && python scripts/export_contracts.py`.

## Ce qu'il y a dans la base de démo

| Cas | Étudiant | Scénario | Statut |
|---|---|---|---|
| CASE-2026-001 | STU-0001 | Transport : absences lundi/vendredi après un déménagement | `new_case` — **point de départ de la démo** |
| CASE-2026-002 | STU-0002 | Accessibilité : notes en baisse à l'écrit, gêne visuelle | `active` (parcours complet, exemple pour le dashboard) |
| CASE-2026-003 | STU-0003 | Socio-économique : frais + travail le soir | `cause_analysis_pending` (attend le verrou 2) |
| CASE-2026-004 | STU-0004 | Fausse alerte : maladie avec certificat | `closed` au verrou 1 |

Plus 26 étudiants sans difficulté particulière, 12 semaines d'absences et de notes, et 15 ressources d'exemple autour de Tunis (marquées `is_sample`).

## Structure

```
app/
  main.py            app FastAPI, CORS pour le dashboard, en-têtes de sécurité
  security.py        bcrypt, JWT, require(rôles), accès par dossier
  enums.py           vocabulaire partagé (statuts, classes, rôles…)
  schemas.py         CONTRATS Pydantic des agents et des verrous
  models.py          tables SQLModel
  db.py              moteur SQLite, audit append-only
  routers/
    auth.py          connexion, jeton, /auth/me, changement de mot de passe
    me.py            espaces par rôle : /me/cases, /me/actions, /me/questionnaires, /me/student, /me/consents
    admin.py         comptes et répertoire de ressources
    students.py      étudiants, identité protégée, événements, import CSV (entrée A)
    cases.py         cas, sorties Agents 1/2/3/6, verrous, contexte agent, audit
    workflow.py      réponses, ressources, Agent 4, validateur, actions
    dashboard.py     résumé, alertes, tendances anonymisées, impact
  services/
    locks.py         logique des 4 verrous humains
    validator.py     règles déterministes du validateur de plan
    safety.py        escalade de risque urgent
  seed.py            données synthétiques
contracts/           openapi.json, schémas JSON, exemples de réponses
data/sample_import.csv
tests/test_api.py
```

Le détail de qui appelle quoi est dans **[CONTRACTS.md](CONTRACTS.md)**, et les diagrammes (cas d'utilisation, workflow) dans **[docs/DIAGRAMS.md](docs/DIAGRAMS.md)**.

## Pas encore fait (prochaines étapes M1)

- Chiffrement au repos des champs sensibles.
- Rafraîchissement planifié des données pour l'Agent 6.
- Passage à PostgreSQL si besoin (changer `ATHAR_DATABASE_URL`).
