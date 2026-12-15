# Estat del projecte (15/12/2026)

Base: plataforma de l'Unai (`backend/`, `web/`, gRPC, auth, tests). S'hi ha portat
del codi d'en Otto: saturació amb el percentil 90 i l'escenari de fallada de fonts.

## Verificat
- 38 tests passen (`cd backend && pytest`; abans `PYTHON=python scripts/gen_proto.sh`).
- `docker compose up --build` aixeca db, ingestion, api i web; les dues ETL acaben
  `succeeded` amb dades reals (ICAEN ~7 s, Open-Meteo ~1-4 min la primera vegada).
- Login/registre, 401 sense token, rànquing, pipeline, resum, perfil de comarca, `/health`.
- Mapa amb les 43 comarques a la web, amb dades reals.
- Fallada de fonts externes: l'ETL acaba `failed`, el circuit s'obre, l'historial ho
  conserva, l'API segueix responent (`docs/failure-demo.md`).

## No verificat
- `docker compose stop ingestion` (escenari A) no s'ha pogut provar en aquesta màquina.
- El test de càrrega no s'ha tornat a executar; són les xifres de l'Unai (`loadtest/results`).
- Panell d'admin i alertes de favorits no s'han provat a mà.

## Per decidir / pendent
- Hidro: el potencial és el cabal absolut del riu principal; comarques de l'Ebre (Montsià,
  Terra Alta) surten primeres encara que el cabal gran no és mini-hidràulica. Cal dir-ho a l'informe.
- Vent: usa vent a 10 m (subestima el d'alçada de rotor); només serveix per comparar comarques.
- Informe i diapositives: 43 comarques (no 42), parell d'APIs Open-Meteo + ICAEN, declarar
  l'ús d'IA (`docs/ai-usage.md`), resultats del test de càrrega.
- Fase B: pulir la web amb estil isomètric del logo (ara és un mapa Leaflet funcional).

## Nota Docker (snap + AppArmor)
Si `docker stop/kill/compose up` d'un contenidor existent diu `permission denied`, és
AppArmor de Docker snap, no el projecte. Arreglar-ho a la màquina afectada:
`sudo aa-remove-unknown` o reiniciar Docker (arreglament habitual, no provat aquí). Mentrestant, per provar la demo en una
màquina amb aquest problema, fer servir un `-p` diferent i altres ports.
