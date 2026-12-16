## Questions

1. Lors du deuxième docker compose up, si la migration à déjà été réalisé, alembic se ratache à cette migration et n'en refait pas. 
2. Avec l’option 1, l’échec apparaît dans les logs du backend et le conteneur backend termine en erreur, à condition que l’entrypoint arrête bien le script en cas d’échec.
Avec l’option 2, le conteneur migrate termine avec un code non nul, sans redémarrage automatique. Le détail se trouve dans docker compose logs migrate. La dépendance service_completed_successfully empêche le backend de démarrer. Dans les deux cas, l’API ne doit pas servir de requêtes sur un schéma qui n’a pas été migré.
3. Avec l’option 1, chacune tente la migration : elles peuvent se gêner ou entrer en concurrence sur le schéma et l’historique Alembic.
Avec l’option 2, il faut qu’un seul job de migration s’exécute avant les instances. Le service Compose dédié clarifie cette responsabilité, mais un déploiement distribué doit tout de même garantir qu’il n’y ait qu’un seul job de migration actif.
4. Le rechargement du code redémarre le processus Uvicorn, pas le conteneur. L’entrypoint n’est donc pas rejoué à chaque reload ; il s’exécute au démarrage du conteneur. Avec le service dédié, Alembic reste distinct du cycle de reload. Les deux options sont compatibles, mais le service migrate rend cette séparation plus explicite.

## Choix final

**Option 2 : service migrate**

Elle sépare clairement la migration de l'API, garantit que l'API ne démarre qu'après succès, évite les migrations dans le startup() FastAPI et permet d'inspecter les migrations indépendamment des logs du backend.
