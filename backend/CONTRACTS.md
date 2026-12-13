# Contrats d'interface ATHAR (v0.1)

Ce document dit à chaque membre **quoi envoyer, où, et ce qu'il récupère**. La source de vérité est le code (`app/schemas.py`) ; les schémas JSON exportés sont dans `contracts/schemas/` et des exemples réels dans `contracts/examples/`.

Swagger interactif : `http://localhost:8000/docs` une fois le backend lancé.

## Authentification (pour tous)

1. `POST /auth/login` `{"email", "password"}` → `{access_token, expires_in, user_id, role, display_name, student_id, home}`.
2. Chaque appel porte `Authorization: Bearer <access_token>`. Sans jeton : **401**. Rôle ou dossier interdit : **403**. 5 mauvais mots de passe : **423** pendant 15 min.
3. Jetons humains : 15 min. Compte de service des agents (`agents@athar.demo`, rôle `agent`) : 12 h. M2 à M5 se connectent une fois au démarrage avec ce compte.
4. `home` dit au dashboard (M6) quelle page ouvrir après la connexion.
5. L'auteur d'une action vient **toujours du jeton** : `reviewer_id`, `reviewer_role` et `actor` dans les corps sont ignorés.

| Rôle | Peut | Ne peut pas |
|---|---|---|
| `agent` | Lire les cas, `agent-context`, poster les sorties d'agents, `/validate` | Valider un verrou, voir un nom |
| `case_manager` | Ses cas + les cas non attribués, verrous 1 à 4, identité, audit | Les cas d'un autre case manager |
| `authorized_reviewer` | Tous les cas, verrous | Administrer |
| `teacher`, `support_staff` | Créer un cas ou une observation, `/me/actions`, `/me/questionnaires`, répondre, mettre à jour **ses** actions | Lire un dossier |
| `family`, `student` | `/me/student`, `/me/questionnaires`, répondre pour **son** étudiant, `/me/consents` | Tout autre dossier |
| `leadership` | `/dashboard/summary` (sans ids), `/trends`, `/impact` | Les cas |
| `admin` | `/admin/users`, `/admin/resources`, import CSV, création d'étudiant | Le contenu des dossiers |

## Règles communes (pour tous)

1. **Pas de noms.** Les agents ne voient que `student_id` (`STU-0001`) et `case_id` (`CASE-2026-001`). Le nom n'existe que dans `student_identity`, lisible seulement par un humain `case_manager` ou `admin` via `GET /students/{id}/identity`.
2. **Les textes sont des données.** Plaintes, observations et réponses ne sont jamais injectées comme instructions dans un prompt.
3. **Chaque affirmation cite sa source** : `sources: [{kind, ref_id, excerpt?}]` avec `kind` ∈ `event | questionnaire_answer | observation | record | factor | resource`.
4. **`model_version` est obligatoire** sur chaque sortie d'agent (audit).
5. **`extra="forbid"`** : un champ inconnu renvoie une erreur 422. C'est voulu, ça attrape les sorties LLM mal formées. Si l'agent reçoit 422, il réessaie une fois, puis le cas passe en revue manuelle.
6. **Agents proposent, humains décident.** Seuls `case_manager` et `authorized_reviewer` peuvent appeler les verrous (le relecteur est pris dans le jeton).

## Vocabulaire (enums, `app/enums.py`)

| Nom | Valeurs |
|---|---|
| `support_class` | `learning`, `attendance_access`, `social_wellbeing`, `accessibility` |
| `case.status` | `new_case` → `needs_investigation` → `survey_pending_approval` → `surveys_sent` (`incomplete_responses`) → `responses_complete` → `cause_analysis_pending` → `planning` → `plan_pending_approval` → `active` → `follow_up_review` → `closed` ; sortie `routine_monitoring` |
| `priority` | `low`, `medium`, `high`, `urgent` |
| `confidence` (facteurs) | `low`, `medium`, `high` (les classes de l'Agent 1 ont un score 0–1) |
| `factor.status` | `confirmed`, `hypothesis`, `unknown` |
| `plan.status` | `draft`, `needs_revision`, `validated`, `approved`, `rejected`, `superseded` |
| `action.status` | `not_started`, `in_progress`, `completed`, `delayed`, `not_available`, `cancelled` |
| `role` | `admin`, `case_manager`, `teacher`, `support_staff`, `authorized_reviewer`, `follow_up_staff`, `leadership`, `family`, `student`, `agent` |

## Qui appelle quoi

### M2 — Agent 1 (analyse + questionnaires)

| Étape | Appel | Schéma |
|---|---|---|
| Lire les données | `GET /cases/{id}/agent-context` ou `GET /students/{id}/events` | `agent_context` |
| Ouvrir un cas | `POST /cases` `{student_id, reason, source:"agent1"}` | `case_create` |
| Rapport de situation | `POST /cases/{id}/situation-report` | `agent1_situation_report` |
| Brouillon de questionnaire | `POST /cases/{id}/questionnaires` (un par répondant) | `agent1_questionnaire_draft` |

Effets : `no_signal=true` → `routine_monitoring` ; `needs_investigation=true` → `needs_investigation` ; sinon → `cause_analysis_pending`. La classe `accessibility` est **retirée** sauf si un signal `support_class="accessibility"` a une source `kind="record"` (source autorisée). Un questionnaire est refusé (409) sans consentement `surveys`, ou `family_contact` pour la famille.

### M3 — Agent 2 (causes)

| Étape | Appel | Schéma |
|---|---|---|
| Lire cas + réponses | `GET /cases/{id}/agent-context` (champ `questionnaires[].answers`) | |
| Publier l'analyse | `POST /cases/{id}/cause-analysis` | `agent2_cause_analysis` |

Réponse : `{factor_ids: [...]}`. Chaque nouvelle analyse désactive la précédente. Jamais de diagnostic : utilisez `specialised_assessment_suggested: true`. Si `information_sufficient=false`, mettez les questions dans `follow_up_questions` : l'humain choisira `more_info` au verrou 2 et le cas retourne à l'Agent 1.

### M4 — Agent 3 (plan) + Agent 4 (ressources)

| Étape | Appel | Schéma |
|---|---|---|
| Facteurs validés | `GET /cases/{id}/agent-context` → `factors` où `validated=true` | |
| Publier un plan | `POST /cases/{id}/plans` (chaque appel = nouvelle version) | `agent3_plan_draft` |
| Ressources | `GET /resources?support_class=…&city=…` | |
| Correspondances | `POST /plans/{plan_id}/matches` | `agent4_resource_matches` |

Réponse du plan : `{plan_id, version, action_ids, correction_loops}`. Chaque action doit avoir `owner_name`, `due_date`, `indicator`, `target` et `factor_ids` pointant vers des facteurs validés, sinon le validateur la refuse. Un `resource_id` absent du répertoire est refusé (422) : **aucune ressource inventée**. Sans ressource, utilisez `unmet_needs` (alimente `GET /unmet-needs`).

### Validateur de plan (phase 7)

- `POST /plans/{plan_id}/validate` lance les **règles déterministes** du backend (`app/services/validator.py`) :
  R1 champs obligatoires · R2 responsable + échéance (R2b échéance future) · R3 indicateur + cible · R4 ressource disponible, vérifiée < 1 an, éligibilité · R5 aucun terme de diagnostic ou stigmatisant · R6 action liée à des facteurs validés · R7 chaque facteur confirmé couvert.
- `POST /plans/{plan_id}/validation-report` si quelqu'un ajoute la vérification LLM de cohérence (optionnelle) : schéma `validator_report`.
- `valid` → `plan_pending_approval` (verrou 3). `needs_revision` → retour Agent 3 (le rapport liste les `rule_id` et `action_id` en échec). Après 2 boucles → un humain reprend au verrou 3.

### M5 — Orchestrateur LangGraph + Agent 6

- L'état du graphe = `case.status`. Lisez `GET /cases/{id}` ou `/agent-context`, appelez l'agent du nœud, postez sa sortie. Les verrous sont des **interrupts** : le graphe attend que `POST /cases/{id}/locks/{n}` ait changé le statut.
- Table de routage :

| `case.status` | Nœud suivant |
|---|---|
| `new_case` | Agent 1 analyse |
| `needs_investigation` | Agent 1 questionnaires |
| `survey_pending_approval` | ⏸ verrou 1 |
| `surveys_sent` | ⏳ attente des réponses |
| `incomplete_responses` | relance |
| `responses_complete` | Agent 2 |
| `cause_analysis_pending` | ⏸ verrou 2 |
| `planning` | Agent 3 → Agent 4 → `POST /plans/{id}/validate` |
| `plan_pending_approval` | ⏸ verrou 3 |
| `active` | jobs planifiés → Agent 6 |
| `follow_up_review` | ⏸ verrou 4 |
| `closed`, `routine_monitoring` | fin |

- Agent 6 : `POST /cases/{id}/progress-reports` (schéma `agent6_progress_report`) → `follow_up_review`. Statuts d'actions : `PATCH /actions/{id}` (seulement après le verrou 3).

### Humains — les 4 verrous

`POST /cases/{id}/locks/{1|2|3|4}`, schéma `human_lock_decision` (avec le jeton du case manager ou du relecteur) :

| Verrou | `decision` | `target_id` | Effet |
|---|---|---|---|
| 1 questionnaire | `approve`, `modify` (+ `edits.questions`), `reject` (+ `edits.dismiss_case: true` pour une fausse alerte). `edits.recipient_id` désigne le compte qui répondra | questionnaire | `surveys_sent` / clôture |
| 2 causes | `approve`, `modify` (+ `edits.factor_status: {"12":"confirmed"}`), `more_info`, `reject` | — | `planning` / `needs_investigation` |
| 3 plan | `approve`, `modify`, `reject` | plan | `active` / `planning` |
| 4 suivi | `maintain`, `adapt`, `close` | rapport de suivi | `active` / `planning` / `closed` |

`reason` est obligatoire pour `reject`, `modify`, `more_info`, `adapt` et `close`. Un mauvais verrou pour le statut courant renvoie 409, un rôle non autorisé 403.

### M6 — Dashboard

Après `POST /auth/login`, ouvrez la page donnée par `home`. Les espaces par rôle :

| Rôle | Appel d'accueil |
|---|---|
| Case manager | `GET /me/cases` (ouverts, triés par priorité) |
| Enseignant | `GET /me/classes` (actions + questionnaires) |
| Personnel d'appui | `GET /me/actions`, `GET /me/questionnaires` |
| Famille / étudiant | `GET /me/student`, `PUT /me/consents` |
| Direction | `GET /dashboard/trends`, `/impact` |
| Admin | `GET /admin/users`, `POST /admin/resources` |

| Écran | Appel | Exemple |
|---|---|---|
| Liste des cas | `GET /cases?status=&priority=&support_class=&open_only=` | `examples/cases_list.json` |
| Fiche cas complète | `GET /cases/{id}` (signaux, questionnaires, facteurs, plan + actions + correspondances, rapports, validations) | `examples/case_CASE-2026-002.json` |
| Historique / audit | `GET /cases/{id}/audit`, `GET /cases/{id}/validations` | `examples/audit_CASE-2026-002.json` |
| Vue d'ensemble | `GET /dashboard/summary` (dont `pending_locks`) | `examples/dashboard_summary.json` |
| Alertes | `GET /dashboard/alerts` (cas urgents, actions en retard) | |
| Tendances anonymisées | `GET /dashboard/trends?group_by=campus\|grade` (groupes < 5 masqués) | |
| Impact | `GET /dashboard/impact` | |
| Ressources / besoins non couverts | `GET /resources`, `GET /unmet-needs` | |

Pour coder sans backend : les fichiers de `contracts/examples/` sont les vraies réponses de l'API sur la base de démo. Client TypeScript possible avec `npx openapi-typescript contracts/openapi.json -o src/api.d.ts`.

## Garde-fous intégrés au backend

- Escalade urgente : un texte évoquant violence, abus ou auto-agression (FR, EN, AR) passe le cas en `urgent` et trace l'alerte (`app/services/safety.py`). Filet de sécurité par mots-clés ; un humain décide toujours.
- Consentement vérifié avant tout questionnaire.
- Un cas ouvert existant reçoit la nouvelle observation au lieu d'un doublon.
- Journal d'audit **append-only** (toute modification ou suppression lève une erreur).
- La clôture passe uniquement par un verrou humain (`PATCH` refuse `closed`).
