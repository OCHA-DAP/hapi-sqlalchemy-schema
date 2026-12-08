import pytest
from sqlalchemy import select

from hapi_schema.db_population import DBPopulation
from hapi_schema.db_refugees import DBRefugees
from hapi_schema.db_returnees import DBReturnees
from hapi_schema.db_views_as_tables import (
    DBPopulationVAT,
    DBRefugeesVAT,
    DBReturneesVAT,
)
from hapi_schema.utils import hdm
from hapi_schema.utils.enums import Gender, PopulationGroup
from hapi_schema.utils.hdm import HDM_ENABLED, hdm_terms
from hapi_schema.utils.hdm_mapping import (
    GENDER_MAP,
    POPULATION_GROUP_MAP,
    translate_row,
    translate_rows,
)

hdm_only = pytest.mark.skipif(not HDM_ENABLED, reason="HDM_REGISTRY_PATH not set")


@hdm_only
def test_enums_match_registry():
    assert [e.value for e in Gender] == hdm_terms("sex")
    assert [e.value for e in PopulationGroup] == hdm_terms("population-group")


@hdm_only
def test_mapped_terms_exist_in_registry():
    sex = set(hdm_terms("sex"))
    groups = set(hdm_terms("population-group"))
    assert {m.term for m in GENDER_MAP.values() if m.term} <= sex
    assert {m.term for m in POPULATION_GROUP_MAP.values() if m.term} <= groups


@hdm_only
@pytest.mark.parametrize(
    "table,has_stateless",
    [
        (DBPopulation, False),
        (DBPopulationVAT, False),
        (DBRefugees, True),
        (DBRefugeesVAT, True),
        (DBReturnees, True),
        (DBReturneesVAT, True),
    ],
)
def test_new_columns(table, has_stateless):
    columns = table.__table__.columns.keys()
    assert "unit_of_measurement" in columns
    assert ("statelessness" in columns) == has_stateless


def test_no_new_columns_by_default():
    if HDM_ENABLED:
        pytest.skip("HDM mode")
    assert "unit_of_measurement" not in DBPopulation.__table__.columns.keys()


@hdm_only
def test_sample_rows_loaded(session):
    genders = set(session.scalars(select(DBPopulation.gender)))
    assert genders <= set(hdm_terms("sex"))
    assert "F" in {g.value for g in genders}


def test_translate_rows_fills_statelessness():
    translated, _ = translate_rows([{"gender": "f", "population_group": "REF"}])
    assert translated[0]["statelessness"] == "UNSPECIFIED"
    assert translate_row({"gender": "f"}) == {"gender": "F"}


def test_translate_rows_counts_rejects():
    rows = [
        {"gender": "f", "population_group": "REF"},
        {"gender": "all", "population_group": "REF"},
        {"gender": "all", "population_group": "all"},
        {"gender": "m", "population_group": "STA"},
        {"gender": "q", "population_group": "REF"},
    ]
    translated, rejects = translate_rows(rows)
    assert translated == [
        {"gender": "F", "population_group": "REFUGEE", "statelessness": "UNSPECIFIED"}
    ]
    assert rejects == {
        ("gender", "all", "no HDM term"): 2,
        ("population_group", "all", "no HDM term"): 1,
        ("population_group", "STA", "no HDM term"): 1,
        ("gender", "q", "unknown HAPI code"): 1,
    }


@hdm_only
def test_registry_is_at_pinned_commit():
    hdm.check_registry_pinned()


@hdm_only
def test_unpinned_registry_raises(monkeypatch):
    monkeypatch.setattr(hdm, "HDM_PINNED_SHA", "0" * 40)
    with pytest.raises(RuntimeError, match="expected"):
        hdm.check_registry_pinned()
