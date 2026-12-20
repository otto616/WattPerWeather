# 5 · Documentació de l'API

**Propietari:** Unai. **Extensió:** 2 pàgines. **Base:** [../api.md](../api.md) i `http://localhost:8000/docs`.

## Què ha de dir

1. **Llista d'endpoints** (taula 5), agrupats: auth, usuaris, favorits, analítics, ETL, admin, salut.
2. **Flux d'autenticació** (figura 4): registre → login → token d'accés (15 min) → refresc (7 dies, amb rotació) →
   tancar sessió. Rols: usuari i admin. Contrasenyes amb bcrypt i sal. 401 igual per correu o contrasenya errors.
3. **Convencions**: format d'error únic (`{"error": {"code", "message", "details", "request_id"}}`), paginació
   `?page=&limit=`, `X-Request-ID`, `Idempotency-Key` a les càrregues.
4. **Exemples de petició i resposta** (2 o 3, reals): un endpoint analític, una càrrega manual i `/health`.
5. **Com interpretar cada mètrica** (l'enunciat ho demana): potencial, saturació, oportunitat, correlació, veredictes.
6. Una frase: **Swagger va dins l'API** (`/docs`), no depèn d'internet.

## Figures i taules suggerides

- Taula 5: endpoints.
- Figura 4: flux d'autenticació.
- Quadre de codi 1 i 2: exemples de petició i resposta (curts).
