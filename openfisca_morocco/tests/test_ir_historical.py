"""Historical IR parameters: effective dates, bases and the pre-2007 gate."""

import pytest
from openfisca_core.simulation_builder import SimulationBuilder

from openfisca_morocco import CountryTaxBenefitSystem

SYSTEM = CountryTaxBenefitSystem()


def _params(year):
    return SYSTEM.parameters(f"{year}-01-01").impot_revenu


def _simulate(year, gross, dependents=0, cotisations=0):
    situation = {
        "persons": {
            "Salarie": {
                "salaire_brut_global": {year: gross},
                "cotisations_sociales_obligatoires": {year: cotisations},
                "nombre_personnes_a_charge": {year: dependents},
            }
        },
        "households": {"Menage": {"adults": ["Salarie"]}},
    }
    return SimulationBuilder().build_from_dict(SYSTEM, situation)


def test_2009_statutory_family_and_forfait_rate_effective_dates():
    """Regression guard pinning 2009 statutory family and forfait dates already on main."""
    # LF n° 40-08 pour 2009 (BO n° 5695 bis, p. 1695) raised the family tax
    # credit to 360 DH (cap 2 160 DH = 6 dependents) and the flat professional
    # expense rate to 20 % effective 2009-01-01.
    params = _params(2009)
    assert params.deduction_charges_famille.montant_par_personne == 360
    assert params.deduction_charges_famille.nombre_maximum_personnes == 6
    assert params.frais_professionnels.taux_2010_2022 == pytest.approx(0.20)


def test_2010_scale_and_deductions():
    params = _params(2010)
    assert params.bareme.thresholds == [0, 30_000, 50_000, 60_000, 80_000, 180_000]
    assert params.bareme.rates == [0, 0.10, 0.20, 0.30, 0.34, 0.38]
    assert params.frais_professionnels.taux_2010_2022 == pytest.approx(0.20)
    assert params.frais_professionnels.plafond == pytest.approx(30_000)
    assert params.deduction_charges_famille.montant_par_personne == 360
    assert params.deduction_charges_famille.nombre_maximum_personnes == 6


def test_2023_professional_expense_switch():
    params = _params(2023).frais_professionnels
    assert params.taux_basse_remuneration == pytest.approx(0.35)
    assert params.taux_haute_remuneration == pytest.approx(0.25)
    assert params.seuil_taux_basse_remuneration == pytest.approx(78_000)
    assert params.plafond == pytest.approx(35_000)


def test_2025_scale_and_family_amounts():
    params = _params(2025)
    assert params.bareme.thresholds == [0, 40_000, 60_000, 80_000, 100_000, 180_000]
    assert params.bareme.rates == [0, 0.10, 0.20, 0.30, 0.34, 0.37]
    assert params.deduction_charges_famille.montant_par_personne == 500
    assert _params(2026).deduction_charges_famille.montant_par_personne == 600


def test_2027_lf60_26_schedules_deductions_and_forfait():
    """LF n° 60-26 (BO n° 7568 bis) schedules, forfait and family deduction."""
    # Art. 247-XXXXVII (2027–2030 transitional) and art. 73-I modified (2031),
    # both from 2027-01-01 / 2031-01-01 per art. 7-IV-13°; art. 59-I-A and 74-I
    # per art. 7-IV-11° and 14°.
    expected = {
        2027: (
            [0, 60_000, 80_000, 100_000, 180_000],
            [0, 0.10, 0.20, 0.34, 0.37],
            [0, 5_000, 6_666.67, 8_333.33, 15_000],
        ),
        2028: (
            [0, 60_000, 100_000, 200_000],
            [0, 0.10, 0.25, 0.37],
            [0, 5_000, 8_333.33, 16_666.67],
        ),
        2029: (
            [0, 60_000, 130_000, 200_000],
            [0, 0.10, 0.20, 0.35],
            [0, 5_000, 10_833.33, 16_666.67],
        ),
        2030: (
            [0, 60_000, 150_000, 200_000],
            [0, 0.10, 0.20, 0.30],
            [0, 5_000, 12_500, 16_666.67],
        ),
        2031: (
            [0, 60_000, 150_000, 500_000],
            [0, 0.10, 0.20, 0.30],
            [0, 5_000, 12_500, 41_666.67],
        ),
    }
    for year, (thresholds, rates, monthly_thresholds) in expected.items():
        params = _params(year)
        assert params.bareme.thresholds == thresholds
        assert params.bareme.rates == rates
        assert params.bareme_mensuel.thresholds == monthly_thresholds
        assert params.bareme_mensuel.rates == rates
        assert params.frais_professionnels.taux_basse_remuneration == pytest.approx(
            0.45
        )
        assert params.frais_professionnels.taux_haute_remuneration == pytest.approx(
            0.45
        )
        assert params.frais_professionnels.plafond == pytest.approx(35_000)
        assert params.deduction_charges_famille.montant_par_personne == 700
        assert params.deduction_charges_famille.nombre_maximum_personnes == 6

    # The 2026 rules are unchanged.
    params_2026 = _params(2026)
    assert params_2026.bareme.thresholds == [
        0,
        40_000,
        60_000,
        80_000,
        100_000,
        180_000,
    ]
    assert params_2026.bareme.rates == [0, 0.10, 0.20, 0.30, 0.34, 0.37]
    assert params_2026.frais_professionnels.taux_basse_remuneration == pytest.approx(
        0.35
    )
    assert params_2026.frais_professionnels.taux_haute_remuneration == pytest.approx(
        0.25
    )
    assert params_2026.deduction_charges_famille.montant_par_personne == 600


def test_forfait_base_is_gross_before_social_contributions():
    # Art. 59-I applies the rate to gross taxable pay; social contributions are
    # deducted separately (art. 59-II).
    simulation = _simulate(2018, 120_000, cotisations=6_000)
    assert float(simulation.calculate("frais_professionnels", "2018")[0]) == 24_000
    assert float(simulation.calculate("salaire_net_imposable", "2018")[0]) == 90_000
    assert float(simulation.calculate("impot_sur_le_revenu", "2018")[0]) == 13_400

    simulation = _simulate(2025, 120_000, cotisations=5_937.60)
    assert float(simulation.calculate("frais_professionnels", "2025")[0]) == 30_000
    assert float(simulation.calculate("salaire_net_imposable", "2025")[0]) == (
        pytest.approx(84_062.40)
    )
    assert float(simulation.calculate("impot_sur_le_revenu", "2025")[0]) == (
        pytest.approx(7_218.72)
    )


def test_2010_salary_runs_with_supplied_contributions():
    simulation = _simulate(2010, 60_000)
    assert float(simulation.calculate("frais_professionnels", "2010")[0]) == 12_000
    assert float(simulation.calculate("impot_sur_le_revenu", "2010")[0]) == 1_800


def test_2007_and_2008_scale_deductions_and_ir():
    for year in (2007, 2008):
        params = _params(year)
        assert params.bareme.thresholds == [0, 24_000, 30_000, 45_000, 60_000, 120_000]
        assert params.bareme.rates == [0, 0.15, 0.25, 0.35, 0.40, 0.42]
        assert params.frais_professionnels.taux_2010_2022 == pytest.approx(0.17)
        assert params.frais_professionnels.plafond == pytest.approx(24_000)
        assert params.deduction_charges_famille.montant_par_personne == 180
        assert params.deduction_charges_famille.nombre_maximum_personnes == 6

    # 2007 salary 200,000 DH, 7 dependents (capped at 6 -> 1,080 DH):
    # frais_pro = min(200k * 17% = 34k, 24k) = 24,000 -> net = 176,000
    # IR brut = 0 + 6k*15% (900) + 15k*25% (3,750) + 15k*35% (5,250)
    #         + 60k*40% (24,000) + 56k*42% (23,520) = 57,420
    # IR net = 57,420 - 1,080 = 56,340
    sim = _simulate(2007, 200_000, dependents=7)
    assert float(sim.calculate("frais_professionnels", "2007")[0]) == pytest.approx(
        24_000
    )
    assert float(
        sim.calculate("deduction_charges_famille", "2007")[0]
    ) == pytest.approx(1_080)
    assert float(sim.calculate("ir_brut", "2007")[0]) == pytest.approx(57_420)
    assert float(sim.calculate("impot_sur_le_revenu", "2007")[0]) == pytest.approx(
        56_340
    )


def test_2009_scale_deductions_and_ir():
    params = _params(2009)
    assert params.bareme.thresholds == [0, 28_000, 40_000, 50_000, 60_000, 150_000]
    assert params.bareme.rates == [0, 0.12, 0.24, 0.34, 0.38, 0.40]
    assert params.frais_professionnels.taux_2010_2022 == pytest.approx(0.20)
    assert params.frais_professionnels.plafond == pytest.approx(28_000)
    assert params.deduction_charges_famille.montant_par_personne == 360
    assert params.deduction_charges_famille.nombre_maximum_personnes == 6

    # 2009 salary 200,000 DH, 2 dependents (720 DH):
    # frais_pro = min(200k * 20% = 40k, 28k) = 28,000 -> net = 172,000
    # IR brut = 0 + 12k*12% (1,440) + 10k*24% (2,400) + 10k*34% (3,400)
    #         + 90k*38% (34,200) + 22k*40% (8,800) = 50,240
    # IR net = 50,240 - 720 = 49,520
    sim = _simulate(2009, 200_000, dependents=2)
    assert float(sim.calculate("frais_professionnels", "2009")[0]) == pytest.approx(
        28_000
    )
    assert float(
        sim.calculate("deduction_charges_famille", "2009")[0]
    ) == pytest.approx(720)
    assert float(sim.calculate("ir_brut", "2009")[0]) == pytest.approx(50_240)
    assert float(sim.calculate("impot_sur_le_revenu", "2009")[0]) == pytest.approx(
        49_520
    )


def test_ir_before_2007_raises():
    simulation = _simulate(2006, 100_000)
    with pytest.raises(ValueError, match="2007"):
        simulation.calculate("frais_professionnels", "2006")
    with pytest.raises(ValueError, match="2007"):
        simulation.calculate("impot_sur_le_revenu", "2006")
