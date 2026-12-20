# Informe final: esquelet

Cada secció és un fitxer. **Només escriu en el fitxer qui n'és propietari** (cap fusió dolenta).
Dins de cada fitxer hi ha: qui l'escriu, què ha de dir, les dades que ja tenim al repo i les
figures o taules que convé posar. **Esborreu les indicacions quan escriviu el text definitiu.**

| Fitxer | Secció | Propietari | Extensió orientativa |
|---|---|---|---|
| [00-portada-i-format.md](00-portada-i-format.md) | Portada i format | Tots dos | 1 pàgina |
| [01-resum.md](01-resum.md) | Resum | Otto | ½ pàgina |
| [02-arquitectura.md](02-arquitectura.md) | Arquitectura i decisions | Unai | 2 pàgines |
| [03-apis-i-pipeline.md](03-apis-i-pipeline.md) | APIs públiques i pipeline | Otto | 2 pàgines |
| [04-dades-i-formules.md](04-dades-i-formules.md) | Model de dades i fórmules | Otto | 2 pàgines |
| [05-api-documentacio.md](05-api-documentacio.md) | Documentació de l'API | Unai | 2 pàgines |
| [06-resiliencia.md](06-resiliencia.md) | Resiliència i fallada | Unai | 1,5 pàgines |
| [07-test-de-carrega.md](07-test-de-carrega.md) | Test de càrrega | Unai | 1,5 pàgines |
| [08-logs-i-interficies.md](08-logs-i-interficies.md) | Logs i interfícies | Unai (logs) i Otto (webs) | 2,5 pàgines |
| [09-us-de-ia.md](09-us-de-ia.md) | Ús de la IA a la interfície | Otto | 1 pàgina |
| [10-modul-e-grpc.md](10-modul-e-grpc.md) | Mòdul E (gRPC) | Unai | 1,5 pàgines |
| [11-desplegament-i-hores.md](11-desplegament-i-hores.md) | Desplegament i hores | Unai (guia) i cadascú (hores) | 1 pàgina |
| [12-conclusions.md](12-conclusions.md) | Conclusions | Tots dos | 1 pàgina |

**Total aproximat: 18–20 pàgines amb figures.** Millor 16 de clares que 25 plenes.

## Com ho muntem en un sol PDF

1. Cadascú acaba els seus fitxers (en una branca pròpia, amb PR).
2. Un de nosaltres (l'Otto) enganxa el text a un document de **Google Docs o LibreOffice Writer** i hi aplica
   els estils de títol (Títol 1, 2, 3).
3. Es generen **l'índex, la llista de figures i la de taules amb l'eina del processador** (no a mà).
4. S'hi posen portada, capçalera, **número de pàgina i total**, text justificat i mida mínima de 10 pt.
5. Es revisa creuat (cada un llegeix la part de l'altre) i s'exporta a PDF.

Les imatges (captures i diagrames) van a [img/](img/) amb noms clars: `fig-03-atles.png`, `fig-06-health-degradat.png`...

## Regles de redacció (resum)

- Primera persona del plural, frases curtes, poca jerga: "vam provar…, vam veure que…, vam decidir…".
- Cada decisió: **què vam triar, què vam descartar i per què**.
- Cada figura i taula: **número, títol i una frase al text que la presenta** ("la figura 3 mostra…").
- Citar fonts (APA o UNE-ISO 690) quan diguem alguna cosa que no és nostra.
- Més xifres que adjectius. Sincers amb les limitacions.
