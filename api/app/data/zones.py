"""Les 42 comarques de Catalunya i els punts de riu per als cabals.

Les coordenades (centroide aproximat) i les àrees (km2, arrodonides) són
aproximades: serveixen per consultar Open-Meteo i per normalitzar la
capacitat instal·lada per superfície, no per fer cartografia.
"""
import re
import unicodedata
from typing import NamedTuple


class ZoneSeed(NamedTuple):
    code: str
    name: str
    lat: float
    lon: float
    area_km2: float


class RiverSeed(NamedTuple):
    zone_code: str
    name: str
    lat: float
    lon: float


def normalize_name(raw: str) -> str:
    """Passa un nom a 'slug': sense accents, en minúscules i amb guions."""
    text = unicodedata.normalize("NFKD", raw)
    text = "".join(c for c in text if not unicodedata.combining(c)).lower()
    return re.sub(r"[^a-z0-9]+", "-", text).strip("-")


_RAW_ZONES = [
    ("Alt Camp", 41.30, 1.28, 538), ("Alt Empordà", 42.25, 2.99, 1357),
    ("Alt Penedès", 41.40, 1.70, 593), ("Alt Urgell", 42.30, 1.40, 1447),
    ("Alta Ribagorça", 42.43, 0.79, 427), ("Anoia", 41.55, 1.65, 866),
    ("Bages", 41.78, 1.85, 1094), ("Baix Camp", 41.15, 1.00, 697),
    ("Baix Ebre", 40.90, 0.55, 1002), ("Baix Empordà", 41.98, 3.05, 700),
    ("Baix Llobregat", 41.40, 1.98, 486), ("Baix Penedès", 41.25, 1.55, 296),
    ("Barcelonès", 41.42, 2.18, 145), ("Berguedà", 42.20, 1.85, 1185),
    ("Cerdanya", 42.38, 1.70, 546), ("Conca de Barberà", 41.38, 1.15, 649),
    ("Garraf", 41.27, 1.80, 185), ("Garrigues", 41.45, 0.85, 799),
    ("Garrotxa", 42.15, 2.50, 735), ("Gironès", 41.98, 2.85, 575),
    ("Maresme", 41.55, 2.45, 398), ("Montsià", 40.65, 0.55, 735),
    ("Noguera", 41.90, 0.95, 1784), ("Osona", 41.95, 2.30, 1260),
    ("Pallars Jussà", 42.20, 0.95, 1343), ("Pallars Sobirà", 42.55, 1.15, 1378),
    ("Pla d'Urgell", 41.62, 0.88, 305), ("Pla de l'Estany", 42.10, 2.75, 262),
    ("Priorat", 41.20, 0.85, 498), ("Ribera d'Ebre", 41.12, 0.65, 827),
    ("Ripollès", 42.25, 2.20, 957), ("Segarra", 41.68, 1.30, 722),
    ("Segrià", 41.65, 0.65, 1396), ("Selva", 41.85, 2.70, 995),
    ("Solsonès", 42.00, 1.55, 1002), ("Tarragonès", 41.15, 1.25, 319),
    ("Terra Alta", 41.05, 0.45, 743), ("Urgell", 41.62, 1.05, 580),
    ("Val d'Aran", 42.70, 0.75, 633), ("Vallès Occidental", 41.55, 2.15, 583),
    ("Vallès Oriental", 41.65, 2.30, 735), ("Moianès", 41.85, 2.10, 340),
    ("Lluçanès", 42.02, 2.03, 364),  # comarca creada el 2023 (les dades de la Generalitat ja hi són)
]

ZONES: list[ZoneSeed] = [
    ZoneSeed(normalize_name(name), name, lat, lon, area) for name, lat, lon, area in _RAW_ZONES
]

# Punts sobre rius reals (el cabal només té sentit si el punt cau sobre un riu).
# La graella de l'API de cabals és de 0,05 graus (uns 5 km): les coordenades són la cel·la
# veïna amb més cabal, comprovada amb dades reals, i són aproximades.
RIVER_POINTS: list[RiverSeed] = [
    RiverSeed("segria", "Segre a Lleida", 41.62, 0.62),
    RiverSeed("alt-urgell", "Segre a la Seu d'Urgell", 42.36, 1.46),
    RiverSeed("noguera", "Segre prop de Balaguer", 41.725, 0.725),
    RiverSeed("pallars-sobira", "Noguera Pallaresa entre Sort i Gerri", 42.375, 1.025),
    RiverSeed("pallars-jussa", "Noguera Pallaresa a Talarn", 42.18, 0.89),
    RiverSeed("alta-ribagorca", "Noguera Ribagorçana sota el Pont de Suert", 42.325, 0.675),
    RiverSeed("val-d-aran", "Garona a Bossòst", 42.775, 0.625),
    RiverSeed("girones", "Ter prop de Girona", 42.025, 2.825),
    RiverSeed("ripolles", "Ter a Sant Joan de les Abadesses", 42.20, 2.19),
    RiverSeed("bages", "Llobregat a Castellbell", 41.625, 1.825),
    RiverSeed("bergueda", "Llobregat a Berga", 42.10, 1.84),
    RiverSeed("baix-ebre", "Ebre al delta (Baix Ebre)", 40.725, 0.625),
    RiverSeed("ribera-d-ebre", "Ebre a Móra d'Ebre", 41.09, 0.64),
    RiverSeed("montsia", "Ebre a Amposta", 40.71, 0.58),
    RiverSeed("garrotxa", "Fluvià a Castellfollit de la Roca", 42.225, 2.575),
    RiverSeed("solsones", "Cardener a Solsona", 41.99, 1.52),
]

_ALIASES = {"aran": "val-d-aran", "vall-d-aran": "val-d-aran"}
_CODES = {z.code for z in ZONES}


def zone_code_for(raw: str) -> str | None:
    """Troba el codi de la comarca a partir d'un nom (o None si no existeix)."""
    slug = normalize_name(raw)
    slug = _ALIASES.get(slug, slug)
    return slug if slug in _CODES else None
