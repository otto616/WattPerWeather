# 10 · Mòdul E: servei gRPC intern

**Propietari:** Unai. **Extensió:** 1,5 pàgines. **Base:** `proto/wpw_proto/ingestion/v1/ingestion.proto`, [../architecture.md](../architecture.md).

## Què ha de dir (apartats E1, E2 i E3 de l'enunciat)

1. **Contracte**: fitxer `.proto` versionat; el codi es genera en construir la imatge. Crides: `StartRun`, `GetRun`,
   `GetLatestRun`, **`WatchRun`** (streaming del progrés) i `GetStatus`.
2. **Comportament**:
   - `StartRun` és **idempotent** amb una clau generada pel client.
   - Cada crida té un **deadline** (3 s per defecte).
   - **Correspondència d'estats gRPC → HTTP**, en un sol lloc (taula 9).
   - La ingestió **no és accessible des de fora** i l'API s'hi autentica amb un **secret compartit** enviat com a metadada.
   - Si la ingestió cau, l'API segueix amb dades desades i `/health` ho diu.
3. **Què hi guanyem i què costa** (E3): guany = escalar i desplegar per separat, contracte tipat, streaming;
   cost = un procés més, un salt de xarxa i un mode de fallada nou.
4. **Mesura del salt** (E3): mediana i p95 d'una operació amb i sense gRPC, amb un nivell de la prova de càrrega:
   10 usuaris, mediana 7 → 9 ms i p95 15 → 17 ms; 50 usuaris, mediana 3 → 4 ms i p95 7 → 8 ms.
5. **Panell d'admin**: progrés d'una càrrega amb `WatchRun` (captura).

## Taules i figures suggerides

- Taula 9: gRPC → HTTP.
- Figura 16: seqüència d'una càrrega manual (admin → API → gRPC → ingestió → base de dades).
