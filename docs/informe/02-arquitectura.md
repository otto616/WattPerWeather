# 2 · Arquitectura i decisions de disseny

**Propietari:** Unai. **Extensió:** 2 pàgines. **Base:** [../architecture.md](../architecture.md).

## Què ha de dir

1. **Diagrama general** (figura 1): navegador → web (nginx) → API → base de dades; servei d'ingestió → fonts externes;
   fletxa gRPC entre API i ingestió; requadre de Docker Compose i xarxes (`frontend`, `backend` interna, `egress`).
2. **Què fa cada peça** en una frase, i què és públic i què no.
3. **Flux de dades**: dos camins independents (la càrrega de fons i la consulta de l'usuari). Remarcar que l'API no va a
   les fonts externes quan algú consulta.
4. **Taula de decisions i alternatives descartades** (taula 1). Per a cada una: què triem, per què i què vam descartar.

## Decisions que ja tenim al repo (per posar a la taula)

| Decisió | Per què | Descartat |
|---|---|---|
| FastAPI + PostgreSQL | Validació tipada i OpenAPI gratis; les dades són taules per comarca i per data | MongoDB, Django |
| Un sol paquet Python, dos processos | Comparteixen el model de dades | Dos repositoris |
| Ingestió com a servei a part (gRPC) | Escala i es desplega per separat; contracte tipat | Tasques en el mateix procés |
| Base de dades compartida | Si la ingestió cau, l'API segueix llegint | L'API passant per gRPC per llegir |
| ICAEN en lloc de REData | Dades per comarca | REData (només Catalunya/Espanya) |
| Agregació al servidor (SoQL) | 250.000 files es converteixen en ~2.000 | Baixar-ho tot |
| Càlcul a la consulta + cache | Les dades canvien poques vegades | Vistes materialitzades |
| JWT d'accés + refresc amb rotació | Sessions curtes i revocables | Sessions al servidor |
| JavaScript pla + nginx | Sense eina de compilació | SPA amb React |

## Figures i taules suggerides

- Figura 1: diagrama d'arquitectura (el de `docs/architecture.md`, dibuixat net).
- Taula 1: decisions i alternatives.
