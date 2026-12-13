# Revue migrations, contrats et performances

## Renommage de colonne

Durant la migration, la colonne de tarif se transforme, passant de `tarif_jour` à `prix_jour`. Cette transformation causait une perte des données présentes dans la colonne.
`op.alter_column("items", "tarif_jour", new_column_name="prix_jour")` et l'inverse dans le downgrade a permis de corriger le problème, passant de la création d'une nouvelle colonne à un simple renommage. 

## Traduction des exceptions

Pour éviter de répéter des try/except dans tout le code, le choix s'est porté sur un gestionnaire global. Cela permettait de travailler plus efficacement avec les différents types d'erreurs et d'alléger le code des routers.

## N+1

Avant `selectinload`, 22 requêtes SQL pour une page de 21 items (une requête pour les items + une par propriétaire).
Après `selectinload`, 2 requêtes SQL pour les mêmes 21 items (items puis propriétaires).

## Modifications du frontend imposées par les contrats

- Ajout de `owner_id: 1` dans la création d'item côté API client, en ajoutant un commantaire `# TODO séance 5`.
- Gestion des erreurs 409 et 404 sur le formulaire de réservation en plus du 422.
