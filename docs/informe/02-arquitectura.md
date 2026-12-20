# 2 Arquitectura i decisions de disseny

## 2.1 Visió general

La plataforma són **quatre serveis** que s'arrenquen junts amb Docker Compose i una sola ordre (`./start.sh`).
La figura 1 mostra com es connecten.

**Figura 1.** Arquitectura de WattPerWeather: navegador, web (nginx), API (FastAPI), servei d'ingestió (gRPC) i base
de dades (PostgreSQL), amb les tres xarxes de Docker. *(`img/fig-01-arquitectura.png`)*

![Figura 1](img/fig-01-arquitectura.png)

Què fa cada peça:

- **Web (nginx).** Serveix la pàgina (HTML, CSS i JavaScript sense framework) i fa de porta d'entrada: tot el que
  comença per `/api` ho passa a l'API. Com que el navegador només parla amb un origen, no cal obrir CORS en producció.
- **API (FastAPI).** És l'única part pública amb dades. Comprova qui és l'usuari (JWT), quin rol té, valida cada
  paràmetre, calcula l'anàlisi i respon en JSON. També ofereix `/health` i la documentació (`/docs`).
- **Servei d'ingestió.** Fa les càrregues (ETL) de les dues fonts, en segon pla i amb un planificador (cada 6 h
  Open-Meteo i cada 24 h l'ICAEN). L'API li parla per **gRPC** (mòdul E, secció 10).
- **Base de dades (PostgreSQL 16).** La comparteixen l'API i la ingestió.

**Què és públic i què no.** Docker té tres xarxes. La xarxa `backend` és **interna** (sense sortida a internet) i hi
viuen la base de dades, l'API i la ingestió. La xarxa `egress` és l'única amb sortida a internet, i només hi és
la ingestió. La xarxa `frontend` uneix la web i l'API. Ni la base de dades ni la ingestió publiquen cap port: des de
fora només es veuen la web (8080) i l'API (8000).

## 2.2 Dos camins que no es toquen

Hi ha dos fluxos de dades independents:

1. **La càrrega (de fons).** El planificador o un administrador demana una càrrega → la ingestió baixa les dades,
   les neteja i les desa a la base de dades → la càrrega queda registrada a `etl_runs`.
2. **La consulta (de l'usuari).** El navegador demana una anàlisi → l'API la calcula **només amb la base de dades**
   → respon.

El detall important és que **quan algú consulta, l'API no crida mai les fonts externes**. Per això, si Open-Meteo o el
portal de la Generalitat cauen, o si cau el servei d'ingestió sencer, la web continua funcionant amb les dades
desades i diu quina antiguitat tenen (secció 6).

Un sol paquet Python (`wpw`) conté el codi de l'API i de la ingestió. Comparteixen el model de dades (`wpw/core`) i es
construeixen en **una sola imatge de Docker**; només canvia l'ordre d'arrencada.

## 2.3 Decisions i alternatives descartades

La taula 1 recull les decisions principals. Per a cada una, què vam triar, per què i què vam descartar.

**Taula 1.** Decisions de disseny i alternatives descartades.

| Decisió | Per què | Descartat (i per què) |
|---|---|---|
| FastAPI + PostgreSQL | Validació tipada i OpenAPI generat sol; les dades són taules per comarca i data; `INSERT … ON CONFLICT` fa les càrregues idempotents | MongoDB (l'anàlisi creua fonts i necessita *joins*); Django (més pesat per a una API) |
| Un paquet Python, dos processos | L'API i la ingestió comparteixen el model de dades; una sola imatge | Dos repositoris (models duplicats que s'acaben desincronitzant) |
| Ingestió en un servei a part, per gRPC | Es desplega i s'escala sola; contracte tipat; *streaming* del progrés | Tasques en segon pla dins l'API (una càrrega pesada o que peta compartiria procés amb les consultes) |
| Base de dades compartida | Si la ingestió cau, l'API segueix llegint resultats i historial | Que l'API ho llegeixi tot per gRPC (un mode de fallada més per a lectures simples) |
| ICAEN en lloc de REData | L'ICAEN té cada projecte amb el seu municipi | REData: la vam provar i només dona Catalunya o Espanya, mai una comarca |
| Agregar al servidor amb SoQL | Els registres de 143.000 i 250.000 files es converteixen en unes 2.000 | Baixar totes les files (més trànsit i més a prop dels límits) |
| Anàlisi calculada en cada consulta + memòria cau | Les dades només canvien quan acaba una càrrega; la clau de la cau inclou l'última càrrega | Vistes materialitzades (més peces per a només 43 comarques) |
| Estadístiques d'ús escrites per lots | Cap escriptura extra a la base de dades per petició | Un `INSERT` per petició (risc de coll d'ampolla amb càrrega) |
| JavaScript pla + nginx | Sense eina de compilació; mateix origen per a `/api` | React (eines de compilació que aquesta mida no necessita) |
| JWT d'accés (15 min) + refresc (7 dies) amb rotació | Sessions curtes i revocables, sense estat al servidor | Sessions desades al servidor |

Dues decisions es van confirmar amb proves. La **base de dades compartida**: amb la ingestió aturada, l'historial
i els resultats es continuen servint (secció 6). L'**agregació al servidor**: amb 50 usuaris, cap consulta de
l'anàlisi triga més de 5 ms a PostgreSQL (secció 7).
