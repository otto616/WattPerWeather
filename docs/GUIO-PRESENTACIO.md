# Guió de la presentació: WattPerWeather

Durada de l'enunciat: 10 minuts de presentació i demo, més 3 de preguntes. Parlen els dos: uns 5 minuts cadascú.
Ordre: portada, 2, 3, 4 i 5 (Otto) · 6, 7, 8, 9 i 10 (Unai) · 11 (tots dos) · 12 (Otto).
El text de sota és el que es diu. Les accions de la demo van entre claudàtors.

---

# OTTO (4 min 57 s)

## Diapositiva 1 · Portada (10 s)

«Hola, som l'Otto i l'Unai, i això és WattPerWeather.»

## Diapositiva 2 · La pregunta (35 s)

«La pregunta que respon el nostre projecte és molt senzilla: a Catalunya, on té més sentit posar plaques solars, aerogeneradors o petites centrals d'aigua? Ho mirem comarca per comarca, les 43. Una comarca amb molt de sol i poques plaques és una bona oportunitat. Una amb molt de sol que ja està plena de plaques, no tant.»

## Diapositiva 3 · Les dades (40 s)

«Per respondre-ho creuem dues APIs públiques. Open-Meteo ens dona el temps: sol, vent, pluja, neu i el cabal dels rius. I la Generalitat, amb les dades obertes de l'ICAEN, ens diu què hi ha ja construït: parcs eòlics, plantes solars, autoconsum i centrals. Un servei a part baixa el temps cada 6 hores i les instal·lacions cada 24 hores, les neteja i les guarda a la base de dades. Quan algú obre la web, no es va mai a les APIs externes: només es llegeix la base de dades.»

## Diapositiva 4 · La nota (55 s)

«Per cada comarca posem una nota de 0 a 1 al sol, al vent i als rius. Fem servir una escala comuna per poder-les comparar i pintar-les en un mapa. Després mirem quant hi ha ja instal·lat per quilòmetre quadrat, perquè una comarca gran no es pot comparar amb una de petita: això és la saturació. L'oportunitat és la nota del recurs multiplicada per un menys la saturació. Per exemple, Garrigues té el millor sol i molt poc construït, i en solar surt amb un 0,94, la primera de les 43. És una guia per comparar comarques, no un estudi d'inversió, perquè no tenim costos, terreny ni connexió a la xarxa elèctrica.»

## Diapositiva 5 · Demo de la web (2 min 15 s)

«Això és l'atles, en directe. [Mostrar el mapa.] El relleu és real, amb dades d'elevació obertes, i cada comarca té una columna i una cortina que pugen fins a la seva puntuació; el color és la mateixa nota. [Arrossegar, fer zoom i girar el mapa amb el clic dret.] Es pot moure, apropar i girar. [Clic a «Eòlica».] Si canvio a eòlica, surten les turbines i canvia la nota de cada comarca. [Clic a Garrigues.] Faig clic a una comarca i veig la puntuació de cada tecnologia, el recurs i quant hi ha ja construït. [Botó «Obre Garrigues».] Aquesta és la pàgina de la comarca, amb el clima, les instal·lacions i com es compara amb la mitjana de Catalunya. [Botó «Segueix aquesta comarca», posar una alerta i desar.] L'usuari pot seguir la comarca i posar-hi una alerta, perquè l'avisem quan la puntuació arribi a un valor. [Obrir «Preferides».] Aquí queden les comarques que segueix, amb la nota d'ara i si l'alerta s'ha activat.»

## Diapositiva 11 · Conclusions (22 s)

«Del projecte ens emportem que les dades reals no són netes: vam descobrir una comarca nova, el Lluçanès, i vam haver d'arreglar unitats que no quadraven. Si seguíssim, afegiríem més fonts, com la xarxa elèctrica, i milloraríem la fórmula de la hidràulica.»

## Diapositiva 12 · Preguntes (5 s)

«Moltes gràcies. Si teniu preguntes, les respondrem.»

---

# UNAI (4 min 58 s)

## Diapositiva 6 · Com està muntat (55 s)

«Tot s'arrenca amb una sola ordre de Docker Compose, i són quatre peces. La web, que veu l'usuari; l'API, que comprova qui és, calcula les puntuacions i respon; el servei d'ingestió, que va a buscar les dades de fora; i la base de dades, que ho guarda tot. Només la web i l'API es veuen des de fora; la base de dades i la ingestió són dins d'una xarxa interna. El detall més important és que quan un usuari consulta, l'API no va mai a les APIs externes: només llegeix la base de dades. Per això, si una font cau, la web segueix funcionant.»

## Diapositiva 7 · Ingestió i gRPC, amb demo (1 min 20 s)

«L'API i la ingestió es parlen per gRPC, que és com un telèfon intern entre dos programes, amb un guió fix. L'API pot demanar una càrrega, preguntar com va i seguir-ne el progrés en directe. Només es pot arribar a la ingestió des de dins de Docker i amb una clau compartida. Si es repeteix la mateixa petició no es duplica res, perquè cada càrrega porta una clau que la identifica. [Entrar al panell d'admin, anar a «Càrregues».] Ara ho veiem. [Prémer «Carrega ara» a l'ICAEN.] Es veu la barra de progrés i el registre en directe, a mesura que baixa i desa les dades. [Esperar que acabi.] Surt «parcial» perquè la Generalitat va tancar un dels seus conjunts de dades el 16 de desembre; la càrrega continua amb la resta i no es perd res. A l'historial es veuen les càrregues de les dues fonts, Open-Meteo i ICAEN, amb els registres llegits i desats.»

## Diapositiva 8 · Escenari de fallada, amb demo (1 min 10 s)

«Ara l'escenari de fallada. Aturem expressament la ingestió. [A la terminal: `docker compose stop ingestion`; recarregar la web.] La web continua funcionant i mostra un avís de mode degradat; l'API respon amb les últimes dades desades i diu quina antiguitat tenen. [Obrir `/health`.] I l'estat de salut diu que el sistema està degradat i que la ingestió no està disponible. Si el que cau és una font externa, la càrrega es reintenta amb espera creixent i, si segueix fallant, un circuit breaker deixa de cridar-la una estona perquè no es quedi tot penjat. [A la terminal: `docker compose start ingestion`.] Tornem a arrencar la ingestió i en menys d'un segon tot torna a estar bé.»

## Diapositiva 9 · Test de càrrega (40 s)

«Hem fet una prova de càrrega amb Locust, amb 10 i 50 usuaris, un minut cada nivell, només contra la nostra plataforma. El coll d'ampolla era que recalculàvem l'anàlisi a cada petició. Hi hem afegit una memòria cau que s'invalida sola quan acaba una càrrega de dades. Amb 50 usuaris, el p95 baixa de 31 a 8 mil·lisegons i no hi ha cap error. Ho hem provat en local, no en un servidor real.»

## Diapositiva 10 · Qualitat (30 s)

«Tenim 77 tests automàtics, a tres nivells, amb una integració contínua que els passa a cada push. Les contrasenyes es guarden amb bcrypt i sal, i cap secret és al repositori: tot va en variables d'entorn. Els logs són JSON, i cada petició té un identificador que surt a totes les seves línies; mai hi surten contrasenyes ni tokens.»

## Diapositiva 11 · Conclusions (23 s)

«Hem après que fer que un sistema aguanti les fallades és tan important com fer-lo funcionar: reintents, circuit breaker, proves de càrrega i que s'arrenqui amb una sola ordre. I com a millora, faríem que el límit de peticions i la memòria cau es comparteixin entre processos.»

---

# Preguntes i respostes (3 minuts)

Qui respon: les de dades, fórmula, web i mapa, l'Otto; les de servidor, seguretat, gRPC, fallades i càrrega, l'Unai; les de IA i feina de cadascú, tots dos.
Si no se sap alguna cosa: «Això no ho hem provat, però el que sabem és…».

## Per a l'Otto

**Per què aquestes dues APIs?**
Perquè donen dades per comarca, són obertes i gratuïtes i no necessiten clau. Open-Meteo ens dona el clima i els rius, i l'ICAEN, què hi ha ja construït amb el municipi de cada projecte. Així les podem creuar per comarca.

**Cada quan es carreguen les dades?**
Open-Meteo cada 6 hores, i només des de l'últim dia desat (la primera vegada baixa dos anys). L'ICAEN cada 24 hores, perquè les instal·lacions canvien poc. A més, es carreguen en arrencar. Respectem els límits de cada font amb pauses entre peticions.

**Com es calcula el recurs?**
Solar: la radiació mitjana. Eòlica: la potència del vent, ½·ρ·mitjana(v³), a 10 metres. Hidro: el logaritme del cabal del riu principal. Tot es passa a una escala de 0 a 1 entre les comarques.

**Què és la saturació i per què el percentil 90?**
Són els MW instal·lats per km² dividits pel percentil 90 de les comarques que ja tenen potència, amb un màxim d'1. Fem servir el percentil 90 i no el màxim perquè amb el màxim una sola comarca extrema feia semblar que totes les altres estaven buides.

**Per què de 0 a 1?**
Perquè el sol, el vent i els rius tenen unitats diferents. Amb una escala comuna es poden comparar, multiplicar i pintar en un mapa.

**Què passa si una comarca no té dades?**
Surt amb `null`, mai amb un 0, perquè 0 voldria dir «mal recurs» i no és el mateix que «no ho sabem». A més, cada resposta diu quines dades falten o estan velles.

**Us refieu del resultat?**
És una guia per comparar comarques, no un estudi d'inversió. A solar, la relació entre el recurs i la potència instal·lada és gairebé nul·la (r ≈ −0,03): no es construeix només on hi ha més sol. No en sabem la causa, i ho diem a la web.

**Quines limitacions té?**
No tenim costos, terreny protegit, xarxa elèctrica ni permisos. La hidro depèn dels rius grans, i per això surten primeres comarques de l'Ebre. El vent es mesura a 10 metres, més baix que un aerogenerador. I la solar pot sortir una mica baixa en plantes grans posteriors al 2023.

**Per què 43 comarques i no 42?**
Perquè el Lluçanès es va crear el 2023. La nostra càrrega va fallar amb ell i el vam afegir.

**Com netegeu les dades?**
Els parcs eòlics en servei no tenen número d'expedient, i fem servir el nom com a identificador. Un projecte que passa per diversos municipis surt repetit: ens quedem amb el màxim i el repartim. I l'autoconsum barrejava W i kW: tot el que passa d'un màxim realista es tracta com un error d'unitats.

**On són els insights per usuari?**
A les comarques que cada usuari segueix, amb la seva nota i una alerta pròpia: la pàgina «Preferides» mostra la puntuació d'ara i si l'alerta s'ha activat. Són dades de cada usuari, no de tots.

**D'on surt el relleu del mapa 3D?**
És un model d'elevació obert, les Terrain Tiles d'AWS (SRTM, NASADEM, EU-DEM). Les vam baixar un sol cop i són al repositori; el mapa es dibuixa amb three.js. El sistema en marxa no crida cap API de relleu. Si el navegador no té WebGL, la web mostra un mapa pla.

## Per a l'Unai

**Com evitem duplicats en una càrrega?**
Cada càrrega porta una clau del client, que és única a la taula `etl_runs`: si arriba dues vegades, es retorna la mateixa càrrega. A més, les dades es desen amb `INSERT … ON CONFLICT`, així que repetir una càrrega no crea files noves.

**Com funciona l'autenticació?**
Amb JWT. El token d'accés dura 15 minuts i el de refresc, 7 dies. Quan es refresca, el token de refresc vell deixa de valer (rotació); si algú en reutilitza un de gastat, es cancel·la tota la sessió. Les contrasenyes es guarden amb bcrypt i sal. Un correu que no existeix i una contrasenya errònia donen el mateix 401 i triguen el mateix.

**Per què gRPC?**
Perquè la ingestió es desplega i s'escala sola, el contracte és tipat i versionat, i el progrés d'una càrrega arriba en directe amb streaming. Costa un procés més, una clau compartida i un salt de xarxa d'uns 1 ms de mediana, que hem mesurat.

**Què passa si cau Open-Meteo?**
Cada crida té un temps màxim de 20 segons. Els errors temporals (timeout, 5xx, 429) es reintenten fins a 4 vegades amb espera creixent; els altres 4xx no. Després de 3 fallades seguides, un circuit breaker deixa de cridar la font 5 minuts. Mentrestant, l'API segueix servint les dades desades i diu quina antiguitat tenen, i `/health` ho mostra.

**I si cau tot el servei d'ingestió?**
L'API segueix responent amb les dades de la base de dades. Els resultats i l'historial es continuen llegint; només les càrregues manuals responen 503. Quan es torna a arrencar, les càrregues que havien quedat a mitges es tanquen com a fallides.

**Per què compartiu la base de dades?**
Perquè si la ingestió cau, l'API continua llegint resultats i historial. Fer que l'API ho llegís tot per gRPC afegiria un mode de fallada més per a lectures senzilles.

**Com funciona la memòria cau i què en falta?**
Les respostes d'anàlisi es guarden en memòria amb una clau que inclou l'hora de l'última càrrega acabada; quan en acaba una de nova, les entrades velles deixen de servir. Caduquen també als 5 minuts. És una cau per procés: amb diverses màquines caldria una cau compartida, per exemple Redis.

**Com heu fet la prova de càrrega?**
Amb Locust, contra dos endpoints d'anàlisi i una lectura simple, amb 10 i 50 usuaris durant 60 segons cada nivell, tot en un ordinador. Amb 50 usuaris, sense cau el p95 és de 31 ms i amb cau, de 8 ms, i les peticions per segon són 158 i 165, sense errors. La base de dades no era el coll d'ampolla: la consulta més lenta triga 4,4 ms.

**Com garantiu la seguretat?**
Cap secret és al repositori: tot va en variables d'entorn. En producció, cada servei no arrenca si un secret té el valor per defecte. L'API limita el login a 10 peticions per minut per IP i cada usuari a 300 per minut. CORS només admet els orígens de la web. La base de dades i la ingestió no publiquen cap port.

**Què proveu amb els tests?**
Tenim 77 tests a tres nivells: amb una base de dades en memòria i les fonts simulades, amb una PostgreSQL real, i una prova de fum contra tot el sistema en marxa. Inclouen els dos ETL, el client amb reintents i circuit breaker, els endpoints, el mode degradat i un servidor gRPC de debò.

**Com seguiu una petició pels logs?**
Cada petició té un `request_id`, que l'API passa a la ingestió com a metadada gRPC: així es veu la mateixa petició als dos serveis. Els logs són JSON, i un filtre amaga contrasenyes i tokens; hem comprovat que no n'hi surt cap.

**Què va passar amb el conjunt de dades que es va tancar?**
El 16 de desembre la Generalitat va tancar el d'autoconsum i va començar a respondre 403. Com que un 403 no es reintenta, només va fallar aquell pas i la càrrega va quedar «parcial», sense esborrar res. Per a una instal·lació nova, hem afegit una còpia de l'última baixada bona, i l'error continua visible a `/health`.

## Per als dos

**Què ha fet la IA?**
Hem fet servir Claude Code per construir part de la web i del codi, i ho declarem a l'informe amb els missatges que vam escriure. L'hem revisat, ho hem provat de debò (navegador, clon net, tests) i sabem explicar tot el codi.

**Què canviaríeu?**
Afegiríem més fonts de dades, com la xarxa elèctrica, milloraríem la fórmula de la hidro perquè no depengui tant dels rius grans, i compartiríem el límit de peticions i la memòria cau entre processos.

**Qui ha fet què?**
L'Otto, sobretot la web, les fórmules i la documentació de les fonts; l'Unai, sobretot la ingestió, l'API, la seguretat, el gRPC, els tests i la prova de càrrega. Tots dos sabem explicar tot el sistema, i l'historial de commits de GitHub mostra la feina dels dos.
