# 7 Test de càrrega

## 7.1 Mètode

- **Eina**: Locust 2.32, en un contenidor de la mateixa xarxa de Docker. Només contra la nostra plataforma, **mai
  contra les APIs públiques** (durant la prova no s'executa cap càrrega de dades).
- **Endpoints**: dos d'anàlisi que creuen les dues fonts (`/analytics/opportunity-ranking` i
  `/analytics/potential-vs-installed`) i una lectura simple (`/counties`), en proporció 3 : 2 : 2.
- **Nivells**: **10 i 50 usuaris** simultanis, **60 s** cada nivell. Cada usuari espera entre 0,1 i 0,5 s entre
  peticions.
- **Mesures**: peticions per segon, mediana, **percentil 95** (el temps que no supera el 95 % de les peticions) i
  taxa d'errors.
- **Entorn**: un portàtil (Apple Silicon, Docker Desktop), tota la plataforma en Docker Compose, 2 processos d'API i
  dades reals (31.734 dies de temps i 31.777 de cabal per a 43 comarques). El límit de peticions per usuari es va
  apujar durant la prova; si no, hauríem mesurat el limitador i no la plataforma.

Les xifres finals són del 20/12/2026, amb el codi que s'entrega. Els fitxers CSV de Locust són a `loadtest/results/`.

## 7.2 Resultats

**Taula 7.** Resultats sense i amb memòria cau (totes les peticions juntes; el detall per endpoint és a
`docs/loadtest.md`).

| Usuaris | Versió | Peticions | Peticions/s | Mediana | p95 | Errors |
|---:|---|---:|---:|---:|---:|---:|
| 10 | sense cau | 1.882 | 31,8 | 15 ms | 26 ms | 0 % |
| 10 | amb cau | 1.924 | 32,5 | 8 ms | 15 ms | 0 % |
| 50 | sense cau | 9.365 | 158,5 | 14 ms | 31 ms | 0 % |
| 50 | amb cau | 9.767 | 165,3 | **3 ms** | **8 ms** | 0 % |

Amb 50 usuaris, els dos endpoints d'anàlisi passen d'un p95 de 34–35 ms a 7–8 ms. **Cap petició va fallar en cap
prova.** Les peticions per segon gairebé no canvien perquè cada usuari espera entre petició i petició, de manera
que el que importa és la latència.

**Figura 7.** Latència p95 amb 10 i 50 usuaris, sense i amb memòria cau. *(`img/fig-07-p95.png`)*

![Figura 7](img/fig-07-p95.png)

## 7.3 Coll d'ampolla i millora

**Coll d'ampolla.** Sense cau, cada petició d'anàlisi ho recalcula tot: quatre consultes d'agregació sobre unes
31.000 files de temps i 31.000 de cabal, més la potència instal·lada i la qualitat de les dades, i després les
puntuacions en Python. Vam mirar amb `EXPLAIN ANALYZE` si la base de dades era el problema, i no: la consulta més
lenta triga 4,4 ms. Tampoc ajudaria un índex, perquè la consulta llegeix la meitat de la taula. El cost és repetir tot
aquest treball a cada petició.

**Millora: memòria cau versionada** (`wpw/api/services/cache.py`). Les respostes d'anàlisi només canvien quan acaba
una càrrega. Per això les guardem en memòria per paràmetres, amb una clau que inclou l'hora de l'última càrrega
acabada: quan n'acaba una de nova, totes les entrades queden velles soles. També caduquen als 5 minuts.

**Resultat (50 usuaris):** mediana de 14 a 3 ms i p95 de 31 a 8 ms (unes 4 vegades menys).

## 7.4 Honestedat sobre les xifres

- El 15/12 vam fer una primera prova amb el mateix mètode. La versió amb cau va donar el mateix (p95 de 8 ms), però
  la versió **sense** cau donava un p95 de **140 ms** amb 50 usuaris, i ara en dona 31–35 (dues proves). No en vam
  poder aïllar una sola causa. Entre les dues dates el portàtil estava menys carregat i va canviar el càlcul de la
  saturació (percentil 90 en lloc del màxim, 16/12). Presentem les xifres finals i deixem les del 15/12 a
  `docs/loadtest.md`. La conclusió és la mateixa: el coll d'ampolla és recalcular, i amb la cau el p95 ja no creix
  amb els usuaris.
- Tot s'ha mesurat **en local i en un sol ordinador**: l'eina de prova i la plataforma competeixen pel mateix
  processador.
- La cau és **en memòria i per procés**: cada procés de l'API té la seva, i després de cada càrrega cadascun ha de
  tornar a calcular una vegada. Amb més màquines, el pas següent seria una cau compartida (Redis) o vistes
  materialitzades.

El cost del salt gRPC, que també vam mesurar amb Locust, és a la secció 10.
