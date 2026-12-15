"""Càlculs d'anàlisi sobre les dades desades. Llegeix només la base de dades, mai les APIs externes."""
import math
from collections import defaultdict
from datetime import date, timedelta
from functools import cached_property

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.analytics.indices import hydro_index, opportunity, saturation, solar_index
from app.db.models import InstalledCapacity, RiverDischarge, RiverPoint, WeatherDaily, Zone

TECHS = ("solar", "wind", "hydro")


def _p90(values: list[float]) -> float:
    positive = sorted(v for v in values if v > 0)
    return positive[math.ceil(0.9 * len(positive)) - 1] if positive else 0.0


class Analytics:
    def __init__(self, session: Session):
        self.s = session
        self._discharge: dict[str, dict[int, dict[date, float]]] | None = None

    @cached_property
    def zones(self) -> dict[str, Zone]:
        return {z.code: z for z in self.s.query(Zone).order_by(Zone.code)}

    # ---- recurs (Open-Meteo) --------------------------------------------------------------
    def _hydro_series(self) -> dict[str, dict[int, dict[date, float]]]:
        if self._discharge is None:
            points = {p.id: p.zone_code for p in self.s.query(RiverPoint)}
            data: dict[str, dict[int, dict[date, float]]] = defaultdict(lambda: defaultdict(dict))
            for r in self.s.query(RiverDischarge).filter(RiverDischarge.m3s.is_not(None)):
                data[points[r.point_id]][r.point_id][r.day] = r.m3s
            self._discharge = data
        return self._discharge

    def _hydro_zone_index(self, zone: str, day: date) -> float | None:
        values = []
        for series in self._hydro_series().get(zone, {}).values():
            history = [v for d, v in series.items() if d <= day]
            idx = hydro_index(history, series.get(day))
            if idx is not None:
                values.append(idx)
        return sum(values) / len(values) if values else None

    def resource(self, tech: str, day: date) -> dict[str, float | None]:
        """Nota de recurs (0..1) per comarca; None si no hi ha dades d'aquell dia."""
        if tech == "hydro":
            return {code: self._hydro_zone_index(code, day) for code in self.zones}
        rows = {r.zone_code: r for r in self.s.query(WeatherDaily).filter_by(day=day, kind="forecast")}
        out: dict[str, float | None] = {}
        for code in self.zones:
            row = rows.get(code)
            if row is None:
                out[code] = None
            elif tech == "solar":
                out[code] = solar_index(row.solar_kwh_m2)
            else:
                out[code] = row.wind_cf
        return out

    # ---- capacitat (Generalitat) ----------------------------------------------------------
    def _registry_year(self) -> int | None:
        return self.s.query(func.max(InstalledCapacity.ref_year)).filter_by(source="registry").scalar()

    def installed_kw(self, tech: str) -> dict[str, float]:
        """Potència en servei per comarca (kW). Solar = registre + plantes; vent = parcs; hidràulica = registre."""
        year = self._registry_year()
        sources = {"solar": ["registry", "solarplants"], "wind": ["windfarms"], "hydro": ["registry"]}[tech]
        out: dict[str, float] = defaultdict(float)
        for r in self.s.query(InstalledCapacity).filter_by(tech=tech, status="in_service"):
            if r.source in sources and r.power_kw and (r.source != "registry" or r.ref_year == year):
                out[r.zone_code] += r.power_kw
        return dict(out)

    def planned(self, tech: str) -> dict[str, tuple[float, int]]:
        out: dict[str, list] = defaultdict(lambda: [0.0, 0])
        for r in self.s.query(InstalledCapacity).filter_by(tech=tech, status="planned"):
            out[r.zone_code][0] += r.power_kw or 0.0
            out[r.zone_code][1] += r.n_items or 0
        return {k: (v[0], v[1]) for k, v in out.items()}

    def kw_per_km2(self, tech: str) -> dict[str, float]:
        kw = self.installed_kw(tech)
        return {code: kw.get(code, 0.0) / z.area_km2 for code, z in self.zones.items()}

    def saturation_map(self, tech: str) -> dict[str, float]:
        density = self.kw_per_km2(tech)
        p90 = _p90(list(density.values()))
        return {code: saturation(v, p90) for code, v in density.items()}

    # ---- qualitat de les dades ------------------------------------------------------------
    def data_quality(self, missing: list[str]) -> dict:
        latest_day = self.s.query(func.max(WeatherDaily.day)).scalar()
        return {
            "complete": not missing,
            "missing": missing,
            "sources": {
                "openmeteo": {"latest_day": latest_day.isoformat() if latest_day else None},
                "generalitat": {"latest_year": self._registry_year()},
            },
        }

    def missing_resource(self, resource: dict[str, float | None], day: date) -> list[str]:
        gaps = [c for c, v in resource.items() if v is None]
        if len(gaps) == len(resource):
            return [f"no resource data for {day.isoformat()}"]
        return [f"resource unavailable for {len(gaps)} counties: {', '.join(gaps)}"] if gaps else []

    # ---- consultes dels endpoints ---------------------------------------------------------
    def ranking(self, tech: str, day: date) -> tuple[list[dict], list[str]]:
        res = self.resource(tech, day)
        rows = [{"zone": c, "name": self.zones[c].name, "tech": tech, "index": v}
                for c, v in res.items() if v is not None]
        rows.sort(key=lambda r: (-r["index"], r["zone"]))
        return rows, self.missing_resource(res, day)

    def opportunity_ranking(self, tech: str, day: date) -> tuple[list[dict], list[str]]:
        res, sat = self.resource(tech, day), self.saturation_map(tech)
        rows = [{"zone": c, "name": self.zones[c].name, "tech": tech, "resource_index": v,
                 "saturation": sat[c], "opportunity": opportunity(v, sat[c])}
                for c, v in res.items() if v is not None]
        rows.sort(key=lambda r: (-r["opportunity"], r["zone"]))
        return rows, self.missing_resource(res, day)

    def potential_vs_installed(self, zone: str, tech: str, day: date) -> tuple[dict, list[str]]:
        res = self.resource(tech, day)
        kw = self.installed_kw(tech).get(zone, 0.0)
        density = self.kw_per_km2(tech)[zone]
        data = {"zone": zone, "name": self.zones[zone].name, "tech": tech, "resource_index": res[zone],
                "installed_kw": kw, "area_km2": self.zones[zone].area_km2, "kw_per_km2": density,
                "saturation": self.saturation_map(tech)[zone]}
        missing = [] if res[zone] is not None else [f"no resource data for {zone} on {day.isoformat()}"]
        return data, missing

    def pipeline(self, tech: str, day: date) -> tuple[list[dict], list[str]]:
        res, in_service = self.resource(tech, day), self.installed_kw(tech)
        rows = [{"zone": c, "name": self.zones[c].name, "tech": tech, "planned_kw": kw, "planned_n": n,
                 "in_service_kw": in_service.get(c, 0.0), "resource_index": res.get(c)}
                for c, (kw, n) in self.planned(tech).items() if c in self.zones]
        rows.sort(key=lambda r: (-r["planned_kw"], r["zone"]))
        missing = self.missing_resource(res, day)
        if tech == "hydro":
            missing.append("the Generalitat data has no planned hydro projects")
        return rows, missing

    def timeseries(self, zone: str, tech: str, start: date, end: date) -> tuple[list[dict], list[str]]:
        points: dict[date, dict] = {}
        if tech == "hydro":
            days = {d for s in self._hydro_series().get(zone, {}).values() for d in s if start <= d <= end}
            for d in sorted(days):
                idx = self._hydro_zone_index(zone, d)
                if idx is not None:
                    points[d] = {"day": d.isoformat(), "index": idx}
        else:
            query = self.s.query(WeatherDaily).filter(
                WeatherDaily.zone_code == zone, WeatherDaily.kind == "forecast",
                WeatherDaily.day >= start, WeatherDaily.day <= end).order_by(WeatherDaily.day)
            for r in query:
                idx = solar_index(r.solar_kwh_m2) if tech == "solar" else r.wind_cf
                if idx is not None:
                    points[r.day] = {"day": r.day.isoformat(), "index": idx}
        expected = [start + timedelta(days=i) for i in range((end - start).days + 1)]
        absent = [d for d in expected if d not in points]
        missing = [f"no data for {len(absent)} of {len(expected)} days between {start} and {end}"] if absent else []
        return [points[d] for d in sorted(points)], missing

    def summary(self, day: date) -> tuple[dict, list[str]]:
        missing: list[str] = []
        techs = {}
        for tech in TECHS:
            rows, gaps = self.opportunity_ranking(tech, day)
            missing += [f"{tech}: {g}" for g in gaps]
            sat = self.saturation_map(tech)
            crowded = max(sat, key=lambda c: (sat[c], c)) if any(sat.values()) else None
            techs[tech] = {
                "best_opportunity": rows[0] if rows else None,
                "most_saturated": {"zone": crowded, "name": self.zones[crowded].name,
                                   "saturation": sat[crowded]} if crowded else None,
                "installed_kw_total": sum(self.installed_kw(tech).values()),
            }
        return {"date": day.isoformat(), "technologies": techs}, missing
