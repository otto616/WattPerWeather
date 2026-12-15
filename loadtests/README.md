# Prova de càrrega

Eina: **Locust**. Només es prova la **nostra API**, mai les APIs públiques.

## Com repetir-la

```bash
.venv/bin/pip install -r loadtests/requirements.txt
loadtests/run.sh <etiqueta> http://localhost:8000     # 10 i 50 usuaris, 60 s cadascun
```

Els resultats surten a `loadtests/results/<etiqueta>-<usuaris>users_stats.csv`.

## Què es prova

Tres endpoints analítics (tots llegeixen la base de dades, mai les fonts externes), amb pes 5, 2 i 2:
`GET /analytics/opportunity-ranking` (creua Open-Meteo i Generalitat), `GET /analytics/summary` (el més pesat: creua les dues fonts per a les tres tecnologies) i `GET /analytics/ranking`. Cada usuari espera entre 50 i 200 ms entre peticions.

## Condicions

- API en local (`uvicorn`, **un sol procés**), base de dades **SQLite** amb dades reals carregades pels dos ETL (43 comarques), Locust a la mateixa màquina.
- Les xifres serveixen per comparar *abans* i *després* en les mateixes condicions, no com a rendiment de producció (a Docker amb PostgreSQL seran diferents).

## Resultats

| Moment | Usuaris | Peticions | Errors | Peticions/s | Mediana | p95 |
|---|---|---|---|---|---|---|
| Abans | 10 | 1.818 | 0 | 30,4 | 98 ms | 810 ms |
| Abans | 50 | 1.500 | 0 | 25,1 | 1.700 ms | 3.400 ms |
| **Després** | 10 | 4.467 | 0 | 74,8 | 6 ms | 10 ms |
| **Després** | 50 | 21.201 | 0 | 354,6 | 11 ms | 42 ms |

Per endpoint, abans, a 10 usuaris: `opportunity-ranking` 96 ms de mediana, `ranking` 46 ms i `summary` **650 ms**.

## Coll d'ampolla

Amb 50 usuaris el rendiment *baixava* (25 peticions/s) i el p95 passava de 3 s: les peticions feien cua. El perfil d'una sola crida a `summary` va mostrar:

- **23 consultes SQL** i uns 38 ms de CPU de Python/ORM per crida;
- `installed_kw` es calculava 9 cops i `saturation_map` 6 cops dins d'una mateixa resposta;
- tot es recalculava a cada petició, tot i que **les dades només canvien quan s'executa un ETL**.

Amb un sol procés, 50 usuaris recalculant el mateix resultat se saturen la CPU.

## Millora aplicada

Una **memòria cau de resultats** (`api/app/analytics/cache.py`): cada resposta analítica es guarda en memòria per paràmetres i **s'esborra quan un ETL acaba bé** (`etl/runner.py`). Un TTL de 10 minuts i un límit de 2.000 entrades fan de xarxa de seguretat. Les respostes amb error (404, 422) no es guarden.

## Limitacions, dites obertament

- **El "després" mesura sobretot encerts de la memòria cau**, perquè la prova només fa unes poques peticions diferents. El primer cop que algú demana una combinació nova (data, tecnologia) triga igual que abans: unes desenes de ms, i `summary` uns 100 ms en fred.
- La memòria cau és **per procés**: amb diversos processos cadascun tindria la seva. Per a un sol contenidor com el nostre és suficient.
- Millores pendents que no hem fet: calcular menys vegades `installed_kw` dins `summary` i uns índexs a la base de dades.
