"""Reference list of the 43 counties (comarques) of Catalonia.

Built by scripts/build_counties.py from the official boundaries dataset.
"""

from __future__ import annotations

import json
import unicodedata
from functools import lru_cache
from pathlib import Path

from sqlalchemy.orm import Session

from wpw.core.db import upsert
from wpw.core.models import County

DATA_FILE = Path(__file__).parent / "data" / "counties.json"

# Names that some datasets spell differently from the official boundaries.
ALIASES = {"val d'aran": "39", "vall d'aran": "39", "aran": "39"}


@lru_cache
def load_counties() -> list[dict]:
    return json.loads(DATA_FILE.read_text(encoding="utf-8"))


def normalise_name(name: str) -> str:
    text = unicodedata.normalize("NFKD", name.strip().lower().replace("’", "'"))
    return "".join(c for c in text if not unicodedata.combining(c))


@lru_cache
def name_to_code() -> dict[str, str]:
    mapping = {normalise_name(c["name"]): c["code"] for c in load_counties()}
    mapping.update({normalise_name(k): v for k, v in ALIASES.items()})
    return mapping


def code_for(name: str | None, code: str | None = None) -> str | None:
    """Resolve a county from its INE/official code or, failing that, its name."""
    valid = {c["code"] for c in load_counties()}
    if code and code.zfill(2) in valid:
        return code.zfill(2)
    if name:
        return name_to_code().get(normalise_name(name))
    return None


def seed_counties(session: Session) -> int:
    rows = [{k: c[k] for k in ("code", "name", "capital", "area_km2", "lat", "lon")} for c in load_counties()]
    return upsert(session, County, rows, ["code"])
