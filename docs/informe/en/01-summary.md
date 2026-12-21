# 1 Summary

WattPerWeather is a web platform that answers one question: **where in Catalonia is it best to build solar panels, wind turbines or small hydro plants?** We look at it county by county (Catalonia has 43 *comarques*), mixing two public sources: the **weather** (Open-Meteo: sun, wind, rain, snow and river flow) and **what is already built** (open data from ICAEN, the Catalan energy institute). A county with a lot of sun and few panels is a good opportunity. A county with a lot of sun that is already full of panels is not so good. For each county and each technology we calculate a score from 0 to 1.

The system runs with Docker Compose and has four parts: a **web app** (an atlas and an admin panel), a **REST API** with JWT login and roles, an **ingestion service** that loads the data on a schedule, and a **PostgreSQL database**. The API has seven analysis endpoints and every answer says how complete and how old the data is. The platform keeps working when an external source fails. We tested this with a failure scenario and with a load test of 10 and 50 users. As the optional module, the ingestion service is separate and talks to the API using gRPC.

The scores are only a guide to compare counties. They are not an investment study, because we do not have costs, land data or grid data.
