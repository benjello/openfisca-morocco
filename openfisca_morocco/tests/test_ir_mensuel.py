"""Monthly IR withholding (retenue à la source) — CGI arts. 73-I, 247-XXXXVII and 74."""

import pytest
from openfisca_core.simulations import SimulationBuilder

from openfisca_morocco import CountryTaxBenefitSystem

TBS = CountryTaxBenefitSystem()


def simulate(person):
    return SimulationBuilder().build_from_dict(TBS, {"persons": {"worker": person}})


def monthly(salary, dependents=0, contributions_salary=0, period="2025-01"):
    year = period[:4]
    return {
        "salaire_brut_global": {period: salary},
        "elements_exoneres": {period: 0},
        "salaire_brut": {period: contributions_salary},
        "nombre_personnes_a_charge": {year: dependents},
    }


def test_monthly_scale_2025():
    simulation = simulate(monthly(3000))
    assert simulation.calculate("frais_professionnels_mensuel", "2025-01")[
        0
    ] == pytest.approx(1050, abs=0.01)
    assert simulation.calculate("salaire_net_imposable_mensuel", "2025-01")[
        0
    ] == pytest.approx(1950, abs=0.01)
    assert simulation.calculate("ir_prelevement_source_mensuel", "2025-01")[
        0
    ] == pytest.approx(0, abs=0.01)

    simulation = simulate(monthly(6000))
    assert simulation.calculate("ir_prelevement_source_mensuel", "2025-01")[
        0
    ] == pytest.approx(56.67, abs=0.02)

    simulation = simulate(monthly(25000))
    assert simulation.calculate("ir_prelevement_source_mensuel", "2025-01")[
        0
    ] == pytest.approx(5887.50, abs=0.02)


def test_monthly_scale_2027_to_2031():
    expectations = {
        "2027-01": (5387.50, 5212.50),
        "2028-01": (4420.83, 4245.83),
        "2029-01": (3645.83, 3470.83),
        "2030-01": (3208.33, 3033.33),
        "2031-01": (2666.67, 2491.67),
    }
    for period, (gross_tax, withholding) in expectations.items():
        simulation = simulate(monthly(25000, dependents=3, period=period))
        assert simulation.calculate("frais_professionnels_mensuel", period)[
            0
        ] == pytest.approx(2916.67, abs=0.01)
        assert simulation.calculate("salaire_net_imposable_mensuel", period)[
            0
        ] == pytest.approx(22083.33, abs=0.02)
        assert simulation.calculate("ir_brut_mensuel", period)[0] == pytest.approx(
            gross_tax, abs=0.02
        )
        assert simulation.calculate("deduction_charges_famille_mensuelle", period)[
            0
        ] == pytest.approx(175, abs=0.01)
        assert simulation.calculate("ir_prelevement_source_mensuel", period)[
            0
        ] == pytest.approx(withholding, abs=0.02)


def test_monthly_family_deduction_cap_2027():
    simulation = simulate(monthly(25000, dependents=7, period="2027-01"))
    assert simulation.calculate("deduction_charges_famille_mensuelle", "2027-01")[
        0
    ] == pytest.approx(350, abs=0.01)
    assert simulation.calculate("ir_prelevement_source_mensuel", "2027-01")[
        0
    ] == pytest.approx(5037.50, abs=0.02)


def test_monthly_family_deduction_is_prorated_and_capped():
    simulation = simulate(monthly(6000, dependents=2))
    assert simulation.calculate("deduction_charges_famille_mensuelle", "2025-01")[
        0
    ] == pytest.approx(83.33, abs=0.01)
    assert simulation.calculate("ir_prelevement_source_mensuel", "2025-01")[
        0
    ] == pytest.approx(0, abs=0.01)

    simulation = simulate(monthly(25000, dependents=3))
    assert simulation.calculate("deduction_charges_famille_mensuelle", "2025-01")[
        0
    ] == pytest.approx(125, abs=0.01)
    assert simulation.calculate("ir_prelevement_source_mensuel", "2025-01")[
        0
    ] == pytest.approx(5762.50, abs=0.02)

    # Six dependents are the maximum, even when more are declared.
    simulation = simulate(monthly(25000, dependents=10))
    assert simulation.calculate("deduction_charges_famille_mensuelle", "2025-01")[
        0
    ] == pytest.approx(250, abs=0.01)
    assert simulation.calculate("ir_prelevement_source_mensuel", "2025-01")[
        0
    ] == pytest.approx(5637.50, abs=0.02)


def test_monthly_scale_2010_to_2024():
    simulation = simulate(monthly(6000, period="2016-01"))
    assert simulation.calculate("frais_professionnels_mensuel", "2016-01")[
        0
    ] == pytest.approx(1200, abs=0.01)
    assert simulation.calculate("salaire_net_imposable_mensuel", "2016-01")[
        0
    ] == pytest.approx(4800, abs=0.01)
    assert simulation.calculate("ir_prelevement_source_mensuel", "2016-01")[
        0
    ] == pytest.approx(293.33, abs=0.02)

    simulation = simulate(monthly(25000, period="2016-01"))
    assert simulation.calculate("frais_professionnels_mensuel", "2016-01")[
        0
    ] == pytest.approx(2500, abs=0.01)
    assert simulation.calculate("salaire_net_imposable_mensuel", "2016-01")[
        0
    ] == pytest.approx(22500, abs=0.01)
    assert simulation.calculate("ir_prelevement_source_mensuel", "2016-01")[
        0
    ] == pytest.approx(6516.67, abs=0.02)


def test_monthly_scale_2007_to_2008():
    simulation = simulate(monthly(6000, period="2007-01"))
    assert simulation.calculate("frais_professionnels_mensuel", "2007-01")[
        0
    ] == pytest.approx(1020, abs=0.01)
    assert simulation.calculate("salaire_net_imposable_mensuel", "2007-01")[
        0
    ] == pytest.approx(4980, abs=0.01)
    assert simulation.calculate("ir_brut_mensuel", "2007-01")[0] == pytest.approx(
        818, abs=0.02
    )
    assert simulation.calculate("ir_prelevement_source_mensuel", "2007-01")[
        0
    ] == pytest.approx(818, abs=0.02)

    # 2007 payroll: 17 % forfait, 2007 CNSS/AMO and the 2007–2008 scale.
    simulation = simulate(monthly(6000, contributions_salary=6000, period="2007-01"))
    assert simulation.calculate("cotisations_sociales_salarie", "2007-01")[
        0
    ] == pytest.approx(377.40, abs=0.02)
    assert simulation.calculate("salaire_net_imposable_mensuel", "2007-01")[
        0
    ] == pytest.approx(4602.60, abs=0.02)
    assert simulation.calculate("ir_prelevement_source_mensuel", "2007-01")[
        0
    ] == pytest.approx(685.91, abs=0.02)
    assert simulation.calculate("salaire_net_a_payer", "2007-01")[0] == pytest.approx(
        4936.69, abs=0.02
    )


def test_monthly_scale_2009_and_family_deduction():
    simulation = simulate(monthly(6000, dependents=2, period="2009-01"))
    assert simulation.calculate("frais_professionnels_mensuel", "2009-01")[
        0
    ] == pytest.approx(1200, abs=0.01)
    assert simulation.calculate("salaire_net_imposable_mensuel", "2009-01")[
        0
    ] == pytest.approx(4800, abs=0.01)
    assert simulation.calculate("ir_brut_mensuel", "2009-01")[0] == pytest.approx(
        535.33, abs=0.02
    )
    # 360 DH / 12 = 30 DH per dependent.
    assert simulation.calculate("deduction_charges_famille_mensuelle", "2009-01")[
        0
    ] == pytest.approx(60, abs=0.01)
    assert simulation.calculate("ir_prelevement_source_mensuel", "2009-01")[
        0
    ] == pytest.approx(475.33, abs=0.02)


def test_monthly_scale_year_boundaries():
    # 2008 still uses the 2007–2008 scale; 2009-01 switches to the 2009 scale.
    simulation = simulate(monthly(6000, period="2008-12"))
    assert simulation.calculate("ir_prelevement_source_mensuel", "2008-12")[
        0
    ] == pytest.approx(818, abs=0.02)
    simulation = simulate(monthly(6000, period="2009-12"))
    assert simulation.calculate("ir_prelevement_source_mensuel", "2009-12")[
        0
    ] == pytest.approx(535.33, abs=0.02)
    simulation = simulate(monthly(6000, period="2010-01"))
    assert simulation.calculate("ir_prelevement_source_mensuel", "2010-01")[
        0
    ] == pytest.approx(293.33, abs=0.02)


def test_monthly_2007_family_deduction_and_forfait_caps():
    # 2007–2008: 180 DH/year per dependent = 15 DH/month.
    simulation = simulate(monthly(6000, dependents=2, period="2007-01"))
    assert simulation.calculate("deduction_charges_famille_mensuelle", "2007-01")[
        0
    ] == pytest.approx(30, abs=0.01)
    assert simulation.calculate("ir_prelevement_source_mensuel", "2007-01")[
        0
    ] == pytest.approx(788, abs=0.02)

    # 2007 cap: 17 % * 15 000 = 2 550, capped at 24 000 / 12 = 2 000.
    simulation = simulate(monthly(15000, period="2007-01"))
    assert simulation.calculate("frais_professionnels_mensuel", "2007-01")[
        0
    ] == pytest.approx(2000, abs=0.01)
    assert simulation.calculate("ir_prelevement_source_mensuel", "2007-01")[
        0
    ] == pytest.approx(4085, abs=0.01)

    # 2009 cap: 20 % * 15 000 = 3 000, capped at 28 000 / 12 = 2 333.33.
    simulation = simulate(monthly(15000, period="2009-01"))
    assert simulation.calculate("frais_professionnels_mensuel", "2009-01")[
        0
    ] == pytest.approx(2333.33, abs=0.01)
    assert simulation.calculate("ir_prelevement_source_mensuel", "2009-01")[
        0
    ] == pytest.approx(3520, abs=0.01)


def test_monthly_scale_2014_01():
    simulation = simulate(monthly(6000, dependents=2, period="2014-01"))
    assert simulation.calculate("frais_professionnels_mensuel", "2014-01")[
        0
    ] == pytest.approx(1200, abs=0.01)
    assert simulation.calculate("salaire_net_imposable_mensuel", "2014-01")[
        0
    ] == pytest.approx(4800, abs=0.01)
    assert simulation.calculate("ir_prelevement_source_mensuel", "2014-01")[
        0
    ] == pytest.approx(233.33, abs=0.02)


def test_monthly_withholding_at_2015_12_and_2016_01_boundary():
    simulation = simulate(monthly(6000, contributions_salary=6000, period="2015-12"))
    assert simulation.calculate("cotisations_sociales_salarie", "2015-12")[
        0
    ] == pytest.approx(388.80, abs=0.02)
    assert simulation.calculate("salaire_net_imposable_mensuel", "2015-12")[
        0
    ] == pytest.approx(4411.20, abs=0.02)
    assert simulation.calculate("ir_prelevement_source_mensuel", "2015-12")[
        0
    ] == pytest.approx(215.57, abs=0.02)
    assert simulation.calculate("salaire_net_a_payer", "2015-12")[0] == pytest.approx(
        5395.63, abs=0.03
    )

    simulation = simulate(monthly(6000, contributions_salary=6000, period="2016-01"))
    assert simulation.calculate("cotisations_sociales_salarie", "2016-01")[
        0
    ] == pytest.approx(404.40, abs=0.02)
    assert simulation.calculate("salaire_net_imposable_mensuel", "2016-01")[
        0
    ] == pytest.approx(4395.60, abs=0.02)
    assert simulation.calculate("ir_prelevement_source_mensuel", "2016-01")[
        0
    ] == pytest.approx(212.45, abs=0.02)
    assert simulation.calculate("salaire_net_a_payer", "2016-01")[0] == pytest.approx(
        5383.15, abs=0.03
    )


def test_monthly_expense_switch_and_scale_boundary():
    # 2025: above 6,500 DH the forfait switches from 35 % to 25 %; at
    # 6,666.67 DH the net taxable pay is exactly 5,000 DH.
    simulation = simulate(monthly(6666.67))
    assert simulation.calculate("frais_professionnels_mensuel", "2025-01")[
        0
    ] == pytest.approx(1666.67, abs=0.01)
    assert simulation.calculate("salaire_net_imposable_mensuel", "2025-01")[
        0
    ] == pytest.approx(5000, abs=0.01)
    assert simulation.calculate("ir_brut_mensuel", "2025-01")[0] == pytest.approx(
        166.67, abs=0.02
    )

    # 2023: the annual 78,000 DH switch is prorated to 6,500 DH.
    simulation = simulate(monthly(6500, period="2023-01"))
    assert simulation.calculate("frais_professionnels_mensuel", "2023-01")[
        0
    ] == pytest.approx(2275, abs=0.01)
    simulation = simulate(monthly(6500.01, period="2023-01"))
    assert simulation.calculate("frais_professionnels_mensuel", "2023-01")[
        0
    ] == pytest.approx(1625.00, abs=0.02)


def test_monthly_contributions_and_net_pay():
    person = monthly(25000, contributions_salary=25000)
    simulation = simulate(person)

    assert simulation.calculate("cotisations_sociales_salarie", "2025-01")[
        0
    ] == pytest.approx(833.80, abs=0.02)
    assert simulation.calculate("salaire_net_imposable_mensuel", "2025-01")[
        0
    ] == pytest.approx(21249.53, abs=0.02)
    assert simulation.calculate("ir_prelevement_source_mensuel", "2025-01")[
        0
    ] == pytest.approx(5579.00, abs=0.02)
    assert simulation.calculate("salaire_net_a_payer", "2025-01")[0] == pytest.approx(
        18587.20, abs=0.02
    )


def test_annual_salary_input_is_divided_before_monthly_withholding():
    simulation = simulate(
        {
            "salaire_brut_global": {"2025": 120000},
            "nombre_personnes_a_charge": {"2025": 0},
        }
    )

    assert simulation.calculate("salaire_brut_global", "2025-01")[0] == 10000
    assert simulation.calculate("salaire_net_imposable_mensuel", "2025-01")[
        0
    ] == pytest.approx(7500, abs=0.02)
    assert simulation.calculate("ir_prelevement_source_mensuel", "2025-01")[
        0
    ] == pytest.approx(750, abs=0.02)


def test_monthly_withholding_before_2007_raises():
    simulation = simulate(monthly(6000, period="2006-12"))
    with pytest.raises(ValueError, match="only modelled from 2007"):
        simulation.calculate("ir_prelevement_source_mensuel", "2006-12")


def test_monthly_withholding_does_not_change_the_annual_tax():
    person = monthly(10000)
    person["salaire_brut_global"] = {
        f"2025-{month:02d}": 10000 for month in range(1, 13)
    }
    simulation = simulate(person)

    simulation.calculate("ir_prelevement_source_mensuel", "2025-01")

    assert simulation.calculate("impot_sur_le_revenu", "2025")[0] == pytest.approx(
        9000, abs=0.02
    )
    # With constant pay, the twelve monthly withholdings reconcile with the
    # annual tax because every base is prorated linearly.
    assert simulation.calculate_add("ir_prelevement_source_mensuel", "2025")[
        0
    ] == pytest.approx(9000, abs=0.02)


def test_monthly_withholding_reconciles_with_annual_tax_2027_to_2031():
    expected_annual = {2027: 3000, 2028: 2500, 2029: 2500, 2030: 2500, 2031: 2500}
    for year, expected in expected_annual.items():
        person = monthly(10000, period=f"{year}-01")
        person["salaire_brut_global"] = {
            f"{year}-{month:02d}": 10000 for month in range(1, 13)
        }
        simulation = simulate(person)
        annual_tax = simulation.calculate("impot_sur_le_revenu", str(year))[0]
        withheld = simulation.calculate_add("ir_prelevement_source_mensuel", str(year))[
            0
        ]
        assert annual_tax == pytest.approx(expected, abs=0.02)
        assert withheld == pytest.approx(annual_tax, abs=0.05)


def test_annual_reconciliation_outputs_for_constant_salary_2026():
    person = monthly(10000, period="2026-01")
    person["salaire_brut_global"] = {
        f"2026-{month:02d}": 10000 for month in range(1, 13)
    }
    simulation = simulate(person)
    assert simulation.calculate("impot_sur_le_revenu", "2026")[0] == pytest.approx(
        9000, abs=0.02
    )
    assert simulation.calculate("impot_revenu_annuel_avant_retenues", "2026")[
        0
    ] == pytest.approx(9000, abs=0.02)
    assert simulation.calculate("ir_prelevement_source_annuel", "2026")[
        0
    ] == pytest.approx(9000, abs=0.05)
    assert simulation.calculate("total_retenues_ir_imputables", "2026")[
        0
    ] == pytest.approx(9000, abs=0.05)
    assert simulation.calculate("credit_retenues_ir", "2026")[0] == pytest.approx(
        9000, abs=0.05
    )
    assert simulation.calculate("remboursement_retenues_ir", "2026")[0] == 0
    assert simulation.calculate("solde_ir_annuel_apres_retenues", "2026")[
        0
    ] == pytest.approx(0, abs=0.02)


def test_annual_reconciliation_refunds_single_month_excess_2026():
    person = monthly(25000, period="2026-01")
    simulation = simulate(person)
    assert simulation.calculate("impot_sur_le_revenu", "2026")[0] == 0
    assert simulation.calculate("impot_revenu_annuel_avant_retenues", "2026")[0] == 0
    assert simulation.calculate("ir_prelevement_source_annuel", "2026")[
        0
    ] == pytest.approx(5887.50, abs=0.05)
    assert simulation.calculate("credit_retenues_ir", "2026")[0] == 0
    assert simulation.calculate("remboursement_retenues_ir", "2026")[
        0
    ] == pytest.approx(5887.50, abs=0.05)
    assert simulation.calculate("solde_ir_annuel_apres_retenues", "2026")[0] == 0


def test_annual_reconciliation_before_2007_raises():
    simulation = simulate(monthly(6000, period="2006-12"))
    with pytest.raises(ValueError, match="only modelled from 2007"):
        simulation.calculate("ir_prelevement_source_annuel", "2006")
