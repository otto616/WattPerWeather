# 12 Conclusions

**Què hem aconseguit.** Hem construït una plataforma que respon una pregunta concreta: on convé construir energia renovable
a Catalunya, comarca per comarca. Integra dues APIs públiques (Open-Meteo i l'ICAEN), les carrega amb un servei
d'ingestió planificat i idempotent, i les serveix amb una API REST protegida (JWT, rols, set endpoints d'anàlisi, cinc
d'ells amb les dues fonts) i una web amb un atles 3D sobre el relleu real, gràfics, comarques seguides amb alertes i un
panell d'administració. També hem complert els requisits no funcionals: resiliència amb un escenari de fallada assajat,
prova de càrrega amb 10 i 50 usuaris, logs amb identificador de petició, 77 tests i desplegament amb una sola ordre. Com a
mòdul opcional, la ingestió és un servei gRPC separat amb *streaming* del progrés.

**Què hem après.** Les dades reals no són netes: vam descartar REData perquè no té dades per comarca, vam descobrir una
comarca nova (el Lluçanès, 43 i no 42), vam arreglar un registre d'autoconsum que barrejava W i kW i, el 16 de desembre, una
font va deixar de ser pública sense avís. Fer-ho resistent costa més que fer-ho funcionar: reintents, un *circuit
breaker*, dades desades i un `/health` honest. Hem vist què aporta separar una peça (la ingestió) i què costa (un procés més,
un secret compartit i un mode de fallada nou), i que una memòria cau de l'anàlisi redueix el p95 unes quatre vegades amb 50
usuaris. I hem après a no donar res per bo perquè "funciona": les errades més greus amb IA van ser suposicions, no sintaxi.

**Què milloraríem.** (1) Més fonts de dades, com la xarxa elèctrica, i dades de cost i terreny. (2) Una fórmula d'hidro
menys dependent dels rius grans. (3) Un límit de peticions i una memòria cau compartits entre processos.

**Visió crítica.** Les puntuacions serveixen per **comparar comarques entre elles**, no com a estudi d'inversió: no tenim
costos, terreny protegit ni connexió a la xarxa, el vent es mesura a 10 m i la solar pot sortir baixa en plantes grans
posteriors al 2023. A solar, la correlació entre recurs i potència instal·lada és gairebé nul·la (r ≈ −0,03), cosa que
indica que no es construeix només on hi ha més sol; no en podem treure la causa. Les proves de càrrega són en local i en un
sol ordinador.

**Aportació personal i professional.** *Otto.* Jo m'he ocupat sobretot de la web i de les dades: la fórmula de la puntuació, la documentació de les fonts i el mapa 3D sobre el relleu real. He après que unes dades reals mai arriben netes i que el disseny d'una interfície és feina d'iterar, mirar-la de veritat i corregir-la. Professionalment m'emporto el costum de comprovar tot el que genera una IA (al navegador, amb dades reals) i de donar sempre la limitació d'un resultat al costat del resultat. *Unai.* Jo m'he ocupat sobretot del servidor: la ingestió, l'API, la seguretat, el servei gRPC, els tests i la prova de càrrega. He après que fer que un sistema aguanti les fallades és tan important com fer-lo funcionar i que una decisió de disseny (separar la ingestió) té un cost que cal mesurar. Professionalment m'emporto la idea d'escriure primer com ha de fallar una cosa i comprovar-ho amb una prova, no només que funciona quan tot va bé.
