# 8 · Logs i interfícies

**Propietaris:** Unai (8.1 logs) i Otto (8.2 interfícies). **Extensió:** 2,5 pàgines.

## 8.1 Estratègia de logs (Unai)

- Logs **JSON** (un objecte per línia) amb marca de temps, nivell, servei i **`request_id`** que apareix a totes les
  línies d'una petició, també a la ingestió quan ve de l'API.
- **Mai** contrasenyes ni tokens (hi ha un test). Missatge d'error de login sense correu.
- **Mostra real** (quadre de codi 3): una petició seguida a l'API i a la ingestió.
- Estadístiques d'ús guardades a `request_log` i esborrades als 30 dies.

## 8.2 Interfícies (Otto)

- **Web d'usuari**: registre i entrada, atles amb alçada i color segons la puntuació, rànquing, pàgina de comarca,
  comarques seguides amb alertes, perfil. Explicar la idea del mapa en 3–4 línies.
- **Panell d'admin**: usuaris (CRUD), càrregues amb progrés en directe i historial, dades en brut, ús i estat de les fonts.
- **Captures** (figures 8 a 15): entrada, atles, atles en mode eòlic, targeta de comarca, pàgina de comarca,
  admin usuaris, admin càrregues, admin ús. Cada una amb una frase que expliqui què es veu.
- Una frase sobre **el disseny**: senyera com a marca, colors per tecnologia, tot en català i amb moviment reduït.

## Figures suggerides

- Figures 8–15: captures finals (tasca O6).
