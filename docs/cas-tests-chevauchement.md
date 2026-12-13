# Tests des chevauchements de réservations

## Convention retenue

Les intervalles sont traités comme des périodes semi-ouvertes : la date de début est incluse et la date de fin est exclue. Chaque cas a été exécuté séparément afin que les réservations acceptées par un scénario ne puissent pas influencer les autres.

| Cas | Créneau existant | Créneau demandé | Code attendu | Résultat obtenu |
|---|---|---|---:|---:|
| Avant | 2027-09-10 → 2027-09-12 | 2027-09-07 → 2027-09-10 | 201 | 201 |
| Après | 2027-09-10 → 2027-09-12 | 2027-09-13 → 2027-09-15 | 201 | 201 |
| Chevauchement partiel au début | 2027-09-10 → 2027-09-12 | 2027-09-09 → 2027-09-11 | 409 | 409 |
| Chevauchement partiel à la fin | 2027-09-10 → 2027-09-12 | 2027-09-11 → 2027-09-13 | 409 | 409 |
| Englobant | 2027-09-10 → 2027-09-12 | 2027-09-09 → 2027-09-13 | 409 | 409 |
| Jointif | 2027-09-10 → 2027-09-12 | 2027-09-12 → 2027-09-14 | 201 | 201 |
