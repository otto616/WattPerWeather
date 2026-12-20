# 7 · Test de càrrega

**Propietari:** Unai. **Extensió:** 1,5 pàgines. **Base:** [../loadtest.md](../loadtest.md), `loadtest/results/summary.md`.

## Què ha de dir

1. **Mètode**: Locust, només contra la nostra plataforma (mai contra les APIs públiques); 2 endpoints (un analític),
   **10 i 50 usuaris**, **60 s** cada nivell; mesura de peticions per segon, mediana, **p95** i taxa d'errors.
2. **Resultats abans de la millora** (taula 7).
3. **Coll d'ampolla**: recalcular l'anàlisi a cada petició.
4. **Millora aplicada**: memòria cau amb clau que inclou l'última càrrega correcta (s'invalida sola).
5. **Resultats després** (taula 7, mateixes columnes) i lectura: amb 50 usuaris el p95 de l'anàlisi baixa de **170 ms a 9 ms**
   (valor agregat: de 140 ms a 8 ms).
6. **Honestedat**: s'ha mesurat en local, en un sol ordinador, i la cache és en memòria i per procés.
7. **Cost del salt gRPC** (si no va a la secció 10): mediana 7 → 9 ms amb 10 usuaris; 3 → 4 ms amb 50.

> **Actualitzar les xifres amb la prova final (tasca U6).**

## Figures i taules suggerides

- Taula 7: abans i després per nivell d'usuaris.
- Figura 7: gràfic de barres del p95.
