"""Annual IR reconciliation of source withholdings (CGI art. 241 bis-I).

The historical `impot_sur_le_revenu` formula is unchanged. The reconciliation
outputs sum the twelve monthly salary withholdings and the non-liberatory
rental withholding, credit them up to the annual tax, and refund the excess.
The complementary cotisation minimale is not refundable and liberatory
withholdings are excluded.
"""

import pytest
from openfisca_core.simulation_builder import SimulationBuilder

from openfisca_morocco import CountryTaxBenefitSystem

SYSTEM = CountryTaxBenefitSystem()

OUTPUTS = (
    "impot_revenu_annuel_avant_retenues",
    "ir_prelevement_source_annuel",
    "retenue_fonciere_imputable",
    "total_retenues_ir_imputables",
    "credit_retenues_ir",
    "remboursement_retenues_ir",
    "solde_ir_annuel_apres_retenues",
)


def _simulate(inputs, year):
    situation = {
        "persons": {
            "worker": {
                key: {year: value} for key, value in inputs.items() if key != "salary"
            }
        },
        "households": {"menage": {"adults": ["worker"]}},
    }
    if "salary" in inputs:
        situation["persons"]["worker"]["salaire_brut_global"] = inputs["salary"]
    return SimulationBuilder().build_from_dict(SYSTEM, situation)


def _constant_salary(year, amount=10_000):
    return {f"{year}-{month:02d}": amount for month in range(1, 13)}


def _values(simulation, period, variables=OUTPUTS):
    return {
        variable: simulation.calculate(variable, period)[0] for variable in variables
    }


def test_constant_salary_reconciles_with_zero_refund():
    simulation = _simulate({"salary": _constant_salary(2025)}, 2025)
    values = _values(simulation, "2025")
    assert values["impot_revenu_annuel_avant_retenues"] == pytest.approx(
        9_000, abs=0.02
    )
    assert values["ir_prelevement_source_annuel"] == pytest.approx(9_000, abs=0.02)
    assert values["total_retenues_ir_imputables"] == pytest.approx(9_000, abs=0.02)
    assert values["credit_retenues_ir"] == pytest.approx(9_000, abs=0.02)
    assert values["remboursement_retenues_ir"] == pytest.approx(0, abs=0.02)
    assert values["solde_ir_annuel_apres_retenues"] == pytest.approx(0, abs=0.02)
    assert simulation.calculate("impot_sur_le_revenu", "2025")[0] == pytest.approx(
        9_000, abs=0.02
    )


def test_constant_salary_reconciles_2026_to_2031():
    expectations = {
        2026: 9_000,
        2027: 3_000,
        2028: 2_500,
        2029: 2_500,
        2030: 2_500,
        2031: 2_500,
    }
    for year, annual_tax in expectations.items():
        simulation = _simulate({"salary": _constant_salary(year)}, year)
        values = _values(simulation, str(year))
        assert values["impot_revenu_annuel_avant_retenues"] == pytest.approx(
            annual_tax, abs=0.02
        )
        assert values["ir_prelevement_source_annuel"] == pytest.approx(
            annual_tax, abs=0.05
        )
        assert values["credit_retenues_ir"] == pytest.approx(annual_tax, abs=0.05)
        assert values["remboursement_retenues_ir"] == 0
        assert values["solde_ir_annuel_apres_retenues"] == pytest.approx(0, abs=0.05)


def test_variable_salary_excess_withholding_is_refunded():
    simulation = _simulate(
        {"salary": {"2026-01": 25_000}},
        2026,
    )
    values = _values(simulation, "2026")
    assert values["impot_revenu_annuel_avant_retenues"] == 0
    assert values["ir_prelevement_source_annuel"] == pytest.approx(5_887.50, abs=0.02)
    assert values["total_retenues_ir_imputables"] == pytest.approx(5_887.50, abs=0.02)
    assert values["credit_retenues_ir"] == 0
    assert values["remboursement_retenues_ir"] == pytest.approx(5_887.50, abs=0.02)
    assert values["solde_ir_annuel_apres_retenues"] == 0
    assert simulation.calculate("impot_sur_le_revenu", "2026")[0] == 0


def test_salary_withholding_is_credited_up_to_the_annual_tax():
    # January pay is high, the rest of the year is nil: the annual tax is
    # 3,250 DH while the single monthly withholding is 5,887.50 DH.
    simulation = SimulationBuilder().build_from_dict(
        SYSTEM,
        {
            "persons": {
                "worker": {
                    "salaire_brut_global": {"2026-01": 25_000},
                    "revenu_professionnel_net": {2026: 50_000},
                }
            },
            "households": {"menage": {"adults": ["worker"]}},
        },
    )
    assert simulation.calculate("ir_prelevement_source_annuel", "2026")[
        0
    ] == pytest.approx(5_887.50, abs=0.02)
    assert simulation.calculate("impot_revenu_annuel_avant_retenues", "2026")[
        0
    ] == pytest.approx(3_250, abs=0.02)
    assert simulation.calculate("credit_retenues_ir", "2026")[0] == pytest.approx(
        3_250, abs=0.02
    )
    assert simulation.calculate("remboursement_retenues_ir", "2026")[
        0
    ] == pytest.approx(2_637.50, abs=0.02)
    assert simulation.calculate("solde_ir_annuel_apres_retenues", "2026")[
        0
    ] == pytest.approx(0, abs=0.02)


@pytest.mark.parametrize(
    ("year", "gross", "expected_withholding", "expected_refund"),
    [
        (2026, 40_000, 0, 0),
        (2026, 40_001, 4_000.10, 4_000.10),
        (2026, 42_000, 4_200, 4_200),
        (2027, 60_000, 0, 0),
        (2027, 60_001, 6_000.10, 6_000.10),
        (2027, 100_000, 10_000, 10_000),
    ],
)
def test_rental_withholding_exemption_thresholds_and_refund(
    year, gross, expected_withholding, expected_refund
):
    simulation = _simulate({"revenus_fonciers_bruts": gross}, year)
    values = _values(simulation, str(year))
    assert values["impot_revenu_annuel_avant_retenues"] == 0
    assert values["retenue_fonciere_imputable"] == pytest.approx(
        expected_withholding, abs=0.02
    )
    assert values["total_retenues_ir_imputables"] == pytest.approx(
        expected_withholding, abs=0.02
    )
    assert values["credit_retenues_ir"] == 0
    assert values["remboursement_retenues_ir"] == pytest.approx(
        expected_refund, abs=0.02
    )
    assert values["solde_ir_annuel_apres_retenues"] == 0


def test_rental_withholding_at_the_120000_switch_is_partially_credited():
    simulation = _simulate({"revenus_fonciers_bruts": 120_000}, 2026)
    values = _values(simulation, "2026")
    assert values["impot_revenu_annuel_avant_retenues"] == pytest.approx(
        4_400, abs=0.02
    )
    assert values["retenue_fonciere_imputable"] == pytest.approx(18_000, abs=0.02)
    assert values["credit_retenues_ir"] == pytest.approx(4_400, abs=0.02)
    assert values["remboursement_retenues_ir"] == pytest.approx(13_600, abs=0.02)
    assert values["solde_ir_annuel_apres_retenues"] == 0
    assert simulation.calculate("impot_sur_le_revenu", "2026")[0] == 0


def test_rental_2027_at_the_120000_switch():
    simulation = _simulate({"revenus_fonciers_bruts": 120_000}, 2027)
    values = _values(simulation, "2027")
    assert values["impot_revenu_annuel_avant_retenues"] == pytest.approx(
        1_200, abs=0.02
    )
    assert values["retenue_fonciere_imputable"] == pytest.approx(18_000, abs=0.02)
    assert values["credit_retenues_ir"] == pytest.approx(1_200, abs=0.02)
    assert values["remboursement_retenues_ir"] == pytest.approx(16_800, abs=0.02)
    assert values["solde_ir_annuel_apres_retenues"] == 0


def test_rental_withholding_is_credited_against_tax_on_other_income():
    simulation = _simulate(
        {"revenu_professionnel_net": 100_000, "revenus_fonciers_bruts": 100_000},
        2026,
    )
    values = _values(simulation, "2026")
    assert values["impot_revenu_annuel_avant_retenues"] == pytest.approx(
        32_400, abs=0.02
    )
    assert values["retenue_fonciere_imputable"] == pytest.approx(10_000, abs=0.02)
    assert values["total_retenues_ir_imputables"] == pytest.approx(10_000, abs=0.02)
    assert values["credit_retenues_ir"] == pytest.approx(10_000, abs=0.02)
    assert values["remboursement_retenues_ir"] == 0
    assert values["solde_ir_annuel_apres_retenues"] == pytest.approx(22_400, abs=0.02)
    assert simulation.calculate("impot_sur_le_revenu", "2026")[0] == pytest.approx(
        22_400, abs=0.02
    )


def test_liberatory_rental_option_excludes_the_withholding_from_the_credit():
    simulation = _simulate(
        {"revenus_fonciers_bruts": 42_000, "option_foncier_liberatoire": True},
        2026,
    )
    values = _values(simulation, "2026")
    assert simulation.calculate("retenue_fonciere", "2026")[0] == pytest.approx(
        4_200, abs=0.02
    )
    assert values["retenue_fonciere_imputable"] == 0
    assert values["total_retenues_ir_imputables"] == 0
    assert values["credit_retenues_ir"] == 0
    assert values["remboursement_retenues_ir"] == 0
    assert values["solde_ir_annuel_apres_retenues"] == 0
    assert simulation.calculate("impot_foncier_liberatoire", "2026")[
        0
    ] == pytest.approx(8_400, abs=0.02)

    simulation = _simulate(
        {
            "revenu_professionnel_net": 100_000,
            "revenus_fonciers_bruts": 42_000,
            "option_foncier_liberatoire": True,
        },
        2026,
    )
    values = _values(simulation, "2026")
    assert values["impot_revenu_annuel_avant_retenues"] == pytest.approx(
        12_000, abs=0.02
    )
    assert values["total_retenues_ir_imputables"] == 0
    assert values["remboursement_retenues_ir"] == 0
    assert values["solde_ir_annuel_apres_retenues"] == pytest.approx(12_000, abs=0.02)
    assert simulation.calculate("impot_sur_le_revenu", "2026")[0] == pytest.approx(
        12_000, abs=0.02
    )


def test_cotisation_minimale_complement_is_not_credited_or_refunded():
    simulation = _simulate(
        {
            "revenu_professionnel_net": 50_000,
            "chiffre_affaires_professionnel": 2_000_000,
        },
        2026,
    )
    values = _values(simulation, "2026")
    assert simulation.calculate("ir_brut", "2026")[0] == pytest.approx(1_000, abs=0.02)
    assert simulation.calculate("complement_cotisation_minimale_ir", "2026")[
        0
    ] == pytest.approx(4_000, abs=0.02)
    # The annual tax before withholdings excludes the complement; the
    # complement stays due in the final balance and is not a credit.
    assert values["impot_revenu_annuel_avant_retenues"] == pytest.approx(
        1_000, abs=0.02
    )
    assert values["credit_retenues_ir"] == 0
    assert values["remboursement_retenues_ir"] == 0
    assert values["solde_ir_annuel_apres_retenues"] == pytest.approx(5_000, abs=0.02)
    assert simulation.calculate("impot_sur_le_revenu", "2026")[0] == pytest.approx(
        5_000, abs=0.02
    )


def test_cotisation_minimale_complement_survives_a_salary_refund():
    simulation = SimulationBuilder().build_from_dict(
        SYSTEM,
        {
            "persons": {
                "worker": {
                    "revenu_professionnel_net": {2026: 50_000},
                    "chiffre_affaires_professionnel": {2026: 2_000_000},
                    "salaire_brut_global": {"2026-01": 25_000},
                }
            },
            "households": {"menage": {"adults": ["worker"]}},
        },
    )
    values = _values(simulation, "2026")
    assert values["impot_revenu_annuel_avant_retenues"] == pytest.approx(
        3_250, abs=0.02
    )
    assert values["ir_prelevement_source_annuel"] == pytest.approx(5_887.50, abs=0.02)
    assert values["credit_retenues_ir"] == pytest.approx(3_250, abs=0.02)
    assert values["remboursement_retenues_ir"] == pytest.approx(2_637.50, abs=0.02)
    complement = simulation.calculate("complement_cotisation_minimale_ir", "2026")[0]
    assert complement == pytest.approx(2_547.17, abs=0.02)
    assert values["solde_ir_annuel_apres_retenues"] == pytest.approx(
        complement, abs=0.02
    )
    # The historical formula still adds the complement and does not impute
    # monthly salary withholdings.
    assert simulation.calculate("impot_sur_le_revenu", "2026")[0] == pytest.approx(
        3_250 + complement, abs=0.03
    )


@pytest.mark.parametrize("year", (2025, 2026, 2027))
def test_zero_inputs_produce_zero_reconciliation(year):
    simulation = _simulate({}, year)
    for output in OUTPUTS:
        assert simulation.calculate(output, str(year))[0] == 0


@pytest.mark.parametrize(
    "variable",
    (
        "impot_revenu_annuel_avant_retenues",
        "ir_prelevement_source_annuel",
        "total_retenues_ir_imputables",
        "credit_retenues_ir",
        "remboursement_retenues_ir",
        "solde_ir_annuel_apres_retenues",
    ),
)
def test_pre_2007_reconciliation_raises(variable):
    simulation = _simulate({}, 2006)
    with pytest.raises(ValueError, match="only modelled from 2007"):
        simulation.calculate(variable, "2006")


def test_rental_withholding_refund_in_2025():
    simulation = _simulate({"revenus_fonciers_bruts": 42_000}, 2025)
    assert simulation.calculate("retenue_fonciere_imputable", "2025")[0] == (
        pytest.approx(4_200)
    )
    assert simulation.calculate("total_retenues_ir_imputables", "2025")[0] == (
        pytest.approx(4_200)
    )
    assert simulation.calculate("remboursement_retenues_ir", "2025")[0] == (
        pytest.approx(4_200)
    )

    simulation = _simulate({"revenus_fonciers_bruts": 0}, 2025)
    assert simulation.calculate("remboursement_retenues_ir", "2025")[0] == 0


def test_multi_person_household_keeps_per_person_reconciliation():
    situation = {
        "persons": {
            "salaried": {
                "salaire_brut_global": _constant_salary(2026),
            },
            "landlord": {
                "revenus_fonciers_bruts": {2026: 42_000},
            },
        },
        "households": {"menage": {"adults": ["salaried", "landlord"]}},
    }
    simulation = SimulationBuilder().build_from_dict(SYSTEM, situation)
    assert list(simulation.calculate("remboursement_retenues_ir", "2026")) == (
        pytest.approx([0, 4_200], abs=0.02)
    )
    assert list(simulation.calculate("credit_retenues_ir", "2026")) == pytest.approx(
        [9_000, 0], abs=0.02
    )
    assert list(simulation.calculate("solde_ir_annuel_apres_retenues", "2026")) == (
        pytest.approx([0, 0], abs=0.02)
    )


def test_500_person_reconciliation_population_is_vectorized():
    persons = {}
    households = {}
    for index in range(500):
        name = f"person{index}"
        if index % 2 == 0:
            persons[name] = {"revenus_fonciers_bruts": {2026: 42_000}}
        else:
            persons[name] = {"salaire_brut_global": _constant_salary(2026)}
        households[f"menage{index}"] = {"adults": [name]}
    simulation = SimulationBuilder().build_from_dict(
        SYSTEM, {"persons": persons, "households": households}
    )
    refunds = simulation.calculate("remboursement_retenues_ir", "2026")
    credits = simulation.calculate("credit_retenues_ir", "2026")
    balances = simulation.calculate("solde_ir_annuel_apres_retenues", "2026")
    assert refunds.shape == (500,)
    assert (abs(refunds[0::2] - 4_200) < 0.02).all()
    assert (refunds[1::2] == 0).all()
    assert (credits[0::2] == 0).all()
    assert (abs(credits[1::2] - 9_000) < 0.02).all()
    assert (balances == 0).all()
