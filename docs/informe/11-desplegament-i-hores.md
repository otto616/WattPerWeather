# 11 · Guia de desplegament i hores

**Propietari:** Unai (guia) i cadascú (les seves hores). **Extensió:** 1 pàgina.

## 11.1 Guia de desplegament (Unai)

1. **Requisits**: Docker amb Compose v2.
2. **Una ordre**: `./start.sh` (crea el `.env` amb secrets aleatoris i arrenca) o `cp .env.example .env` i
   `docker compose up --build -d`.
3. **On és cada cosa**: web `:8080`, API i Swagger `:8000/docs`, `/health`.
4. **La primera càrrega** triga 1–3 minuts; passa sola en arrencar.
5. **Aturar** (`docker compose stop`) i **esborrar** (`down -v`).
6. **Producció**: variables d'entorn obligatòries i que en producció es refusen els secrets per defecte.
7. **Executar els tests** i **la prova de càrrega**.

## 11.2 Hores per persona i mòdul (cadascú omple les seves)

> L'enunciat demana "time spent by each member on each module". Apuntar-ho amb honestedat (taula 10).

| Mòdul | Otto (h) | Unai (h) |
|---|---|---|
| A · Integració de dades i ETL | | |
| B · API REST, auth i analítics | | |
| C · Interfície d'usuari i d'admin | | |
| D · Desplegament | | |
| N1 · Resiliència | | |
| N2 · Prova de càrrega | | |
| N3 · Seguretat, logs i tests | | |
| E · gRPC | | |
| Informe i presentació | | |
| **Total** | | |
