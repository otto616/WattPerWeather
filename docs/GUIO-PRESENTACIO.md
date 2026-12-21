# Guió de la presentació: WattPerWeather

Durada de l'enunciat: 10 minuts de presentació i demo, més 3 de preguntes. Parlen els dos, uns 5 minuts cadascú, i es van alternant.
Ordre: portada i 2 (Unai) · 3 (Otto) · 4 i 5 (Unai) · 6, 7 i 8 (Otto) · 9 (Unai) · 10 (Otto) · 11 (un tros cadascú) · 12 (Otto).
Repartiment: l'Unai explica la idea, la nota, la web i el resultat de la prova de càrrega; l'Otto explica les dades i com està muntat per dins.
Temps: Unai 4 min 57 s · Otto 5 min 3 s.
El text de sota és el que es diu. Les accions de la demo van entre claudàtors.

---

## Diapositiva 1 · Portada (10 s) · Unai

«Hola, som l'Unai i l'Otto, i això és WattPerWeather.»

## Diapositiva 2 · La pregunta (35 s) · Unai

«La pregunta és senzilla: a Catalunya, on té més sentit posar plaques solars, aerogeneradors o petites centrals d'aigua? Ho mirem comarca per comarca, les 43. Una comarca amb molt de sol i poques plaques és una bona oportunitat. Una amb molt de sol que ja està plena de plaques, no tant.»

## Diapositiva 3 · Les dades (40 s) · Otto

«Per respondre-ho fem servir dues fonts de dades públiques. Open-Meteo ens dona el temps: sol, vent, pluja i rius. I la Generalitat, amb les dades obertes de l'ICAEN, ens diu què hi ha ja construït: parcs eòlics, plaques solars i centrals. Un programa a part les baixa automàticament, el temps cada 6 hores i les instal·lacions cada 24, les neteja i les guarda. Quan algú obre la web, només es llegeix el que ja tenim guardat, i per això va ràpida.»

## Diapositiva 4 · La nota (55 s) · Unai

«Per cada comarca posem una nota de 0 a 1 al sol, al vent i als rius, perquè així es poden comparar i pintar en un mapa. Després mirem quant hi ha ja instal·lat per quilòmetre quadrat: això és la saturació. L'oportunitat és la nota del recurs multiplicada per un menys la saturació. Per exemple, Garrigues té molt de sol i poc construït, i en solar surt amb un 0,94, la primera de les 43. És una guia per comparar comarques, no un estudi d'inversió, perquè no tenim costos, terreny ni connexió a la xarxa elèctrica.»

## Diapositiva 5 · Demo de la web (2 min 15 s) · Unai

«Això és l'atles. [Mostrar el mapa.] El relleu és real, i cada comarca té una columna que puja fins a la seva nota; el color és la mateixa nota. [Arrossegar, fer zoom i girar el mapa amb el clic dret.] Es pot moure, apropar i girar. [Clic a «Eòlica».] Si canvio a eòlica, surten les turbines i canvia la nota de cada comarca. [Clic a Garrigues.] Faig clic a una comarca i veig la nota de cada tecnologia i quant hi ha ja construït. [Botó «Obre Garrigues».] Aquesta és la pàgina de la comarca, amb el clima, les instal·lacions i com es compara amb la mitjana de Catalunya. [Botó «Segueix aquesta comarca», posar una alerta i desar.] L'usuari pot seguir la comarca i posar-hi una alerta, perquè l'avisem quan la nota arribi a un valor. [Obrir «Preferides».] Aquí queden les comarques que segueix, amb la nota d'ara i si l'alerta s'ha activat.»

## Diapositiva 6 · Com està muntat (55 s) · Otto

«El sistema té quatre peces i s'arrenca amb una sola ordre. La web, que és el que veu l'usuari. L'API, que és el servidor: comprova qui ets, calcula les notes i respon. La ingestió, que va a buscar les dades de fora. I la base de dades, on es guarda tot. Només la web i l'API es veuen des de fora. El més important és que quan algú consulta, l'API mira només la base de dades i no les fonts externes. Per això, si una font falla, la web continua funcionant.»

## Diapositiva 7 · Ingestió i gRPC, amb demo (1 min 20 s) · Otto

«L'API i la ingestió es parlen amb gRPC, que és un canal intern entre dos programes. Serveix perquè l'API pugui dir a la ingestió: «comença una càrrega», «com va?» i «avisa'm del progrés». Només s'hi pot arribar des de dins del sistema i amb una clau compartida, i si es repeteix la mateixa petició no es duplica res. [Entrar al panell d'admin, anar a «Càrregues».] Ara ho veiem. [Prémer «Carrega ara» a l'ICAEN.] Es veu la barra de progrés i el registre mentre baixa i desa les dades. [Esperar que acabi.] Surt «parcial» perquè la Generalitat va tancar un dels seus conjunts de dades el 16 de desembre; la resta es carrega i no es perd res. A l'historial hi ha les càrregues de les dues fonts.»

## Diapositiva 8 · Escenari de fallada, amb demo (1 min 10 s) · Otto

«Ara l'escenari de fallada. Aturem expressament la ingestió. [A la terminal: `docker compose stop ingestion`; recarregar la web.] La web continua funcionant i mostra un avís de mode degradat; ensenya les últimes dades desades i diu quina antiguitat tenen. [Obrir `/health`.] I l'estat de salut diu que el sistema està degradat i que la ingestió no està disponible. Si el que falla és una font externa, la càrrega es reintenta diverses vegades i, si segueix fallant, es deixa de cridar una estona perquè no es quedi tot penjat. [A la terminal: `docker compose start ingestion`.] Tornem a arrencar la ingestió i en menys d'un segon tot torna a estar bé.»

## Diapositiva 9 · Test de càrrega (40 s) · Unai

«Hem provat que la web aguanta amb 10 i 50 usuaris alhora, un minut cada prova. El problema era que recalculàvem l'anàlisi a cada petició. Hi hem afegit una memòria cau, que guarda el resultat i el reutilitza, i s'esborra sola quan arriben dades noves. Amb 50 usuaris, la resposta del 95 % de les peticions baixa de 31 a 8 mil·lisegons, i no hi ha cap error. Ho hem provat en local, no en un servidor real.»

## Diapositiva 10 · Qualitat (30 s) · Otto

«Tenim 77 tests automàtics que es passen a cada canvi. Les contrasenyes es guarden xifrades i no hi ha cap secret al repositori. I els logs porten un identificador per petició, així es pot seguir què ha passat, sense mostrar mai contrasenyes.»

## Diapositiva 11 · Conclusions (22 s) · Unai (primer)

«Del projecte ens emportem que les dades reals no són netes: vam descobrir una comarca nova, el Lluçanès, i vam haver d'arreglar unitats que no quadraven. Si seguíssim, afegiríem més fonts de dades, com la xarxa elèctrica, i milloraríem la fórmula de l'aigua.»

## Diapositiva 11 · Conclusions (23 s) · Otto (després)

«Hem après que fer que un sistema aguanti les fallades és tan important com fer-lo funcionar: reintents, proves de càrrega i que s'arrenqui amb una sola ordre. I com a millora, compartiríem entre processos el límit de peticions i la memòria cau.»

## Diapositiva 12 · Preguntes (5 s) · Otto

«Moltes gràcies. Si teniu preguntes, les respondrem.»

---

# Preguntes i respostes (3 minuts)

Qui respon: les de la idea, la nota, la web, el mapa i la prova de càrrega, l'Unai; les de dades, servidor, gRPC, fallades i seguretat, l'Otto; les de IA i feina de cadascú, tots dos.
Si no se sap alguna cosa: «Això no ho hem provat, però el que sabem és…».

## Per a l'Unai

**Com heu fet la prova de càrrega?**
Hem simulat 10 i 50 usuaris a la vegada durant un minut, tot en un ordinador. Amb 50 usuaris, el 95 % de les peticions va de 31 a 8 mil·lisegons gràcies a la memòria cau, i no hi ha errors.

**Per què aquestes dues APIs?**
Perquè donen dades per comarca, són obertes i gratuïtes i no necessiten clau. Open-Meteo ens dona el clima i els rius, i l'ICAEN, què hi ha ja construït. Així les podem creuar per comarca.

**Com es calcula la nota?**
Solar: la radiació mitjana. Eòlica: la força del vent. Hidro: el cabal del riu principal. Tot es passa a una escala de 0 a 1 entre les comarques, i després es multiplica per un menys la saturació.

**Què és la saturació?**
Els MW instal·lats per km², comparats amb les comarques que més en tenen. Una comarca amb molt de sol que ja està plena de plaques surt amb una nota baixa.

**Per què de 0 a 1?**
Perquè el sol, el vent i els rius tenen unitats diferents. Amb una escala comuna es poden comparar i pintar en un mapa.

**Què passa si una comarca no té dades?**
Surt «sense dades», mai un 0, perquè 0 voldria dir «mal recurs» i no és el mateix que «no ho sabem».

**Us refieu del resultat?**
És una guia per comparar comarques, no un estudi d'inversió. A solar, la relació entre el sol i el que hi ha construït és gairebé nul·la: no es construeix només on hi ha més sol. No en sabem la causa, i ho diem a la web.

**Quines limitacions té?**
No tenim costos, terreny protegit, xarxa elèctrica ni permisos. La hidro depèn dels rius grans, i per això surten primeres comarques de l'Ebre. I el vent es mesura a 10 metres, més baix que un aerogenerador.

**Per què 43 comarques i no 42?**
Perquè el Lluçanès es va crear el 2023. La nostra càrrega va fallar amb ell i el vam afegir.

**Com netegeu les dades?**
Hi havia projectes repetits, projectes sense identificador i unitats barrejades (W i kW). Ho hem arreglat i ho hem fet a la ingestió, abans de guardar res.

**On són els insights per usuari?**
A les comarques que cada usuari segueix, amb la seva nota i una alerta pròpia: la pàgina «Preferides» mostra la nota d'ara i si l'alerta s'ha activat. Són dades de cada usuari, no de tots.

**D'on surt el relleu del mapa 3D?**
D'un model d'elevació obert, que vam baixar una sola vegada. El mapa es dibuixa al navegador. Si el navegador no ho permet, la web mostra un mapa pla.

## Per a l'Otto

**Cada quan es carreguen les dades?**
Open-Meteo cada 6 hores i l'ICAEN cada 24, perquè les instal·lacions canvien poc. A més, es carreguen quan s'arrenca el sistema.

**Com evitem duplicats en una càrrega?**
Cada càrrega porta un identificador únic: si arriba dues vegades, es retorna la mateixa. A més, les dades es desen de manera que repetir una càrrega no crea files noves.

**Com funciona l'autenticació?**
Amb tokens JWT. El d'accés dura 15 minuts i el de refresc, 7 dies; quan es refresca, el vell deixa de valer. Les contrasenyes es guarden xifrades (bcrypt).

**Per què gRPC?**
Perquè la ingestió és un servei a part, amb un contracte clar, i el progrés d'una càrrega arriba en directe. Costa un procés més i una clau compartida, i un petit retard d'1 ms que hem mesurat.

**Què passa si cau Open-Meteo?**
Cada crida té un temps màxim de 20 segons. Si falla, es reintenta fins a 4 vegades amb espera creixent. Si falla 3 vegades seguides, es deixa de cridar 5 minuts. Mentrestant, l'API serveix les dades desades i diu quina antiguitat tenen.

**I si cau tot el servei d'ingestió?**
L'API segueix responent amb la base de dades. Només les càrregues manuals responen un error 503. Quan es torna a arrencar, les càrregues que havien quedat a mitges es tanquen com a fallides.

**Per què compartiu la base de dades?**
Perquè si la ingestió cau, l'API continua llegint resultats i historial. Fer-ho tot per gRPC afegiria un punt de fallada més per a lectures senzilles.

**Com funciona la memòria cau i què en falta?**
Guarda les respostes d'anàlisi i s'esborra quan acaba una càrrega nova; també caduca als 5 minuts. Està dins de cada procés: amb diverses màquines caldria una cau compartida, per exemple Redis.

**Com garantiu la seguretat?**
Cap secret és al repositori: tot va en variables d'entorn. L'API limita els intents de login i les peticions per usuari. La base de dades i la ingestió no són accessibles des de fora.

**Què proveu amb els tests?**
Tenim 77 tests a tres nivells: amb dades de prova, amb una base de dades PostgreSQL real, i una prova contra tot el sistema en marxa. Inclouen la ingestió, els reintents, els endpoints i el mode degradat.

**Com seguiu una petició pels logs?**
Cada petició té un identificador que l'API passa a la ingestió: així es veu la mateixa petició als dos serveis. Els logs no mostren mai contrasenyes ni tokens.

**Què va passar amb el conjunt de dades que es va tancar?**
El 16 de desembre la Generalitat va tancar el d'autoconsum i va començar a respondre 403. Només va fallar aquell pas i la càrrega va quedar «parcial», sense esborrar res. Hem afegit una còpia de l'última baixada bona, i l'error continua visible a `/health`.

## Per als dos

**Què ha fet la IA?**
Hem fet servir Claude Code per construir part de la web i del codi, i ho declarem a l'informe amb els missatges que vam escriure. L'hem revisat, ho hem provat de debò (navegador, clon net, tests) i sabem explicar el que hem entregat.

**Què canviaríeu?**
Afegiríem més fonts de dades, com la xarxa elèctrica, milloraríem la fórmula de la hidro perquè no depengui tant dels rius grans, i compartiríem el límit de peticions i la memòria cau entre processos.

**Qui ha fet què?**
Ens hem repartit la feina i els dos hem treballat en la web, les dades i el servidor; a l'informe hi ha la taula amb el detall, i l'historial de commits de GitHub mostra la feina de cadascú.
