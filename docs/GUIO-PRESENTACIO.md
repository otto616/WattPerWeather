# Guió de la presentació (amb notes del que diu cadascú)

**Temps de l'enunciat: 10 minuts de presentació i demo + 3 de preguntes. Parlen els dos.**
Aquest guió està calculat per **uns 5 minuts cadascú**. Els trossos marcats amb **[si hi ha temps]** es
poden dir si el professor ens deixa arribar a 6–7 minuts per cap; si no, es salten sense que es
perdi el fil.

> Els textos de sota són una **base perquè sonin com nosaltres**. Llegiu-los en veu alta, canvieu
> el que no sigui natural i quedeu-vos amb les vostres paraules. No es memoritza: es coneix la idea.

## Resum del temps

| # | Diapositiva | Qui | Temps |
|---|---|---|---|
| 1 | Portada | — | 0:10 |
| 2 | Quina pregunta responem | Otto | 0:40 |
| 3 | D'on surten les dades | Otto | 0:50 |
| 4 | Com calculem la puntuació | Otto | 1:00 |
| 5 | **Demo de la web** | Otto | 1:30 |
| 6 | Com està muntat | Unai | 1:00 |
| 7 | Ingestió i gRPC + **demo càrrega en directe** | Unai | 1:15 |
| 8 | **Escenari de fallada** (demo) | Unai | 1:00 |
| 9 | Test de càrrega | Unai | 0:45 |
| 10 | Qualitat: tests, seguretat i logs | Unai | 0:30 |
| 11 | Conclusions | Tots dos | 0:45 (22 s cadascú) |
| 12 | Preguntes | Tots dos | 3:00 |

Total: **uns 9 minuts 30**, amb marge per als canvis de diapositiva i de pantalla. L'Otto en fa uns 4 min 20 i l'Unai uns 4 min 50. Els blocs **[si hi ha temps]** sumen un parell de minuts més per cap.

---

## Part 1: Otto

### Diapositiva 2 · Quina pregunta responem (40 s)

**Què es veu:** una imatge gran del mapa (el diorama de Catalunya) i la pregunta en gran:
*On convé construir ara energia renovable a Catalunya?*

**El que diu:**
"Hola, som l'Otto i l'Unai, i us presentem WattPerWeather. La pregunta que ens fem és molt
senzilla: a Catalunya, **on té més sentit posar plaques solars, molins de vent o petites centrals
d'aigua?** Ho mirem comarca per comarca, les 43. La idea és que una comarca amb molt sol i
poques plaques és una bona oportunitat, però una amb molt sol i ja plena de plaques, no tant."

### Diapositiva 3 · D'on surten les dades (50 s)

**Què es veu:** dos quadres amb el logotip de cada font i una fletxa cap a "Base de dades".
Sota, tres línies curtes: *clima* / *què hi ha ja construït* / *cada 6 h i cada 24 h*.

**El que diu:**
"Per respondre-ho creuem **dues APIs públiques**. **Open-Meteo** ens dona el temps: el sol, el
vent, la pluja, la neu i el cabal dels rius. I **la Generalitat, amb dades obertes de l'ICAEN**, ens
diu què ja hi ha construït: parcs eòlics, plantes solars, autoconsum i centrals. Al principi
volíem fer servir REData, però només dona dades de tot Catalunya, no de cada comarca, així que
la vam descartar. Una cosa important: les dades **no es demanen quan algú mira la web**. Un servei
a part les baixa cada 6 hores el temps i cada 24 hores les centrals, les neteja i les guarda a la base de dades."

**[si hi ha temps]** "Respectem els límits de cada font: fem pauses entre peticions i, quan tornem a
carregar, només demanem el que falta, no tot l'historial."

### Diapositiva 4 · Com calculem la puntuació (1 min)

**Què es veu:** un esquema amb tres cubs (sol, vent, riu) → "recurs de 0 a 1"; un segon
quadre "ja construït per km²" → "saturació"; i la fórmula gran:
**oportunitat = recurs × (1 − saturació)**. A sota, un exemple petit: 0,8 × (1 − 0,25) = 0,6.

**El que diu:**
"Per cada comarca posem una nota **de 0 a 1** al sol, al vent i al riu. Fem servir una escala comuna
perquè així es poden comparar i pintar en un mapa. Després mirem **quant hi ha ja instal·lat per
quilòmetre quadrat**, perquè una comarca gran no és comparable amb una de petita. Això és la
**saturació**. L'oportunitat és la nota del recurs multiplicada per un menys la saturació. Per
exemple, amb molt de recurs, 0,8, i poca saturació, 0,25, ens dona 0,6: bona oportunitat. Amb molta
saturació, 0,9, baixa a 0,08: hi ha molt sol, però ja està ple. Ho diem clar: **és una guia per
comparar comarques, no un estudi d'inversió**, perquè no tenim costos, terreny ni connexió a la xarxa."

**[si hi ha temps]** "Tenim limitacions que reconeixem: la hidràulica fa sortir primeres comarques
amb el pas de l'Ebre, que no és minihidràulica, i la solar pot sortir una mica baixa en plantes
grans posteriors al 2023."

### Diapositiva 5 · Demo de la web (1 min 30 s)

**Què es veu:** la web en directe (no una captura). Només es canvia a diapositiva per tornar.

**Passos de la demo (els mateixos sempre):**
1. Entrem amb el compte d'usuari de prova (el que tenim al `.env` i al xat; **no** posem contrasenyes en cap document).
2. **L'atles:** "Cada bloc és una comarca; com més alt, millor oportunitat." Movem el mapa i fem un zoom.
3. Canviem a **Eòlica** i es veuen els molins i les ratlles de vent; tornem a **Totes**.
4. **Clic a una comarca** (per exemple Garrigues o Alt Empordà): s'obre la targeta i "Obre la comarca".
5. A la pàgina de la comarca: "aquí veiem el clima i què hi ha instal·lat", i el botó **Segueix aquesta comarca**.
6. **[si hi ha temps]** Canviem la hora del dia amb la icona de la lluna (el mapa fa de nit).

**El que diu:**
"Això és la web. Aquest mapa és l'atles: cada bloc és una comarca i **l'alçada i el color són la
puntuació**. Si canvio a eòlica, es veuen els molins i el vent que arriba del nord. Faig clic a
una comarca i veig el detall: com és el seu recurs, quant hi ha ja construït i quines instal·lacions
té. L'usuari pot seguir comarques i posar una alerta quan la puntuació arribi a un valor."

---

## Part 2: Unai

### Diapositiva 6 · Com està muntat (1 min)

**Què es veu:** el diagrama d'arquitectura gran: *Navegador → Web (nginx) → API (FastAPI) → Base de dades
(PostgreSQL)*, i a sota *Servei d'ingestió → Open-Meteo / ICAEN*, amb una fletxa taronja entre API i ingestió
(*gRPC*). Tot dins d'un requadre "Docker Compose".

**El que diu:**
"Tot s'arrenca amb **una sola ordre de Docker Compose** i són quatre peces. La **web**, que veu l'usuari;
l'**API**, que comprova qui és, calcula les puntuacions i respon; el **servei d'ingestió**, que va a buscar les dades
de fora; i la **base de dades**, que ho guarda tot. Només la web i l'API es veuen des de fora; la base
de dades i la ingestió són dins d'una xarxa interna. El detall més important és que **quan un usuari
consulta, l'API no va mai a les APIs externes**: només llegeix la base de dades. Per això, si una font cau, la web segueix funcionant."

**[si hi ha temps]** "Ho vam muntar així perquè cada peça es pot canviar o escalar sense tocar les altres.
Vam descartar fer-ho tot en un sol programa, perquè una càrrega pesada compartiria procés amb l'API."

### Diapositiva 7 · Ingestió i gRPC, amb demo (1 min 15 s)

**Què es veu:** a l'esquerra, tres crides simples (*començar*, *com va*, *segueix-ho en directe*); a la dreta,
es canvia a la web d'**admin**.

**El que diu:**
"L'API i la ingestió es parlen per **gRPC**, que és com un telèfon intern entre dos programes, amb un guió fix
i més ràpid que un REST normal. L'API li pot dir a la ingestió *comença una càrrega*, *com va* i *avisa'm del progrés
en directe*. Només és accessible dins de Docker i amb una **clau compartida**. Si premem dues vegades el mateix
botó, **no es duplica res** perquè cada petició porta una clau que identifica la càrrega."

**Demo:** Entrem amb l'admin → **Càrregues** → "Carrega ara" a ICAEN i es veu la barra i el registre en directe.
"Aquí es veu el progrés a mesura que passa, i quan acaba queda a l'historial amb els registres llegits i desats."

> **Pla B si no hi ha internet:** no llancem la càrrega; ensenyem l'**historial de càrregues** de la mateixa pantalla.

**[si hi ha temps]** "El gRPC afegeix un petit retard (un mil·lisegon de mitjana) i un procés més, i ho hem mesurat."

### Diapositiva 8 · Escenari de fallada (1 min)

**Què es veu:** captura del `/health` en mode *degradat* i el banner groc de la web. En directe: un terminal.

**El que diu:**
"El professor demana mostrar què passa quan alguna cosa falla. Aquí apaguem expressament la ingestió."
**Demo:** `docker compose stop ingestion` → recarreguem la web.
"La web **segueix funcionant** i ensenya un avís de mode degradat. L'API continua responent amb les últimes dades
guardades i diu quina antiguitat tenen, i `/health` diu que la ingestió no està disponible. Si el que cau és una
font externa, la càrrega **es reintenta amb espera creixent** i, si segueix fallant, un **circuit breaker** deixa de
cridar-la una estona perquè no es quedi tot penjat."
**Recuperació:** `docker compose start ingestion` (en menys d'un segon `/health` torna a estar bé).

**[si hi ha temps]** "I ens ha passat de veritat: des del 16 de desembre, la Generalitat ha tancat el conjunt
d'autoconsum (ara demana usuari). La plataforma no s'ha trencat: no reintenta un 403, només falla aquell pas, la càrrega
queda *parcial* i no s'esborra res. Perquè una instal·lació nova no es quedi sense aquestes dades, portem al repo
una còpia de l'última baixada bona i ho diem a la càrrega."

> **Pla B si Docker no deixa aturar contenidors:** ensenyar la captura i fer servir l'escenari B en un contenidor nou.

### Diapositiva 9 · Test de càrrega (45 s)

**Què es veu:** una taula petita *abans / després* i un gràfic de barres amb el p95.

| 50 usuaris | Peticions per segon | Latència p95 |
|---|---|---|
| Sense cache | 158 | 31 ms |
| Amb cache | 165 | 8 ms |

> Prova final del 20/12 amb el codi que s'entrega (`docs/loadtest.md`). El 15/12 la versió sense cache donava 140 ms;
> si ho pregunten: la mesura que ha canviat és la de sense cache, no sabem aïllar-ne una sola causa i ho diem.

**El que diu:**
"Hem fet proves de càrrega amb Locust, amb **10 i 50 usuaris** durant un minut, només contra la nostra plataforma.
Vam veure que el coll d'ampolla era que **recalculàvem l'anàlisi a cada petició**. Hi hem posat una memòria cau que
s'esborra quan una càrrega acaba bé. Resultat: **amb 50 usuaris, la mediana passa de 14 a 3 mil·lisegons i el p95 de 31 a 8**,
i no hi ha cap error. La base de dades no era el problema: cada consulta triga menys de 5 mil·lisegons; el que costava
era fer-les totes i calcular les puntuacions a cada petició. Ho hem provat en local, no en un servidor real, i ho diem."

### Diapositiva 10 · Qualitat (30 s)

**Què es veu:** quatre icones amb una frase: *77 tests a tres nivells*, *CI*, *cap secret al repo*, *logs amb request_id*.

**El que diu:**
"Tenim **77 tests automàtics a tres nivells**: amb una base de dades en memòria, amb PostgreSQL de veritat i,
a la integració contínua, una prova de fum que arrenca tota la plataforma i la prova de punta a punta. Les contrasenyes es guarden
amb bcrypt amb sal i els secrets estan fora del repo, en variables d'entorn. Els logs són JSON i **cada petició
porta un identificador** que surt a totes les seves línies, i mai hi surten contrasenyes ni tokens."

---

## Tots dos

### Diapositiva 11 · Conclusions (45 s)

**Què es veu:** tres punts: *El que hem après* / *El que ens ha costat* / *El que milloraríem*.

**Otto (22 s):** "A nivell personal, hem après que **les dades reals no són netes**: vam canviar d'API, vam descobrir
una comarca nova, el Lluçanès, i vam arreglar unitats que no quadraven. Milloraríem el mapa amb relleu real i la fórmula
de la hidràulica."

**Unai (22 s):** "Hem après que **fer-ho aguantar és tan important com fer-ho funcionar**: reintents, fallades,
proves de càrrega i un clon net que arranqui amb una ordre. Ens ha servit per entendre per què el servei d'ingestió
va separat i què costa. Com a millora, afegir més fonts i fer el límit de peticions compartit entre processos."

**[si hi ha temps]** "Hem treballat els dos en branques separades amb revisió creuada, i tots dos sabem explicar tot el sistema."

### Diapositiva 12 · Preguntes (3 min)

**Qui respon què (orientatiu; qui ho sàpiga millor, respon):**

| Si pregunten sobre… | Respon | Idea en una frase |
|---|---|---|
| Per què aquestes dues APIs, i REData | Otto | Perquè donen dades per comarca i són gratuïtes; REData només dona dades de tot Catalunya |
| La fórmula i per què de 0 a 1 | Otto | Escala comuna per comparar i pintar; recurs × (1 − saturació) |
| Limitacions de l'anàlisi | Otto | Només és una guia; hidro amb l'Ebre; vent a 10 m; solar després del 2023 |
| Idempotència de l'ETL | Unai | Clau de la càrrega i `INSERT … ON CONFLICT`: repetir no duplica |
| Autenticació | Unai | JWT d'accés (15 min) i de refresc (7 dies) que es rota; bcrypt amb sal; 401 igual per correu o contrasenya errors |
| Per què gRPC | Unai | Escala i es desplega per separat; contracte tipat; streaming del progrés; cost: un procés més i ~1 ms |
| Si Open-Meteo cau | Unai | L'API no hi va quan consulten; serveix el desat; reintents i circuit breaker |
| Per què 43 comarques i no 42 | Otto | El Lluçanès es va crear el 2023 i totes les fonts ja el fan servir |
| Què ha fet la IA | Tots dos | Ho hem declarat a l'informe; l'hem revisat i sabem explicar tot el codi |
| No ho sabem | Qui sigui | "Això no ho hem provat, però el que sabem és…" |

---

## Llista de la demo (15 minuts abans)

- [ ] Pila arrencada fa més de 10 minuts i **`/health` diu `ok`** (`curl localhost:8000/health`).
- [ ] Dades carregades (l'atles s'omple; si és buit, esperar 1–3 minuts).
- [ ] Comptes d'usuari i d'admin provats (les contrasenyes **no es posen a les diapositives**).
- [ ] Navegador amb pestanyes ja obertes: atles, admin (Càrregues), Swagger (`/docs`) i un terminal.
- [ ] Zoom al 100 %, so apagat, notificacions desactivades i bateria endollada.
- [ ] **Pla B** a mà: captures de l'atles, del banner de fallada i del progrés d'una càrrega, i la taula de la prova de càrrega.
- [ ] Un de nosaltres té el cronòmetre.
- [ ] Hem repassat qui passa a la diapositiva i qui toca el teclat durant la demo.

## Consells per sonar com nosaltres

- Parleu **mirant la gent**, no la pantalla. La diapositiva és un suport, no un guió.
- **Una idea per frase.** Si us perdeu, torneu a "l'API llegeix la base de dades, la ingestió l'omple".
- Quan sortiu una paraula tècnica, **expliqueu-la amb una comparació** (gRPC = telèfon intern; cache = apuntar el
  resultat per no tornar-lo a calcular; circuit breaker = el tèrmic de casa).
- **No cal dir-ho tot**: només l'important. El que no ve a la diapositiva ho podem explicar a les preguntes.
- Si falla alguna cosa en directe, **es diu amb calma i es passa al pla B**: en el fons també és una demostració de resiliència.
