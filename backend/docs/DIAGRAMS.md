# Diagrammes du backend ATHAR

## Parcours utilisateur : de la connexion à la clôture

![Parcours](athar_parcours.svg)

Après la connexion, le jeton JWT porte le rôle et chaque rôle arrive dans son espace :

| Rôle | Page d'accueil | Voit | Fait |
|---|---|---|---|
| Case manager | File des cas | Dossiers de ses étudiants (nom ré-affiché), cas à valider, alertes urgentes | Crée des cas, valide les verrous 1 à 4, clôture |
| Enseignant | Mes classes | Ses classes, ses observations, ses questionnaires et actions | Observation, réponses, mise à jour de ses actions |
| Personnel d'appui | Mes actions | Actions et questionnaires assignés | Réponses, mise à jour de ses actions |
| Famille / étudiant | Mon espace | Ses données et son plan | Consentement, réponses |
| Direction | Tendances | Agrégats anonymes (groupes de 5 minimum) | Lecture des tendances et de l'impact |
| Admin | Configuration | La configuration, jamais les dossiers | Comptes, rôles, ressources, seuils, import CSV |

Connexion : `POST /auth/login` (bcrypt, JWT 15 min, blocage après 5 échecs) ; contrôle par rôle et par dossier sur chaque endpoint.

## Cas d'utilisation

![Cas d'utilisation](athar_usecase.svg)

Seuls `case_manager` et `authorized_reviewer` valident les verrous. Les agents ne voient jamais de nom.

## Workflow d'un cas (statuts, agents, verrous)

![Workflow](athar_workflow.svg)

Version texte (rendue par GitHub) :

```mermaid
stateDiagram-v2
    [*] --> new_case: POST /cases
    new_case --> routine_monitoring: Agent 1 no_signal
    new_case --> needs_investigation: Agent 1 situation-report
    new_case --> cause_analysis_pending: Agent 1 (info suffisante)
    needs_investigation --> survey_pending_approval: Agent 1 questionnaires
    survey_pending_approval --> surveys_sent: Verrou 1 approve/modify
    survey_pending_approval --> needs_investigation: Verrou 1 reject
    survey_pending_approval --> closed: Verrou 1 reject + dismiss_case
    surveys_sent --> incomplete_responses: réponse incomplète
    incomplete_responses --> responses_complete: complétée
    surveys_sent --> responses_complete: toutes les réponses
    responses_complete --> cause_analysis_pending: Agent 2 cause-analysis
    cause_analysis_pending --> planning: Verrou 2 approve/modify
    cause_analysis_pending --> needs_investigation: Verrou 2 more_info
    cause_analysis_pending --> responses_complete: Verrou 2 reject
    planning --> planning: Agent 3 plan, Agent 4 matches, validateur needs_revision (2 max)
    planning --> plan_pending_approval: validateur valid
    plan_pending_approval --> active: Verrou 3 approve
    plan_pending_approval --> planning: Verrou 3 modify/reject
    active --> follow_up_review: Agent 6 progress-report
    follow_up_review --> active: Verrou 4 maintain
    follow_up_review --> planning: Verrou 4 adapt
    follow_up_review --> closed: Verrou 4 close
    routine_monitoring --> [*]
    closed --> [*]
```
