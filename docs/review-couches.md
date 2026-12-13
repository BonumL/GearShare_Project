# Revue de la verticale reservations

| Point de contrôle | OK / KO | Ce que j'ai corrigé |
|---|---|---|
| Aucun SQL ni requête SQLAlchemy dans le router | OK | Le router ne fait aucune opération ou requête.  |
| Aucune `HTTPException` dans le service (uniquement les exceptions métier) | OK | La traduction HTTP est centralisée dans le gestionnaire global. |
| Aucun `commit()` dans le repository | OK | Le repository fait des `flush()` pour envoyer les écritures, il n'utilise aucun `commit()`. |
| `response_model` sur les 4 routes | OK | Les quatre routes du contrat (`POST`, `GET` liste, `GET` détail, `PATCH`) ont un `response_model`. |
| Schéma de lecture construit depuis l'objet SQLAlchemy, sans champ interne | OK | `ReservationRead` active `from_attributes=True` et n'expose que les champs publics de la réservation. |
| La requête de chevauchement couvre les cinq cas, y compris l'englobant | OK | Les deux conditions `date_debut < fin` et `date_fin > debut` détectent les chevauchements, y compris l'englobement. Les créneaux qui se suivent sont aussi acceptés. |
| Pas de f-string dans une requête SQL | OK | Les filtres sont construits avec les expressions SQLAlchemy, sans SQL interpolé. |
| Pas de N+1 sur `GET /reservations` (si la relation `item` est chargée) | OK  | Les requêtes sur `GET /reservations` ne génère pas de N+1. Les données sont chargées efficacement. |
| Migration relue, `downgrade()` testé | OK | La migration initiale a été relue. Le cycle a été exécuté avec succès. |
| Aucune dépendance ajoutée sans justification | OK | SQLAlchemy fournit l'ORM, psycopg le pilote PostgreSQL, Alembic les migrations et pydantic-settings la configuration par environnement. `pytest` et `httpx` servent aux tests déjà prévus. Toutes les dépendances ont donc une justification pour leur existance |