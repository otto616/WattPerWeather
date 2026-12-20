# Pla de treball final: de l'20 al 23 de desembre

Aquest document és per a l'Otto i l'Unai. Diu **què queda per fer, qui ho fa, en quin ordre i
com ens repartim els fitxers perquè no ens trepitgem**. Llegiu-lo sencer abans de tocar res
(són 10 minuts) i després aneu directes a la vostra part (secció 3).

## 0. En 10 línies

- **Avui diumenge 20/12** és el dia de feina. **Demà dilluns 21/12 a les 23:59** s'entrega tot:
  informe en PDF, enllaç al repo i diapositives. **Dimarts 22 o dimecres 23** és la presentació.
- El sistema ja compleix tot el que demana l'enunciat (mòduls A, B, C, D, N1, N2, N3 i el
  mòdul E de gRPC). El que queda és **polir, demostrar-ho i explicar-ho**.
- Falten sobretot dues coses grosses: **l'informe (10 punts)** i **les diapositives amb la
  demo (12 punts)**. Són 22 dels 30 punts: no els deixem per al final.
- L'Otto porta **web, realisme del mapa i la part de dades/anàlisi** de l'informe.
  L'Unai porta **backend, qualitat, resiliència, test de càrrega i la part d'arquitectura**.
- Treballem en **branques separades** i cadascú toca **només els seus fitxers** (taula de la secció 2).
- **Tallem el codi dilluns a les 14:00.** Després d'aquesta hora només s'arreglen errors.
- La presentació **dura 10 minuts en total** segons l'enunciat (no 6–7 cadascú): al guió
  hi ha 5 minuts per cap i, entre claudàtors, el que podem afegir si ens deixen més temps.
- Cap de les dues coses òptimes (explorar una API nova) pot posar en risc l'entrega:
  té **límit de temps i una porta de sortida** (secció 4).
- Tot el que es faci amb IA s'ha de **declarar** (eina i prompts). Ho deixem a `docs/ai-usage.md`.
- Dubte? Escriviu-vos abans de tocar un fitxer que no és vostre.

## 1. On som

**Fet i verificat** (detall a [ESTAT.md](ESTAT.md)): dues APIs integrades (Open-Meteo i ICAEN),
ETL idempotents i planificades, auth amb JWT i rols, 7 endpoints analítics, webs d'usuari i
d'admin, `/health`, reintents amb backoff i circuit breaker, escenari de fallada, test de
càrrega amb millora, gRPC entre l'API i la ingestió, 45 tests, CI, Docker Compose.
Web en català amb l'atles isomètric, i Swagger que funciona sense internet.

**Per fer** (en ordre de punts):

1. Informe PDF (10 punts).
2. Diapositives i demo (12 punts).
3. Repo net (8 punts): README, plantilla d'entorn, tests i historial amb feina dels dos.
4. Millores de web i de backend (suposen nota perquè la defensa i el repo en surten guanyant).
5. Explorar una font nova per fer el mapa més realista (opcional).

**Calendari**

| Quan | Què |
|---|---|
| Dg 20/12 | Feina de codi i primers esborranys de l'informe |
| Dl 21/12 14:00 | **Tall de codi** |
| Dl 21/12 19:00 | Informe i diapositives acabats per revisar |
| Dl 21/12 21:30 | Tot pujat i comprovat des d'un clon net |
| Dl 21/12 23:59 | **Entrega** (apuntem per tenir marge: enviar abans de les 23:00) |
| Dt 22 / Dc 23 | Presentació i demo en directe (assaig el dia abans) |

## 2. Com treballem sense xafar-nos

### 2.1 Branques

- `main` és el que s'entrega. **Ningú hi fa commits directes** (excepte aquest pla).
- Cadascú treballa en una branca seva, creada des de `main`: `otto/<tema>` i `unai/<tema>`.
  Exemples: `otto/relleu`, `otto/web-pulit`, `unai/backend-qa`, `unai/prova-carrega`.
- Una branca = un tema petit. Millor 4 branques d'1–2 hores que una de 8.
- **Mai** fem `push --force` ni reescrivim història a `main`. Només en una branca vostra i abans
  que algú altre la faci servir.

### 2.2 El cicle de cada bloc de feina

```bash
git fetch origin
git switch main && git pull                  # estàs al dia
git switch -c otto/relleu                    # (o unai/backend-qa)
# ... feina i commits petits ...
git fetch origin && git rebase origin/main   # abans de pujar, posa't al dia amb main
git push -u origin otto/relleu
# a GitHub: Pull request cap a main, i avisa a l'altre pel xat
```

1. Obre una **pull request** (PR). La CI (tests) ha d'estar en verd.
2. L'altra persona la mira **5–10 minuts** (que no trenqui res i que s'entengui) i la fusiona amb
   **"Create a merge commit"**. No "squash": volem que l'historial mostri els commits dels dos.
3. Cadascú, abans de començar el següent bloc, torna a fer `git pull` a `main`.

Si hi ha un conflicte, el resol qui fusiona **segon**: mireu què canvia cada costat, deixeu el
que té sentit i executeu els tests abans de fer commit.

### 2.3 Qui és propietari de cada fitxer

Només el propietari edita el fitxer. Si necessiteu un canvi en un fitxer de l'altre, **ho demaneu
pel xat** (o ho feu a la seva branca amb el seu OK).

| Zona | Propietari |
|---|---|
| `web/**` (JS, CSS, HTML, geojson, fonts, relleu) | **Otto** |
| `scripts/build_relief.py` i dades de relleu (nou) | **Otto** |
| `backend/wpw/api/services/analytics.py` i `routers/analytics.py` | **Otto** |
| `docs/analytics.md`, `docs/design-system.md` | **Otto** |
| `docs/informe/01`, `03`, `04`, `08`, `09` (seccions de l'Otto) | **Otto** |
| `backend/**` (la resta: auth, ETL, gRPC, errors, config, tests) | **Unai** |
| `docker-compose*.yml`, `.env.example`, `start.sh`, `.github/**`, `loadtest/**` | **Unai** |
| `README.md`, `docs/architecture.md`, `docs/api.md`, `docs/loadtest.md`, `docs/failure-demo.md` | **Unai** |
| `docs/informe/02`, `05`, `06`, `07`, `10`, `11` (seccions de l'Unai) | **Unai** |
| `docs/ai-usage.md`, `docs/ESTAT.md`, `docs/GUIO-PRESENTACIO.md` | **Tots dos**, cadascú **només el seu apartat** |

Fitxers "calents" on és fàcil trepitjar-se: `web/public/js/scene.js`, `web/public/css/app.css`,
`backend/wpw/api/main.py`, `docker-compose.yml`. Si algú ha de tocar-ne un que no és seu: missatge
abans, canvi petit i PR ràpida.

### 2.4 Normes curtes

- Missatges de commit en anglès i en present ("add relief shading"), com fins ara.
- Cada commit passa els tests (`cd backend && pytest`) i no trenca `docker compose config`.
- Mai es puja `.env`, claus, tokens ni contrasenyes. Mai `backend/wpw_proto/` (es genera).
- Un arreglament fet "a mà" dins d'un contenidor (`docker cp`) **no compta**: ha d'estar al repo.
- Abans de fer merge a `main`: avís pel xat. **Després de dilluns 14:00 no es fa cap merge sense avisar.**
- Opcional: afegir `.github/CODEOWNERS` amb la taula de dalt perquè GitHub demani revisió sol.

## 3. Repartiment de la feina

Estimació en hores de feina neta. "Fet quan" és el criteri per donar-ho per acabat.

### 3.1 Otto: web, realisme del mapa i part de dades

| ID | Tasca | Fitxers | Hores | Fet quan |
|---|---|---|---|---|
| O1 | **Realisme del mapa**: relleu real (secció 4) | `scripts/build_relief.py`, `web/public/data/`, `scene.js` | 3 | El relleu es veu sota el mapa, no baixa el rendiment i hi ha una captura per l'informe |
| O2 | **Web pulida**: pàgina de comarca amb capçalera visual, estats buits, d'error i de càrrega a totes les vistes | `web/public/js/views/*`, `css` | 3 | Cap pantalla es queda en blanc ni dóna error cru; revisades amb la skill `ui-ux-behaves` |
| O3 | **Mòbil i accessibilitat**: tauler en 375 px, tecles, contrast, foco, `prefers-reduced-motion` | `web/**` | 1,5 | Passa la llista de la secció 9 |
| O4 | **Rendiment del mapa** en un portàtil lent: menys camins animats quan hi ha molt zoom enrere, aturar l'animació si la pestanya no és visible | `scene.js` | 1 | 60 fps aproximats movent el mapa a 1440 px |
| O5 | **Hidro més creïble** (opcional, si O1 funciona): fer servir el desnivell de la comarca per corregir el cas de l'Ebre | `services/analytics.py`, tests | 1,5 | Test nou en verd i Montsià ja no surt primera només pel pas de l'Ebre |
| O6 | **Captures finals** de la web (usuari i admin) per a l'informe i les diapositives | `docs/informe/img/` | 0,5 | 8–10 captures netes, sense dades de proves rares |
| O7 | **Informe** seccions 1, 3, 4, 8 (webs) i 9 (veure secció 5 d'aquest pla) | `docs/informe/` | 4 | Esborrany revisat per l'Unai |
| O8 | **Diapositives** 2–5 i demo del web | Google Slides | 1,5 | Assajat amb cronòmetre |

Total aproximat de l'Otto: **16 hores**. Si falta temps, el que es talla primer és O5, després O4 i O3 es
queden en el mínim.

### 3.2 Unai: backend, qualitat, resiliència i lliurament

| ID | Tasca | Fitxers | Hores | Fet quan |
|---|---|---|---|---|
| U1 | **Clon net que arrenca**: clonar el repo en una carpeta nova, `./start.sh` o `docker compose up --build`, comprovar `/health`, login, una càrrega i l'atles | `README.md`, `start.sh` | 1 | Funciona des de zero amb només l'ordre del README |
| U2 | **Tests a més nivells** (el document de bones pràctiques els demana): un job de CI amb PostgreSQL real i 3–4 tests d'integració (idempotència de l'ETL, upsert, un login complet) i un script de prova de fum | `.github/workflows/ci.yml`, `backend/tests/`, `scripts/smoke.sh` | 3 | La CI corre els tests contra Postgres i el smoke passa |
| U3 | **Neteja de tokens de refresc**: la taula no té cap purga (ja hem fet la de `request_log`) | `backend/wpw/api/`, test | 1 | Test nou que esborra els caducats; no esborra els vigents |
| U4 | **Revisió de robustesa**: comprovar amb `EXPLAIN` les consultes de l'anàlisi, que els errors tinguin sempre el mateix format, límits de paginació i casos estranys (comarca inexistent, dates invertides) | `backend/**` | 2 | Cada cas té resposta 4xx clara i un test |
| U5 | **Escenari de fallada assajat**: A (`docker compose stop ingestion`) i B (font externa caiguda), amb captures de `/health`, banner de la web i registre | `docs/failure-demo.md` | 1 | Els dos funcionen i tenim captures per a l'informe |
| U6 | **Test de càrrega final**: tornar-lo a passar amb la versió final (10 i 50 usuaris, 60 s) i apuntar xifres | `loadtest/`, `docs/loadtest.md` | 1,5 | Taula nova abans/després amb p95 i errors |
| U7 | **Mostres de logs** JSON amb `request_id` (una petició seguida per tots els logs) i seguretat (cap secret al repo, CORS) | `docs/informe/10` | 1 | Fragment de log net per a l'informe |
| U8 | **Informe** seccions 2, 5, 6, 7, 10 i 11 | `docs/informe/` | 4,5 | Esborrany revisat per l'Otto |
| U9 | **Diapositives** 6–10 i demo de l'admin i de la fallada | Google Slides | 1,5 | Assajat amb cronòmetre |

Total aproximat de l'Unai: **16,5 hores**. Si falta temps: U4 es redueix a la llista que ja
tenim, i U3 es pot deixar com a "limitació coneguda" a l'informe.

### 3.3 Compartit (feu-ho junts o dividiu-ho)

| ID | Tasca | Qui | Quan |
|---|---|---|---|
| S1 | **Conclusions** de l'informe i de la presentació | Tots dos, 20 min | Dl 17:00 |
| S2 | **Declaració d'ús d'IA**: eines, prompts i què va funcionar i què no (el tenim a mig fer) | Cadascú el seu apartat de `docs/ai-usage.md` | Dg nit |
| S3 | **Taula d'hores per persona i mòdul** (l'enunciat ho demana) | Cadascú les seves | Dl matí |
| S4 | **Confirmar amb el professor** que el parell d'APIs és Open-Meteo + ICAEN (vam canviar de REData) | Otto escriu, Unai revisa | Dg |
| S5 | **Revisió creuada** de l'informe (cada un llegeix la part de l'altre i la pot explicar) | Tots dos | Dl 16:00–19:00 |
| S6 | **Assaig** de la presentació, dues vegades, amb cronòmetre | Tots dos | Dl nit i abans de la data |

> Si algú es queda sense feina, ajuda a l'altre amb el seu pendent més gros (normalment l'informe).
> Tots dos han de saber explicar **tot** el sistema: la revisió creuada no és un tràmit.

## 4. Realisme del mapa: què hem explorat i què recomanem

Volem que el mapa 3D sembli més real. Hem provat tres camins (resultats d'avui, 20/12):

| Opció | Resultat de la prova | Veredicte |
|---|---|---|
| **Open-Meteo Elevation** (alçada del terreny, model Copernicus de 90 m) | Ha respost en 0,9 s per a 3 punts (`HTTP 200`: Barcelona 29 m, un punt del Pirineu 1.178 m). És el mateix proveïdor que ja fem servir, sense registre ni clau | **Recomanada** |
| **OpenTopoData** (instància pública) | No ha respost en 25 segons (`HTTP 000`) | Només com a pla B, no podem dependre'n |
| **OpenTopography** | Demana compte i clau d'API (crear un compte ho hauria de fer una persona) | Descartada per temps |

De "flow maps" no tenim clar què heu pensat. Si és el **cabal dels rius**, ja el fem servir
(GloFAS dins d'Open-Meteo). Si és una xarxa de rius real per dibuixar-los més bé, caldria baixar un
fitxer geogràfic (vegeu la millora R2).

### Pla d'execució de O1 (tres hores com a màxim)

1. **Script `scripts/build_relief.py`** (45 min): demana l'alçada en una quadrícula (península
   cada 0,1° i Catalunya cada 0,02°, en lots de 100 punts) i desa un fitxer petit
   `web/public/data/relief.json`. **Es fa un sol cop, offline**: el sistema en marxa no depèn d'aquesta API.
2. **Dibuix** (1 h 30): a `scene.js` es pinta una ombra de relleu (llum des del nord-oest) sobre la terra
   que envolta Catalunya i, si va bé, una textura suau sobre les comarques.
3. **Decisió a les 18:30**: si no queda bé o frena el mapa, **es descarta** i no es toca res més.
   El codi va a una branca; no entra a `main` fins que estigui bé.

Perquè entri a l'informe: és una **tercera font usada només en construir el mapa** (Copernicus DEM
via Open-Meteo). Es pot explicar en una frase.

**Millores de realisme que necessiten permís o més temps** (no entren al pla base):

- **R2. Contorns reals d'Espanya, França i Portugal** (Natural Earth, uns 150 KB): ara són dibuixats a mà.
  És la millora de realisme amb més guany per menys feina. **Cal baixar un fitxer**: s'ha de dir abans.
- **R3. Rius reals dibuixats** amb una xarxa geogràfica (HydroRIVERS o similar): més feina i dades pesades.
- **R4. Estacions o ciutats reals** de la xarxa de la Generalitat: depèn de trobar un conjunt de dades net.

## 5. L'informe

L'enunciat demana aquestes parts (i la guia de l'assignatura, el format).

### 5.1 Estructura i qui l'escriu

| Núm. | Secció | Idea en una frase | Qui |
|---|---|---|---|
| 1 | Resum | Què fa la plataforma i què hem construït, en 10–12 línies | Otto |
| 2 | Arquitectura i decisions | Diagrama, per què cada peça i **quines alternatives vam descartar** | Unai |
| 3 | APIs públiques i pipeline | Les dues fonts, per què les vam triar, límits i condicions d'ús, i com carreguem les dades | Otto |
| 4 | Model de dades, agregació i fórmules | Taules, com es calcula recurs, saturació i oportunitat, amb un exemple numèric | Otto |
| 5 | Documentació de l'API | Llista d'endpoints, flux d'autenticació, exemples de petició i resposta | Unai |
| 6 | Resiliència | Reintents, circuit breaker, `/health` i el resultat de l'escenari de fallada | Unai |
| 7 | Test de càrrega | Mètode, resultats, coll d'ampolla i millora (cache), amb taula abans/després | Unai |
| 8 | Logs i interfícies | Estratègia de logs amb mostres + web d'usuari i d'admin amb captures | Unai (logs) i Otto (webs) |
| 9 | Ús de la IA a la interfície | Eines, models, prompts, exemples i avaluació (el que va i el que no) | Otto |
| 10 | Mòdul E (gRPC) | Què hi guanyem, què costa i la mesura del salt gRPC | Unai |
| 11 | Desplegament i hores | Com arrencar-ho i taula d'hores de cadascú per mòdul | Unai (guia) i cadascú (hores) |
| 12 | **Conclusions** | Què hem après, què milloraríem, aportació personal | Tots dos |

Cada secció viu en un fitxer propi `docs/informe/NN-nom.md` perquè no es barregin els canvis.
Al final, un de nosaltres ho passa a un sol document (Google Docs o LibreOffice) i el converteix a PDF.

### 5.2 Format que demana la guia de l'assignatura (`ReportingGuidelines.pdf`)

- **Portada**: títol de l'activitat, assignatura, curs, **nom i cognoms dels dos autors**.
- **Text justificat**, mida mínima 10 pt, capçalera i peu amb **número de pàgina i total de pàgines**.
- **Seccions i subseccions numerades**, i **índex, llista de figures i de taules fets amb l'eina del processador de text** (no a mà).
- **Figures i taules numerades i amb títol**, i **explicades al text** ("la figura 3 mostra…").
- **Referències bibliogràfiques** (APA o UNE-ISO 690) per a Open-Meteo, ICAEN, FastAPI, gRPC, Locust, etc.
- Captures **informatives** (no captures confuses). Diagrames clars.
- Una secció de **Conclusions**, crítica i sincera.
- Sense colors al text (colors sí als gràfics).

### 5.3 Perquè sembli fet per nosaltres

- **Frases curtes, en primera persona del plural**: "vam provar REData i vam veure que…".
- **Explica el perquè, no només el què**. Cada decisió: què vam triar, què vam descartar i per què.
- **Poca jerga**. La primera vegada que surti un terme (gRPC, idempotent, circuit breaker), una
  explicació d'una línia amb una comparació de la vida real.
- **Pocs adjectius, més xifres**: "el p95 baixa de 140 ms a 8 ms" diu més que "molt més ràpid".
- **Cap paràgraf que no puguem explicar de memòria.** Si no ho entenem bé, ho preguntem o ho tallem.
- **No amaguem els problemes**: expliquen millor la feina que un informe perfecte.

### 5.4 Problemes reals que podem explicar (material propi)

Aquests casos són nostres i demostren criteri (el document de bones pràctiques els valora):

1. **REData descartada** després de provar-la: només dona dades de Catalunya o d'Espanya, mai per comarca.
2. **42 o 43 comarques?** Un ETL va descobrir el Lluçanès (creat el 2023); el PDF de l'entrega anterior en deia 42.
3. **ICAEN**: els parcs eòlics en servei no tenen número d'expedient i es perdien; l'autoconsum barrejava W i kW
   (potències absurdes). Ho vam trobar mirant les dades reals.
4. **Hidro**: l'Ebre feia sortir Montsià i Terra Alta primeres; ho expliquem com a limitació.
5. **Saturació amb el màxim** feia semblar buides totes les comarques menys una; vam passar al percentil 90.
6. **Cache**: el coll d'ampolla era recalcular l'anàlisi a cada petició; amb cache l'**p95 baixa de 140 a 8 ms** amb 50 usuaris.
7. **Clon net**: una protecció de secrets feia caure la ingestió (no té secret JWT); ho vam trobar en arrencar
   un clon net i la vam fer per servei.
8. **Swagger en blanc**: les pàgines `/docs` carregaven fitxers d'un CDN; amb VPN o wifi lent no es veien.
   Ara van dins l'API.
9. **Taula d'ús sense límit** (`request_log` creixia sempre): ara s'esborra el que té més de 30 dies.

## 6. La presentació

- Temps real de l'enunciat: **10 minuts + 3 de preguntes**, parlen els dos. Al guió
  ([GUIO-PRESENTACIO.md](GUIO-PRESENTACIO.md)) ens toquen **5 minuts per cap**, i hi ha blocs marcats
  com **[si hi ha temps]** per arribar a 6–7 minuts cadascú si el professor ens en deixa més.
- Ha d'incloure: **demo en viu**, una **càrrega real** de dades, **informació segons l'usuari**,
  **l'escenari de fallada** i **WatchRun en directe** (la barra de progrés del mòdul E).
- Diapositives amb **poc text** (una idea per diapositiva), diagrames grans i captures bones.
- Guió amb notes del que diu cadascú, amb llenguatge normal d'estudiant, ja escrit com a base.
  **L'heu de passar a les vostres paraules**: llegiu-lo en veu alta i canvieu el que no sona natural.

## 7. Calendari hora per hora

### Diumenge 20/12

| Hora | Otto | Unai |
|---|---|---|
| 16:00 | Llegir el pla. Crear `otto/relleu` | Llegir el pla. Crear `unai/backend-qa` |
| 16:30–18:30 | **O1** (script i prova de relleu) | **U1** clon net; **U2** CI amb Postgres |
| 18:30 | **Decisió de relleu** (continuar o descartar) | Primera PR |
| 19:00–21:00 | **O2** pàgina de comarca i estats buits | **U3** purga de tokens; **U4** robustesa |
| 21:30–23:30 | **O7** esborrany de les seccions 1, 3, 4 | **U5** fallada assajada; **U8** esborrany 2, 5, 6 |
| 23:30 | PRs fusionades | PRs fusionades |

### Dilluns 21/12

| Hora | Otto | Unai |
|---|---|---|
| 09:00–11:30 | **O3**, **O4**; **O5** si va bé | **U6** test de càrrega final; **U7** logs |
| 11:30–13:30 | **O6** captures finals | **U8** seccions 7, 10, 11 |
| **14:00** | **Tall de codi** | **Tall de codi** |
| 14:00–16:00 | **O7** seccions 8, 9; **O8** diapositives 2–5 | **U9** diapositives 6–10 |
| 16:00–19:00 | **S5** revisió creuada, **S1** conclusions, assemblar l'informe | **S5**, S3 hores, referències |
| 19:00–21:00 | PDF final i comprovació del format | Diapositives completes i **clon net** una última vegada |
| 21:00–22:30 | Etiqueta `entrega-v1` al repo, pujar i enviar | Mirar que l'enllaç i els PDFs s'obren |
| **Abans de 23:00** | **Entregat** | **Entregat** |

### Dimarts 22 i dimecres 23

- Assaig 1 amb cronòmetre, mirant que cadascú fa els seus minuts.
- Assaig 2 amb la demo real i tot el que pot sortir malament (veure secció 8).
- Preparar el portàtil de la demo: pila arrencada abans, `/health` en verd, comptes provats, pestanyes obertes.

## 8. Riscos i com els evitem

| Risc | Què fem |
|---|---|
| A l'aula no hi ha internet o va lent | La web i l'API **no necessiten internet** (les dades són a la base de dades; Swagger va dins l'API; les fonts són al repo). Només la càrrega en viu en necessita: tenim captures i l'historial de càrregues com a pla B |
| Una càrrega falla en directe | Ensenyem la fallada com a part de la demo (ja és l'escenari B) |
| Docker dona `permission denied` en aturar contenidors | Provar-ho abans. Si passa, usar la màquina de l'altre o un nom de projecte nou (`COMPOSE_PROJECT_NAME`) |
| Dades buides a la web | Arrencar la pila amb **10 minuts** d'antelació; la primera càrrega triga 1–3 minuts |
| Quota d'Open-Meteo gastada per proves | No fer recàrregues completes innecessàries abans de la demo (el límit és diari) |
| Algú es posa malalt o no arriba | Cada part té un document amb el que ha de dir; l'altra persona se la pot saber |
| Es trenca `main` el dilluns tard | Tall a les 14:00 i **clon net** a les 21:00; si falla, es torna al darrer commit bo |
| No sabem respondre una pregunta | Respondre el que sabem i dir sincerament el que no: millor que inventar |

## 9. Llista d'entrega (marcar abans d'enviar)

**Informe PDF**
- [ ] Portada amb títol, assignatura, curs i els dos noms i cognoms
- [ ] Índex, llista de figures i llista de taules fets amb l'eina del processador
- [ ] Text justificat, 10 pt com a mínim, número de pàgina i total
- [ ] Seccions 1 a 12 completes, amb figures i taules numerades i citades al text
- [ ] Referències en APA o ISO 690
- [ ] Taula d'hores per persona i mòdul
- [ ] Declaració d'ús d'IA amb eina, models i prompts
- [ ] Diu **43 comarques** (no 42) i explica el canvi de REData a ICAEN

**Repositori**
- [ ] README amb una sola ordre per arrencar, exemples de crides i enllaç als documents
- [ ] `.env.example` complet i **cap secret** al repo
- [ ] Tests passen i la CI és verda (també amb Postgres si es fa U2)
- [ ] L'historial mostra commits dels dos (revisar amb `git shortlog -sn`)
- [ ] `docs/ESTAT.md` i el README coincideixen amb la realitat
- [ ] Un clon net arrenca amb l'ordre del README (**ho prova l'Unai**)

**Diapositives i demo**
- [ ] Una idea per diapositiva; diagrama i captures nítids
- [ ] Notes de cada persona acabades i en les seves paraules
- [ ] Assajades dues vegades amb cronòmetre (10 minuts)
- [ ] Demo preparada i pla B (captures) a mà

**Web**
- [ ] 375 px i 1440 px sense errors; teclat; contrast; moviment reduït
- [ ] Cap text en anglès a la interfície

## 10. Ordres útils

```bash
# començar un bloc
git fetch origin && git switch main && git pull && git switch -c otto/tema

# posar-te al dia abans de pujar
git fetch origin && git rebase origin/main

# tests del backend (primer cop: PYTHON=python sh scripts/gen_proto.sh)
cd backend && pytest

# arrencar el sistema complet
cp .env.example .env     # omple els secrets (o usa ./start.sh)
docker compose up --build -d
curl -s localhost:8000/health

# veure qui ha fet què
git shortlog -sn
```

Si algun cop us encalleu amb git o amb una part del codi, demaneu-ho al Claude: podeu enganxar-li
l'error i el fitxer, i us l'arregla a la vostra branca.
