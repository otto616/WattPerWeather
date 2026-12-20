# 6 · Resiliència i escenari de fallada

**Propietari:** Unai. **Extensió:** 1,5 pàgines. **Base:** [../failure-demo.md](../failure-demo.md), `backend/wpw/ingestion/http_client.py`.

## Què ha de dir

1. **Estratègia** en 5 punts: temps màxim a cada crida (20 s); reintents amb espera creixent per a errors temporals
   (temps esgotat, 5xx, 429; no per a la resta de 4xx); **degradació amb gràcia** (l'API serveix dades desades i diu
   l'antiguitat); **`/health`** amb l'estat de la base de dades, de la ingestió i de cada font; **circuit breaker**
   (obre després de 3 fallades i espera 5 minuts).
2. **Escenari de fallada A**: s'atura el servei d'ingestió. Què passa: `/health` diu `degraded`, la web mostra l'avís,
   `POST /etl/.../run` dona 503 amb el format d'error comú, i les consultes segueixen amb dades desades.
3. **Escenari de fallada B**: una font externa deixa de respondre. La càrrega acaba `failed` (a la prova d'ICAEN,
   en uns 17 s), el circuit s'obre, l'historial ho guarda i **l'API continua responent 200**.
4. **Resultat**: taula amb el que vam fer, el que va passar i les captures.

## Figures i taules suggerides

- Taula 6: mesures de resiliència (reintents, temps, circuit).
- Figura 5: captura de `/health` en mode degradat.
- Figura 6: captura del banner de la web i de l'historial amb una càrrega fallida.
