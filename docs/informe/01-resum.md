# 1 Resum

WattPerWeather és una plataforma web que respon una pregunta senzilla: **a Catalunya, on convé més
instal·lar plaques solars, aerogeneradors o petites centrals hidroelèctriques?** Ho analitzem comarca per
comarca, a les 43 comarques, creuant dues fonts públiques: el **clima** (Open-Meteo: sol, vent, pluja, neu i
cabal dels rius) i **el que ja hi ha construït** (dades obertes de l'ICAEN, de la Generalitat). Una comarca amb
molt de sol i poques plaques és una bona oportunitat; una amb molt de sol i ja plena de plaques ho és menys.
Per a cada comarca i cada tecnologia calculem una puntuació d'oportunitat entre 0 i 1.

El sistema es desplega amb Docker Compose i té quatre peces: una **web** (atles interactiu i panell d'admin),
una **API REST** protegida amb JWT i rols, un **servei d'ingestió** que carrega les dades de manera planificada i
una **base de dades PostgreSQL**. L'API té set endpoints d'anàlisi (cinc d'ells combinen les dues fonts) i cada
resposta diu com de completes i recents són les dades. La plataforma està pensada per **seguir funcionant quan
una font externa falla**: reintents amb espera creixent, un circuit breaker, dades desades i un `/health` que
informa de l'estat de cada font. Ho hem provat amb un escenari de fallada i amb una prova de càrrega amb 10 i 50
usuaris. Com a mòdul opcional, la ingestió és un servei separat que parla amb l'API per gRPC.

Les puntuacions són una **guia per comparar comarques**, no un estudi d'inversió: no tenim costos, terreny ni
connexions a la xarxa elèctrica.
