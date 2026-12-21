# Notes de l'Otto per a la presentació

**Format de l'enunciat:** 10 minuts de presentació i demo + 3 de preguntes. Parlen els dos, uns 5 minuts cadascú. Diapositives en PDF.

## El teu repartiment

| Diapositiva | Què es veu | Temps |
|---|---|---|
| 1 · Portada | WattPerWeather, els dos noms | 10 s |
| 2 · La pregunta | On convé construir sol, vent o aigua? | 40 s |
| 3 · Les dades | Open-Meteo (6 h) i ICAEN (24 h) | 50 s |
| 4 · La nota | recurs × (1 − saturació) = oportunitat; Garrigues 0,94 | 1 min |
| 5 · Demo de la web | atles 3D en directe | 1 min 30 s |
| 11 · Conclusions (la teva meitat) | hem après / milloraríem | 22 s |
| 12 · Preguntes | respons les de dades, fórmula i limitacions | 3 min (compartit) |

Total teu: uns 4 min 30 s. Els blocs **[si hi ha temps]** et porten a 5 minuts.

## El que dius, diapositiva per diapositiva

**1 · Portada (10 s).** «Som l'Otto i l'Unai i això és WattPerWeather.»

**2 · La pregunta (40 s).** «La pregunta és molt senzilla: a Catalunya, on té més sentit posar plaques solars, molins de vent o petites centrals d'aigua? Ho mirem comarca per comarca, les 43. Una comarca amb molt de sol i poques plaques és una bona oportunitat; una amb molt de sol i ja plena de plaques, no tant.»

**3 · Les dades (50 s).** «Creuem dues APIs públiques. Open-Meteo ens dona el temps: el sol, el vent, la pluja, la neu i el cabal dels rius. I la Generalitat, amb dades obertes de l'ICAEN, ens diu què ja hi ha construït: parcs eòlics, plantes solars, autoconsum i centrals. Al principi volíem fer servir REData, però només dona dades de tot Catalunya i no de cada comarca, així que la vam descartar. Una cosa important: les dades no es demanen quan algú mira la web. Un servei a part les baixa cada 6 hores el temps i cada 24 hores les centrals, les neteja i les guarda a la base de dades. **[Si hi ha temps:** respectem els límits de cada font amb pauses entre peticions i, en tornar a carregar, només demanem el que falta.**]**»

**4 · La nota (1 min).** «Per cada comarca posem una nota de 0 a 1 al sol, al vent i al riu. Fem servir una escala comuna perquè així es poden comparar i pintar en un mapa. Després mirem quant hi ha ja instal·lat per quilòmetre quadrat, perquè una comarca gran no és comparable amb una de petita: això és la saturació. L'oportunitat és la nota del recurs multiplicada per un menys la saturació. Per exemple, a Garrigues, amb molt de recurs i poca saturació, ens dona 0,94 en solar, la primera de les 43. Ho diem clar: és una guia per comparar comarques, no un estudi d'inversió, perquè no tenim costos, terreny ni connexió a la xarxa. **[Si hi ha temps:** la hidràulica fa sortir primeres comarques pel pas de l'Ebre, que no és minihidràulica, i la solar pot sortir una mica baixa en plantes grans posteriors al 2023.**]**»

**5 · Demo de la web (1 min 30 s).** «Aquí canviem a la web en directe. Això és l'atles: el relleu és real, amb dades d'elevació obertes, i cada comarca té una columna i una cortina que s'alcen fins a la seva puntuació; el color és la mateixa nota. *(canvia a Eòlica)* Si canvio a eòlica, apareixen les turbines i canvia la nota. *(clic a Garrigues)* Faig clic a una comarca i veig el detall: com és el seu recurs, quant hi ha ja construït i quines instal·lacions té. *(obre la pàgina i prem «Segueix aquesta comarca»)* L'usuari pot seguir comarques i posar una alerta quan la puntuació arribi a un valor. **[Si hi ha temps:** canvio a tema fosc i a la hora del dia, i amb Ctrl+K salto a qualsevol comarca.**]**»

Passos de la demo: entrar amb el compte d'usuari de prova (les contrasenyes mai a les diapositives) → moure, fer zoom i girar (clic dret) → canviar a Eòlica → clic a Garrigues (o Alt Empordà) → obrir la pàgina → botó «Segueix aquesta comarca» i alerta. **Pla B:** captures de l'atles i de la pàgina de comarca.

**11 · Conclusions (22 s).** «Hem après que les dades reals no són netes: vam canviar d'API, vam descobrir una comarca nova, el Lluçanès, i vam arreglar unitats que no quadraven. Milloraríem la fórmula de la hidràulica i afegiríem més fonts, com la xarxa elèctrica.»

## Preguntes probables i respostes (les teves)

- **Per què aquestes dues APIs?** Donen dades per comarca i són obertes i gratuïtes. REData només té Catalunya sencera o Espanya, mai una comarca.
- **Cada quan es carreguen les dades?** Open-Meteo cada 6 hores (incremental: només des de l'últim dia desat, amb 3 dies de solapament) i ICAEN cada 24 hores, més una càrrega en arrencar. La web mai va a les APIs externes: només llegeix la base de dades.
- **Com es calcula el recurs?** Solar: radiació mitjana. Vent: potència del vent ½·ρ·mitjana(v³) a 10 m. Hidro: logaritme del cabal, log(1+Q). Tot normalitzat de 0 a 1 entre comarques (mínim–màxim).
- **Què és la saturació?** MW instal·lats per km² dividits pel percentil 90 de les comarques que ja tenen potència, limitat a 1. Fem servir el percentil 90 i no el màxim perquè amb el màxim una sola comarca extrema feia semblar que les altres estaven buides.
- **Per què de 0 a 1?** El sol, el vent i els rius tenen unitats diferents; amb una escala comuna es poden comparar, multiplicar i pintar al mapa.
- **I si no hi ha dades d'una comarca?** Surt `null`, mai un 0, perquè un 0 voldria dir «mal recurs» i no és el mateix que «no ho sabem». Cada resposta diu quina font o període és incomplet.
- **Esteu segurs del resultat?** És una guia, no un estudi d'inversió. A solar la correlació entre recurs i potència instal·lada és gairebé nul·la (r ≈ −0,03): no es construeix només on hi ha més sol. Ho diem a la web.
- **Quines limitacions té?** No hi ha costos, terreny protegit, xarxa elèctrica ni permisos. La hidro depèn dels rius grans. El vent es mesura a 10 m, que subestima l'alçada d'un aerogenerador. La solar pot sortir baixa en plantes grans posteriors al 2023. El clima es mostreja en un punt per comarca.
- **Per què 43 comarques si en teníem 42?** Perquè el Lluçanès es va crear el 2023; l'ETL va fallar amb ell i el vam afegir.
- **Com neteu les dades?** Parcs eòlics sense número d'expedient (fem servir el nom), projectes repetits per municipi (ens quedem amb el màxim i el repartim) i un registre d'autoconsum que barrejava W i kW: qualsevol potència per sobre del màxim plausible es tracta com un error d'unitats.
- **Com és el mapa 3D? D'on surt el relleu?** És el model d'elevació de les Terrain Tiles d'AWS Open Data (SRTM, NASADEM, EU-DEM). El vam baixar un sol cop i el tenim al repositori; el mapa es dibuixa amb three.js. El sistema en marxa no depèn de cap API de relleu. Si el navegador no té WebGL, es mostra un mapa pla de reserva.
- **Què ha fet la IA?** Ho hem declarat a l'informe (secció 9): Claude Code per a la web, el disseny i la documentació. L'hem revisat, ho hem provat al navegador i sabem explicar tot el codi.
- **Si no ho sabem:** «Això no ho hem provat, però el que sabem és…».

## Qui respon què

- **Otto:** APIs i REData, fórmula, limitacions, 43 comarques, web i mapa.
- **Unai:** idempotència, autenticació, gRPC, què passa si cau Open-Meteo, test de càrrega.
- **Tots dos:** ús de la IA.
