# 1 · Resum

**Propietari:** Otto. **Extensió:** 10–12 línies. **Escriu-ho l'últim**, quan la resta ja és clara.

## Què ha de dir (en aquest ordre)

1. **El problema**: on convé instal·lar plaques solars, aerogeneradors o petites centrals hidroelèctriques a
   Catalunya, comarca per comarca (43 comarques).
2. **La idea**: creuar el **clima** (Open-Meteo) amb **què ja hi ha construït** (dades obertes de l'ICAEN) i
   donar una puntuació d'oportunitat de 0 a 1.
3. **Què hem construït**: una plataforma amb ingestió planificada, API REST protegida amb JWT, una web amb atles
   d'oportunitats i un panell d'admin.
4. **Què aporta de diferent**: aguanta fallades de les fonts externes i ho hem mesurat amb una prova de càrrega.
5. **Mòdul opcional**: la ingestió és un servei a part que parla amb l'API per gRPC.
6. **Limitació principal**: és una guia, no un estudi d'inversió.

## Dades que ja tenim

- 2 APIs públiques, 43 comarques, 7 endpoints analítics (5 creuen les dues fonts), 45 tests, 4 contenidors.
