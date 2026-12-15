# Escenari de fallada per a la demo

L'enunciat demana **un escenari de fallada** a la demo. Aquest: *una font externa deixa de respondre*.
La plataforma ha de mostrar que **l'ETL falla, queda registrat, i l'API continua servint dades guardades** dient quina edat tenen.

## Provocar-la

Amb les dades ja carregades (si no, primer `POST /etl/openmeteo/run` i `POST /etl/generalitat/run`):

```bash
docker compose -f docker-compose.yml -f docker-compose.fail.yml up -d api
```

Això arrenca l'API sense accés a les fonts externes (un servidor intermediari que no respon). La base de dades continua accessible.

## Què ensenyar (en ordre)

1. **Llançar un ETL** des del panell d'admin, o `curl -X POST localhost:8000/etl/openmeteo/run`.
2. **Mirar el resultat:** `GET /etl/openmeteo/results` → `status: "failed"` i l'`error` amb el motiu (`ConnectError ... after 3 attempts`). Tarda ~2 s: 3 intents amb espera creixent (0,5 s i 1 s).
3. **L'historial ho conserva:** `GET /etl/openmeteo/history`.
4. **L'API segueix funcionant:** `GET /analytics/opportunity-ranking?date=<avui>&tech=solar` torna les 43 comarques. El bloc `data_quality.sources` diu fins quan arriben les dades (`latest_day`).
5. **`/health`** (l'Unai, U3) ha de mostrar la font com a caiguda amb l'últim error.

## Tornar a la normalitat

```bash
docker compose up -d api
```

## Assajat

Assajat el 15 de desembre en un contenidor d'un sol ús, amb la imatge final i PostgreSQL: els dos ETL acaben `failed` en 7,7 s, l'API respon 200 amb 43 comarques i l'historial conserva els fallits.

## Notes

- Els reintents només es fan per errors transitoris (timeouts, 5xx, 429); els 4xx no es reintenten.
- La traça dels reintents surt als logs de l'API (`docker compose logs api`). Encara no són JSON: això és la tasca U3 de l'Unai.
