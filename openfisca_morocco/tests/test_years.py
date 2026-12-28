"""Every variable with a formula computes for every survey or typical-case year.

Template from the socle (public-policy-guides/core, docs/conventions/tests-modeles.md, decision Q62 a of
26/12/2026), after openfisca-senegal 0.29.17. Depends on openfisca-core only.

Why: a parameter that dies out (null value from a date on) breaks every formula that is not split by
regime; a single typical-case year never sees it.
"""

import pytest
from openfisca_core.simulation_builder import SimulationBuilder

from openfisca_morocco import CountryTaxBenefitSystem

# 1. Survey years (ENNVM 2007, ENCDM 2014, ENNVM 2022-23) and typical-case years of the guide and the
#    lab (2024 to 2026), plus the LF n° 60-26 horizon (2027 to 2031).
YEARS = [
    "2007",
    "2014",
    "2022",
    "2024",
    "2025",
    "2026",
    "2027",
    "2028",
    "2029",
    "2030",
    "2031",
]

# 2. Variables whose input comes from another package: none.
OUTSIDE_MODEL: set[str] = set()

# 2 bis. Known gaps, as a ratchet: {cause: (defect or gap, {year: variables that fail})}. The test fails on a
#    new error AND on a gap that disappears (then remove it here). Each entry is a debt of the model.
KNOWN_GAPS: dict[str, tuple[str, dict[str, list[str]]]] = {
    # Aucune lacune connue : la fiscalité locale antérieure à 2008 (#255) est
    # modélisée à partir des textes abrogés par la loi n° 47-06.
}
# 3. One mode: the model has no net-to-gross inversion.
MODES = {"direct": {}}

# 4. Monthly gross wage of the first person, and the person-level case that changes the scale
#    (agricultural sector: SMAG instead of SMIG). Both are monthly inputs, set on January.
INCOMES = {"direct": {"salaire_brut": 10_000.0}}
PERSON_CASES = {
    "non_agricultural": {"secteur_agricole": False},
    "agricultural": {"secteur_agricole": True},
}


def _situation(mode: str, year: str, case: dict) -> dict:
    """Couple with one child, and a company to which the first adult belongs."""
    person = {
        name: {f"{year}-01": value} for name, value in {**INCOMES[mode], **case}.items()
    }
    return {
        "persons": {
            "a": person,
            "b": {},
            "c": {"birth": {"ETERNITY": f"{int(year) - 5}-01-01"}},
        },
        "households": {"h": {"adults": ["a", "b"], "children": ["c"]}},
        "companies": {"e": {"membres": ["a"]}},
    }


@pytest.mark.parametrize("case", sorted(PERSON_CASES))
@pytest.mark.parametrize("year", YEARS)
@pytest.mark.parametrize("mode", sorted(MODES))
def test_every_formula_computes(mode, year, case):
    tbs = CountryTaxBenefitSystem(**MODES[mode])
    simulation = SimulationBuilder().build_from_entities(
        tbs, _situation(mode, year, PERSON_CASES[case])
    )
    errors = {}
    for name, variable in sorted(tbs.variables.items()):
        if not variable.formulas or name in OUTSIDE_MODEL:
            continue
        period = (
            year if variable.definition_period in ("year", "eternity") else f"{year}-01"
        )
        try:
            simulation.calculate(name, period)
        except Exception as error:  # noqa: BLE001 - every failure is reported, none stops the scan
            errors[name] = f"{type(error).__name__}: {error}"[:200]
    expected = {
        name for _, by_year in KNOWN_GAPS.values() for name in by_year.get(year, ())
    }
    new = {name: message for name, message in errors.items() if name not in expected}
    closed = sorted(expected - set(errors))
    assert not new, f"new errors: {new}"
    assert not closed, f"gaps closed, remove them from KNOWN_GAPS: {closed}"
