"""Mapping of HAPI enum values to Humanitarian Data Model (HDM) vocabulary terms.

Registry commit 951dd7050cdac6edf6f4bd852d2c899eea7d061d (OCHA-DAP/humanitarian-data-model).
Each entry is (HDM term or None, match type, note). A term of None means no HDM
term exists or the right one is undecided. Match types:
exact | close (HDM term is narrower or wider) | parent | child | none | undecided
"""

from collections import Counter
from typing import Iterable, NamedTuple, Optional


class Mapping(NamedTuple):
    term: Optional[str]
    match: str
    note: str = ""


# sex.json (agreed): F, M, U, O, Z
GENDER_MAP: dict[str, Mapping] = {
    "f": Mapping("F", "exact"),
    "m": Mapping("M", "exact"),
    "u": Mapping("U", "exact"),
    "o": Mapping("O", "exact"),
    "x": Mapping(None, "none", "Non-binary left out of sex on 2026-11-10"),
    "all": Mapping(
        None,
        "none",
        "No disaggregation: totals left out of the first version (2026-11-10)",
    ),
}

# population-group.json (proposed)
# Codes are UNHCR's `Population Type` values, passed through unchanged by
# hdx-scraper-refugees-returnees. Definitions: unhcr.org/refugee-statistics/methodology/definition
POPULATION_GROUP_MAP: dict[str, Mapping] = {
    "REF": Mapping(
        "REFUGEE",
        "exact",
        "UNHCR's refugee population also includes people in refugee-like situations (ROC)",
    ),
    "ROC": Mapping("REFUGEE_LIKE", "exact", "People in refugee-like situation"),
    "ASY": Mapping("ASYLUM_SEEKER", "exact"),
    "OIP": Mapping(
        "INTERNATIONAL_PROTECTION",
        "exact",
        "Other people in need of international protection",
    ),
    "IDP": Mapping("IDP", "exact"),
    "IOC": Mapping(
        "IDP",
        "parent",
        "People in IDP-like situation; UNHCR counts them inside IDPs",
    ),
    "OOC": Mapping(
        "OTHER_OF_CONCERN",
        "exact",
        "Other groups or persons of concern, on humanitarian or other special grounds",
    ),
    "HST": Mapping(
        "HOST_COMMUNITY_FAMILY",
        "close",
        "Child of RESIDENT_HOST. UNHCR's host community is the community hosting refugees or IDPs",
    ),
    "RET": Mapping(
        "REFUGEE_RETURNEE",
        "exact",
        "Returned refugees (returned during the calendar year). A parent next to RETURNEE_ABROAD per the 2026-12-01 decision",
    ),
    "RDP": Mapping("IDP_RETURNEE", "exact", "Returned IDPs"),
    "STA": Mapping(
        None,
        "undecided",
        "Population Type STA. Statelessness is now its own list. Maps to STATELESS_NON_DISPLACED if UNHCR confirms it only covers non-displaced stateless people (HDXDSYS-3041). Rows have origin code STA, so the scraper skips them today",
    ),
    "RST": Mapping(
        None,
        "none",
        "Resettled refugees: a solutions flow, no HDM population-group term",
    ),
    "NAT": Mapping(
        None,
        "none",
        "Naturalized refugees: a solutions flow, no HDM population-group term",
    ),
    "RRI": Mapping(None, "undecided", "Not defined on UNHCR's pages"),
    "all": Mapping(None, "none", "A total: HDM has no total term"),
}

# statelessness.json (proposed): STATELESS, NOT_STATELESS, UNSPECIFIED
# Default for rows whose source doesn't record statelessness (HDXDSYS-3041, 2026-12-08;
# pending governance confirmation). NOT_STATELESS only when the source says so.
STATELESSNESS_DEFAULT = "UNSPECIFIED"

# unit-of-measurement.json (proposed): HAPI has no column, every row counts people
UNIT_OF_MEASUREMENT_DEFAULT = "INDIVIDUALS"


def translate_row(row: dict) -> Optional[dict]:
    """Translate a HAPI row to HDM codes, or None if a code has no HDM term."""
    new = dict(row)
    if "gender" in row:
        term = GENDER_MAP[row["gender"]].term
        if term is None:
            return None
        new["gender"] = term
    if "population_group" in row:
        term = POPULATION_GROUP_MAP[row["population_group"]].term
        if term is None:
            return None
        new["population_group"] = term
        new["statelessness"] = STATELESSNESS_DEFAULT
    return new


def translate_rows(rows: Iterable[dict]) -> tuple[list[dict], Counter]:
    """Translate rows to HDM codes and count the rows that cannot be.

    Rejects are keyed by (column, HAPI code, reason). Reasons: "no HDM term"
    (mapping has no term), "unknown HAPI code" (code not in the mapping) and
    "not in registry" (mapped term missing from the registry vocabulary,
    checked only when HDM_REGISTRY_PATH is set).
    """
    from hapi_schema.utils.hdm import HDM_ENABLED, hdm_terms

    columns = {
        "gender": (GENDER_MAP, "sex"),
        "population_group": (POPULATION_GROUP_MAP, "population-group"),
    }
    registry = (
        {c: set(hdm_terms(v)) for c, (_, v) in columns.items()} if HDM_ENABLED else {}
    )
    translated: list[dict] = []
    rejects: Counter = Counter()
    for row in rows:
        new = dict(row)
        ok = True
        for column, (mapping, _) in columns.items():
            if column not in row:
                continue
            entry = mapping.get(row[column])
            if entry is None:
                rejects[(column, row[column], "unknown HAPI code")] += 1
                ok = False
            elif entry.term is None:
                rejects[(column, row[column], "no HDM term")] += 1
                ok = False
            elif registry and entry.term not in registry[column]:
                rejects[(column, row[column], "not in registry")] += 1
                ok = False
            else:
                new[column] = entry.term
                if column == "population_group":
                    new["statelessness"] = STATELESSNESS_DEFAULT
        if ok:
            translated.append(new)
    return translated, rejects
