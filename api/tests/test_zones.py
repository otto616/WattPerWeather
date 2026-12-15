from app.data.zones import RIVER_POINTS, ZONES, normalize_name, zone_code_for


def test_there_are_43_counties_including_llucanes():
    assert len(ZONES) == 43
    assert len({z.code for z in ZONES}) == 43
    assert zone_code_for("Lluçanès") == "llucanes"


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


def test_init_db_adds_zones_missing_from_an_existing_database(session):
    from app.db.models import Zone
    from app.db.session import init_db
    session.query(Zone).filter_by(code="llucanes").delete()
    session.commit()
    init_db(session)
    assert session.query(Zone).filter_by(code="llucanes").count() == 1
    assert session.query(Zone).count() == 43
