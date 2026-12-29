"""IR family charges (CGI art. 74-II): spouse, children, ages, income ceiling."""

import pytest
from openfisca_core.simulations import SimulationBuilder

from openfisca_morocco import CountryTaxBenefitSystem

SYSTEM = CountryTaxBenefitSystem()


def _simulate_household(adults, children, inputs=None):
    persons = {}
    for name in adults + children:
        specs = (inputs or {}).get(name, {})
        birth = specs.get("birth")
        entry = {}
        for key, value in specs.items():
            if key == "birth":
                entry["birth"] = {"ETERNITY": value}
            else:
                entry[key] = {2025: value}
        if birth is None and name.startswith("child"):
            entry["birth"] = {"ETERNITY": "2015-01-01"}
        persons[name] = entry
    household = {"adults": adults, "children": children}
    return SimulationBuilder().build_from_dict(
        SYSTEM,
        {"persons": persons, "households": {"menage": household}},
    )


def _child_inputs(birth="2015-01-01", **flags):
    return {"birth": birth, **flags}


def test_defaults_without_declarations_are_zero():
    simulation = SimulationBuilder().build_from_dict(
        SYSTEM,
        {
            "persons": {"contribuable": {}},
            "households": {"menage": {"adults": ["contribuable"]}},
        },
    )
    assert simulation.calculate("nombre_personnes_a_charge", "2025")[0] == 0
    assert simulation.calculate("deduction_charges_famille", "2025")[0] == 0


def test_declared_spouse_adds_one_dependent():
    simulation = SimulationBuilder().build_from_dict(
        SYSTEM,
        {
            "persons": {"contribuable": {"conjoint_a_charge": {"2025": True}}},
            "households": {"menage": {"adults": ["contribuable"]}},
        },
    )
    assert simulation.calculate("nombre_personnes_a_charge", "2025")[0] == 1
    assert simulation.calculate("deduction_charges_famille", "2025")[
        0
    ] == pytest.approx(500)


@pytest.mark.parametrize(
    ("birth", "studies", "expected"),
    [
        ("2004-01-01", False, True),  # 21 on 1 January 2025
        ("2003-01-01", False, False),  # 22 without studies
        ("2000-01-01", True, True),  # 25 in studies
        ("1999-01-01", True, False),  # 26 in studies
    ],
)
def test_child_age_limit_21_or_25_in_studies(birth, studies, expected):
    simulation = _simulate_household(
        ["parent"],
        ["child1"],
        {"child1": _child_inputs(birth, enfant_poursuit_etudes=studies)},
    )
    assert bool(simulation.calculate("enfant_a_charge_ir", "2025")[1]) is expected
    assert simulation.calculate("nombre_personnes_a_charge", "2025")[0] == int(expected)
    assert simulation.calculate("deduction_charges_famille", "2025")[0] == (
        500 if expected else 0
    )


def test_disability_waives_age_but_not_income_ceiling():
    simulation = _simulate_household(
        ["parent"],
        ["child1"],
        {"child1": _child_inputs("1990-01-01", enfant_handicape_ir=True)},
    )
    assert bool(simulation.calculate("enfant_a_charge_ir", "2025")[1]) is True
    assert simulation.calculate("nombre_personnes_a_charge", "2025")[0] == 1

    simulation = _simulate_household(
        ["parent"],
        ["child1"],
        {
            "child1": _child_inputs(
                "1990-01-01",
                enfant_handicape_ir=True,
                revenu_professionnel_net=40_001,
            )
        },
    )
    assert bool(simulation.calculate("enfant_a_charge_ir", "2025")[1]) is False
    assert simulation.calculate("nombre_personnes_a_charge", "2025")[0] == 0


def test_child_income_ceiling_follows_the_exempt_bracket():
    simulation = _simulate_household(
        ["parent"],
        ["child1"],
        {"child1": _child_inputs(revenu_professionnel_net=40_000)},
    )
    assert bool(simulation.calculate("enfant_a_charge_ir", "2025")[1]) is True

    simulation = _simulate_household(
        ["parent"],
        ["child1"],
        {"child1": _child_inputs(revenu_professionnel_net=40_001)},
    )
    assert bool(simulation.calculate("enfant_a_charge_ir", "2025")[1]) is False

    situation = {
        "persons": {
            "parent": {},
            "child1": {
                "birth": {"ETERNITY": "2015-01-01"},
                "revenu_professionnel_net": {2027: 60_000},
            },
        },
        "households": {"menage": {"adults": ["parent"], "children": ["child1"]}},
    }
    simulation = SimulationBuilder().build_from_dict(SYSTEM, situation)
    assert bool(simulation.calculate("enfant_a_charge_ir", "2027")[1]) is True

    situation["persons"]["child1"]["revenu_professionnel_net"] = {2027: 60_001}
    simulation = SimulationBuilder().build_from_dict(SYSTEM, situation)
    assert bool(simulation.calculate("enfant_a_charge_ir", "2027")[1]) is False


def test_more_than_six_children_are_capped_at_six():
    children = [f"child{i}" for i in range(7)]
    simulation = _simulate_household(["parent"], children)
    assert simulation.calculate("nombre_enfants_a_charge_ir", "2025")[0] == 7
    assert simulation.calculate("nombre_personnes_a_charge", "2025")[0] == 7
    assert simulation.calculate("deduction_charges_famille", "2025")[
        0
    ] == pytest.approx(
        3_000  # 6 × 500 DH
    )


def test_child_in_a_child_only_household_claims_no_dependent():
    simulation = SimulationBuilder().build_from_dict(
        SYSTEM,
        {
            "persons": {"child1": {"birth": {"ETERNITY": "2015-01-01"}}},
            "households": {"menage": {"children": ["child1"]}},
        },
    )
    assert simulation.calculate("nombre_personnes_a_charge", "2025")[0] == 0
    assert bool(simulation.calculate("enfant_a_charge_ir", "2025")[0]) is True


def test_multiple_adults_each_count_the_household_children():
    simulation = _simulate_household(["adult1", "adult2"], ["child1"])
    assert list(simulation.calculate("nombre_personnes_a_charge", "2025")) == [1, 1, 0]
    assert list(simulation.calculate("deduction_charges_famille", "2025")) == [
        500,
        500,
        0,
    ]


def test_legally_taken_in_child_in_adults_role_is_counted_without_claiming():
    situation = {
        "persons": {
            "parent": {},
            "child1": {"birth": {"ETERNITY": "2015-01-01"}},
            "recueilli": {
                "birth": {"ETERNITY": "2008-01-01"},
                "enfant_legalement_recueilli": {2025: True},
            },
        },
        "households": {
            "menage": {"adults": ["parent", "recueilli"], "children": ["child1"]}
        },
    }
    simulation = SimulationBuilder().build_from_dict(SYSTEM, situation)
    assert list(simulation.calculate("enfant_a_charge_ir", "2025")) == [
        False,
        True,
        True,
    ]
    # parent counts the child and the legally taken-in child; the taken-in child
    # does not claim the other household child as a dependent.
    assert list(simulation.calculate("nombre_personnes_a_charge", "2025")) == [2, 0, 0]
    assert list(simulation.calculate("deduction_charges_famille", "2025")) == [
        1_000,
        0,
        0,
    ]


def test_legacy_input_overrides_the_computed_count():
    simulation = SimulationBuilder().build_from_dict(
        SYSTEM,
        {
            "persons": {
                "parent": {"nombre_personnes_a_charge": {"2025": 3}},
                "child1": {"birth": {"ETERNITY": "2015-01-01"}},
            },
            "households": {
                "menage": {
                    "adults": ["parent"],
                    "children": ["child1"],
                }
            },
        },
    )
    simulation.set_input("nombre_personnes_a_charge", "2025", [3, 1])
    assert simulation.calculate("nombre_personnes_a_charge", "2025")[0] == 3
    assert simulation.calculate("deduction_charges_famille", "2025")[
        0
    ] == pytest.approx(1_500)


def test_monthly_family_deduction_uses_the_computed_count():
    simulation = SimulationBuilder().build_from_dict(
        SYSTEM,
        {
            "persons": {
                "parent": {"salaire_brut_global": {"2025-01": 6_000}},
                "child1": {"birth": {"ETERNITY": "2010-01-01"}},
                "child2": {"birth": {"ETERNITY": "2012-01-01"}},
            },
            "households": {
                "menage": {"adults": ["parent"], "children": ["child1", "child2"]}
            },
        },
    )
    assert simulation.calculate("deduction_charges_famille", "2025")[
        0
    ] == pytest.approx(1_000)
    assert simulation.calculate("deduction_charges_famille_mensuelle", "2025-01")[
        0
    ] == pytest.approx(83.33, abs=0.01)


def test_family_charge_pipeline_is_vectorized_over_500_households():
    persons = {}
    households = {}
    for index in range(500):
        parent = f"parent{index}"
        child = f"child{index}"
        persons[parent] = {}
        persons[child] = {"birth": {"ETERNITY": "2015-01-01"}}
        households[f"household{index}"] = {
            "adults": [parent],
            "children": [child],
        }
    simulation = SimulationBuilder().build_from_dict(
        SYSTEM, {"persons": persons, "households": households}
    )
    counts = simulation.calculate("nombre_personnes_a_charge", "2025")
    deductions = simulation.calculate("deduction_charges_famille", "2025")
    assert counts.shape == (1000,)
    assert (counts[0::2] == 1).all()
    assert (counts[1::2] == 0).all()
    assert (deductions[0::2] == 500).all()
    assert (deductions[1::2] == 0).all()


def test_pre_2007_returns_zero_and_annual_ir_still_raises():
    simulation = _simulate_household(
        ["parent"],
        ["child1"],
        {"child1": _child_inputs("2000-01-01")},
    )
    assert list(simulation.calculate("enfant_a_charge_ir", "2006")) == [False, False]
    assert simulation.calculate("nombre_personnes_a_charge", "2006")[0] == 0
    with pytest.raises(ValueError, match="only modelled from 2007"):
        simulation.calculate("impot_sur_le_revenu", "2006")
