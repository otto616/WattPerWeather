from app.data.zones import RIVER_POINTS, ZONES, normalize_name, zone_code_for


def test_there_are_42_counties():
    assert len(ZONES) == 42
    assert len({z.code for z in ZONES}) == 42


def test_aran_aliases_resolve_to_the_same_zone():
    assert zone_code_for("Vall d'Aran") == zone_code_for("Aran") == "val-d-aran"


def test_names_are_matched_ignoring_case_accents_and_spaces():
    assert zone_code_for("  baix EBRE ") == "baix-ebre"
    assert zone_code_for("Vallès Occidental") == zone_code_for("valles occidental")


def test_unknown_county_returns_none():
    assert zone_code_for("inventada") is None


def test_every_river_point_belongs_to_an_existing_zone():
    codes = {z.code for z in ZONES}
    assert RIVER_POINTS
    assert all(p.zone_code in codes for p in RIVER_POINTS)


def test_normalize_name_makes_a_slug():
    assert normalize_name("Pla d'Urgell") == "pla-d-urgell"
