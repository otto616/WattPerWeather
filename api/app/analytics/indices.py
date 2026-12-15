"""Fórmules de l'anàlisi, com a funcions pures (sense base de dades).

Totes les notes van de 0 a 1. Els valors de referència són hipòtesis de treball,
no resultats d'enginyeria: serveixen per comparar comarques entre elles.
"""

SOLAR_REF_KWH_M2 = 7.0   # radiació diària considerada "màxima" (kWh/m2·dia)
MIN_HYDRO_HISTORY = 30   # punts mínims d'història perquè el percentil tingui sentit


def _clamp(x: float) -> float:
    return max(0.0, min(1.0, x))


def solar_index(ghi_kwh_m2: float | None) -> float | None:
    """Nota de recurs solar: radiació diària respecte a la de referència."""
    return None if ghi_kwh_m2 is None else _clamp(ghi_kwh_m2 / SOLAR_REF_KWH_M2)


def hydro_index(history: list[float], current: float | None) -> float | None:
    """Percentil del cabal actual respecte a la història del mateix punt de riu."""
    if current is None or len(history) < MIN_HYDRO_HISTORY:
        return None
    return sum(1 for v in history if v <= current) / len(history)


def saturation(kw_per_km2: float, p90: float) -> float:
    """Potència instal·lada per km2 respecte al percentil 90 de totes les comarques."""
    if p90 <= 0:
        return 0.0
    return _clamp(kw_per_km2 / p90)


def opportunity(resource: float | None, sat: float) -> float | None:
    """Molt recurs i poc instal·lat = bona oportunitat."""
    return None if resource is None else resource * (1.0 - sat)
