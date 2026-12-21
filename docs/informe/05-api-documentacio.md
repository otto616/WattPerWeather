# 5 Documentació de l'API

La referència completa és el document OpenAPI que genera la mateixa API, amb una pàgina Swagger a `/docs`. Hi ha
cada endpoint, els paràmetres, exemples de resposta (capturats d'una execució real) i com s'interpreta cada mètrica.
**Swagger va dins l'API**: no carrega res d'internet, així que es pot fer servir a l'aula sense xarxa.

## 5.1 Endpoints

La taula 5 agrupa els 30 endpoints. Des del navegador, tots van precedits de `/api`.

**Taula 5.** Endpoints de l'API.

| Grup | Endpoint | Què fa | Qui |
|---|---|---|---|
| Autenticació | `POST /auth/register` | Crea un compte (201; 409 si el correu ja existeix). El rol és `user`; només un admin pot crear un admin | Tothom |
| | `POST /auth/login` | Retorna el token d'accés, el de refresc, la caducitat i el rol (401 si falla) | Tothom |
| | `POST /auth/refresh` | Canvia un token de refresc per tokens nous; el vell deixa de valer | Tothom |
| | `POST /auth/logout` | Invalida el token de refresc (204) | Tothom |
| Usuaris | `GET /users?page=&limit=&role=` | Llista paginada amb filtre per rol | Admin |
| | `GET`, `PUT`, `DELETE /users/{id}` | Perfil, canvi parcial i esborrat lògic | El mateix usuari o un admin |
| | `PUT /users/{id}/role` | Canvia el rol | Admin |
| Comarques i preferides | `GET /counties` | Les 43 comarques | Usuari |
| | `GET`, `PUT`, `DELETE /me/favorites/{codi}` | Comarques que segueixo, amb nota i alerta | Usuari (només les seves) |
| Anàlisi | `GET /analytics/weather/ranking` | Rànquing de comarques per recurs natural (Open-Meteo) | Usuari |
| | `GET /analytics/counties/{codi}/weather` | Sèrie diària del temps i del cabal d'una comarca, amb previsió opcional (Open-Meteo) | Usuari |
| | `GET /analytics/potential-vs-installed` | Potencial natural contra potència instal·lada i la seva correlació (**les dues fonts**) | Usuari |
| | `GET /analytics/opportunity-ranking` | Rànquing per oportunitat = potencial × (1 − saturació) (**les dues fonts**) | Usuari |
| | `GET /analytics/pipeline` | Projectes en tràmit contra el potencial (**les dues fonts**) | Usuari |
| | `GET /analytics/summary` | Resum de Catalunya per tecnologia (**les dues fonts**) | Usuari |
| | `GET /analytics/counties/{codi}/profile` | Fitxa completa d'una comarca (**les dues fonts**) | Usuari |
| Càrregues | `POST /etl/{font}/run` | Llança una càrrega; 202 amb l'identificador i `Location` | Admin |
| | `GET /etl/{font}/results` | Resultat de l'última càrrega (per gRPC, o de la base de dades si la ingestió no respon) | Admin |
| | `GET /etl/{font}/history` | Historial paginat de càrregues | Admin |
| | `GET /etl/runs/{id}` i `/events` | Estat d'una càrrega i el seu progrés en directe (SSE) | Admin |
| Administració | `GET /admin/raw/{conjunt}` | Dades desades en brut, paginades | Admin |
| | `GET /admin/usage` | Peticions per endpoint i per usuari, errors i latències | Admin |
| Salut | `GET /health` | Estat de la base de dades, de la ingestió i de cada font | Tothom |

Hi ha **set endpoints d'anàlisi** (l'enunciat en demana cinc) i **cinc creuen les dues fonts** (en demana tres).

## 5.2 Flux d'autenticació

La figura 4 mostra el flux.

**Figura 4.** Flux d'autenticació amb token d'accés i token de refresc amb rotació. *(`img/fig-04-autenticacio.png`)*

![Figura 4](img/fig-04-autenticacio.png)

1. **Registre** (`POST /auth/register`): la contrasenya es desa només com a **hash bcrypt amb sal**.
2. **Entrada** (`POST /auth/login`): retorna un **token d'accés de 15 minuts** i un **token de refresc de 7 dies**.
   El token d'accés va a cada petició a la capçalera `Authorization: Bearer …`.
3. **Refresc** (`POST /auth/refresh`): quan el d'accés caduca, el client demana tokens nous. **El refresc vell deixa
   de valer (rotació).** Si algú torna a fer servir un refresc ja gastat (potser robat), s'anul·la tota la família de
   tokens i cal tornar a entrar. Els refrescs caducats s'esborren sols de la base de dades.
4. **Sortida** (`POST /auth/logout`): invalida el token de refresc.

Un correu inexistent i una contrasenya errònia donen **la mateixa resposta 401** i triguen el mateix: quan el
correu no existeix també comprovem la contrasenya contra un hash fals. Així el login no serveix per descobrir quins
comptes existeixen. A més, el login i el registre tenen un límit de 10 peticions per minut per IP, i cada usuari té
un límit de 300 peticions per minut.

## 5.3 Convencions

- **Un sol format d'error** a tota l'API: `{"error": {"code", "message", "details", "request_id"}}`. Ho comprova un
  test amb 23 peticions estranyes: comarca inexistent, dates invertides, pàgina 0, tecnologia desconeguda, JSON mal
  format, etc. Totes reben un 4xx clar en aquest format.
- **Paginació**: `?page=1&limit=20`, amb un màxim de 100 per pàgina; la resposta porta `pagination` amb el total.
- **`X-Request-ID`**: cada resposta el retorna; si el client n'envia un, es fa servir el seu (secció 8.1).
- **`Idempotency-Key`** a `POST /etl/{font}/run`: repetir la mateixa clau retorna la mateixa càrrega.
- **Dades absents**: cada resposta d'anàlisi porta `data_quality`, que diu quina font o quin període és incomplet i
  quina antiguitat tenen les dades.

## 5.4 Exemples reals

**Quadre de codi 1.** Rànquing d'oportunitat solar (resposta real del 20/12/2026, retallada).

```http
GET /api/analytics/opportunity-ranking?technology=solar&limit=2
Authorization: Bearer <token d'accés>
```

```json
{
  "items": [{"rank": 1, "code": "18", "name": "Garrigues", "score": 0.9441,
             "potential":  {"solar": 1.0,    "wind": 0.4503, "hydro": 0.0},
             "saturation": {"solar": 0.0559, "wind": 0.9756, "hydro": 0.0032},
             "opportunity": {"solar": 0.9441, "wind": 0.011, "hydro": 0.0, "all": 0.3184},
             "installed_mw": {"solar": 17.381, "wind": 182.3, "hydro": 0.987}}],
  "pagination": {"page": 1, "limit": 2, "total": 43, "pages": 22},
  "meta": {"period": {"date_from": "2025-12-20", "date_to": "2026-12-19", "days": 365}},
  "data_quality": {"complete": true, "warnings": [],
                   "sources": {"openmeteo": {"age_hours": 0.2, "stale": false},
                               "icaen": {"age_hours": 0.0, "stale": false}}}
}
```

**Quadre de codi 2.** Càrrega manual i el seu progrés en directe.

```http
POST /api/etl/icaen/run
Authorization: Bearer <token d'admin>
Idempotency-Key: 6c1e1c8e-0e49-4f7a-9a4e-4c8b1f2e0d11

HTTP/1.1 202 Accepted
Location: /etl/runs/8a6a7763-…
{"run_id": "8a6a7763-…", "source": "icaen", "status": "queued", "fetched": 0, "stored": 0, "reused": false}
```

Després, `GET /api/etl/runs/8a6a7763-…/events` envia línies `text/event-stream` com
`data: {"fetched": 552, "stored": 546, "message": "step solar_plants finished", "finished": false}` fins a la que porta
`"finished": true`.

## 5.5 Com s'interpreten les mètriques

L'enunciat demana explicar cada mètrica. La fórmula completa és a la secció 4; aquí, com es llegeix:

- **Potencial (0–1)**: qualitat del recurs natural comparada amb la resta de comarques. 1 vol dir la millor de Catalunya
  en aquella tecnologia; no és un valor absolut.
- **Saturació (0–1)**: megawatts instal·lats per km², comparats amb el percentil 90 de les comarques que ja tenen
  potència. 1 vol dir que és de les més plenes.
- **Oportunitat (0–1)**: potencial × (1 − saturació). Alta vol dir **bon recurs i encara poc construït**. A l'exemple,
  les Garrigues tenen el millor sol (1,0) i gairebé res instal·lat (0,06), i surten primeres en solar (0,94).
  En eòlica, en canvi, ja són de les més plenes (0,98) i l'oportunitat és gairebé zero.
- **Correlació (−1 a 1)**, a `potential-vs-installed`: si és positiva, s'ha construït més on hi ha més recurs.
- **Veredictes del *pipeline***: si els projectes en tràmit van a comarques amb bon potencial o no.
