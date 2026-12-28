"""Boundaries and API paths for the IS / cotisation minimale module."""

import pytest
from openfisca_core.simulation_builder import SimulationBuilder

from openfisca_morocco import CountryTaxBenefitSystem

SYSTEM = CountryTaxBenefitSystem()


def _company(year=2026, **inputs):
    situation = {
        "persons": {"Gerant": {}},
        "companies": {
            "Societe": {
                "membres": ["Gerant"],
                **{
                    name: value if isinstance(value, dict) else {year: value}
                    for name, value in inputs.items()
                },
            }
        },
    }
    return SimulationBuilder().build_from_dict(SYSTEM, situation)


def test_threshold_is_inclusive_at_100_million():
    below = _company(benefice_fiscal=99_000_000, chiffre_affaires_annuel=1_000_000)
    at = _company(benefice_fiscal=100_000_000, chiffre_affaires_annuel=1_000_000)
    assert below.calculate("taux_is_applique", "2026")[0] == pytest.approx(0.20)
    assert at.calculate("taux_is_applique", "2026")[0] == pytest.approx(0.35)


def test_three_year_condition_applies_below_the_threshold():
    simulation = _company(
        benefice_fiscal=99_000_000,
        chiffre_affaires_annuel=1_000_000,
        benefice_sous_seuil_trois_ans=False,
    )
    assert simulation.calculate("taux_is_applique", "2026")[0] == pytest.approx(0.35)


def test_35_percent_exclusion_returns_to_20_percent():
    simulation = _company(
        benefice_fiscal=100_000_000,
        chiffre_affaires_annuel=1_000_000,
        exclusion_taux_35=True,
    )
    assert simulation.calculate("taux_is_applique", "2026")[0] == pytest.approx(0.20)


def test_credit_above_tax_floors_net_payable_at_zero():
    simulation = _company(
        benefice_fiscal=500_000,
        chiffre_affaires_annuel=2_000_000,
        credit_impot=200_000,
    )
    assert simulation.calculate("is_net_a_payer", "2026")[0] == 0


def test_reduced_rate_turnover_is_clipped_to_total_turnover():
    simulation = _company(
        benefice_fiscal=0,
        chiffre_affaires_annuel=10_000_000,
        chiffre_affaires_produits_taux_reduit=20_000_000,
    )
    # 10,000,000 * 0.15 % = 15,000, above the 3,000 floor.
    assert simulation.calculate("cotisation_minimale", "2026")[0] == pytest.approx(
        15_000
    )


def test_negative_turnover_does_not_reduce_the_minimum():
    simulation = _company(
        benefice_fiscal=0,
        chiffre_affaires_annuel=-1_000_000,
        produits_accessoires_financiers=-500_000,
    )
    assert simulation.calculate("base_cotisation_minimale", "2026")[0] == 0
    assert simulation.calculate("cotisation_minimale", "2026")[0] == 3_000


def test_rates_are_vectorized_across_companies():
    situation = {
        "persons": {"Gerant1": {}, "Gerant2": {}},
        "companies": {
            "Pme": {
                "membres": ["Gerant1"],
                "benefice_fiscal": {2026: 500_000},
                "chiffre_affaires_annuel": {2026: 2_000_000},
            },
            "Banque": {
                "membres": ["Gerant2"],
                "benefice_fiscal": {2026: 50_000_000},
                "chiffre_affaires_annuel": {2026: 100_000_000},
                "est_etablissement_financier": {2026: True},
            },
        },
    }
    simulation = SimulationBuilder().build_from_dict(SYSTEM, situation)
    assert list(simulation.calculate("taux_is_applique", "2026")) == pytest.approx(
        [0.20, 0.40]
    )
    assert list(simulation.calculate("is_theorique", "2026")) == pytest.approx(
        [100_000, 20_000_000]
    )


def test_is_before_2007_raises():
    simulation = _company(
        year=2006,
        benefice_fiscal=500_000,
        chiffre_affaires_annuel=2_000_000,
    )
    with pytest.raises(ValueError):
        simulation.calculate("is_theorique", "2006")


@pytest.mark.parametrize(
    ("date", "normal", "financier"),
    [
        ("2007-01-01", 0.35, 0.396),
        ("2008-01-01", 0.30, 0.37),
        ("2010-01-01", 0.30, 0.37),
        ("2011-01-01", 0.30, 0.37),
        ("2013-01-01", 0.30, 0.37),
        ("2016-01-01", 0.20, 0.37),
        ("2018-01-01", 0.20, 0.37),
        ("2019-01-01", 0.175, 0.37),
        ("2020-01-01", 0.20, 0.37),
        ("2022-01-01", 0.20, 0.37),
        ("2023-01-01", 0.20, 0.3775),
        ("2026-01-01", 0.20, 0.40),
    ],
)
def test_is_parameter_history(date, normal, financier):
    params = SYSTEM.parameters(date).impot_societes.taux
    assert params.taux_normal == pytest.approx(normal)
    assert params.taux_financier == pytest.approx(financier)


def test_is_historical_reduced_rate_parameters():
    params_2011 = SYSTEM.parameters("2011-01-01").impot_societes.taux
    assert params_2011.taux_reduit_chiffre_affaires_3m == pytest.approx(0.15)
    assert params_2011.seuil_chiffre_affaires_taux_reduit == pytest.approx(3_000_000)
    params_2013 = SYSTEM.parameters("2013-01-01").impot_societes.taux
    assert params_2013.taux_reduit_benefice_300k == pytest.approx(0.10)
    assert params_2013.seuil_tranche_1 == pytest.approx(300_000)
    params_2016 = SYSTEM.parameters("2016-01-01").impot_societes.taux
    assert params_2016.seuil_tranche_2 == pytest.approx(1_000_000)
    assert params_2016.seuil_tranche_3 == pytest.approx(5_000_000)
    assert params_2016.taux_normal_tranche_3 == pytest.approx(0.30)
    assert params_2016.taux_tranche_4 == pytest.approx(0.31)
    params_2018 = SYSTEM.parameters("2018-01-01").impot_societes.taux
    assert params_2018.taux_normal_tranche_3 == pytest.approx(0.31)


@pytest.mark.parametrize(
    ("year", "benefice", "ca", "expected_rate"),
    [
        # 2007–2010: flat rates.
        (2007, 1_000_000, 1_000_000, 0.35),
        (2007, 150_000_000, 1_000_000, 0.35),
        (2008, 1_000_000, 1_000_000, 0.30),
        (2010, 150_000_000, 1_000_000, 0.30),
        # 2011–2012: 15 % if CA <= 3M HT, else 30 %.
        (2011, 1_000_000, 2_000_000, 0.15),
        (2011, 1_000_000, 3_000_000, 0.15),
        (2011, 1_000_000, 3_000_001, 0.30),
        (2012, 1_000_000, 2_000_000, 0.15),
        (2012, 1_000_000, 3_000_000, 0.15),
        (2012, 1_000_000, 5_000_000, 0.30),
        # 2013–2015: 10 % if bénéfice <= 300k, else 30 %.
        (2013, 300_000, 1_000_000, 0.10),
        (2013, 300_001, 1_000_000, 0.30),
        (2014, 200_000, 1_000_000, 0.10),
        (2015, 400_000, 1_000_000, 0.30),
        # 2016–2017: proportional four-bracket table.
        (2016, 300_000, 1_000_000, 0.10),
        (2016, 500_000, 1_000_000, 0.20),
        (2016, 2_000_000, 1_000_000, 0.30),
        (2016, 5_000_000, 1_000_000, 0.30),
        (2016, 5_000_001, 1_000_000, 0.31),
        (2017, 6_000_000, 1_000_000, 0.31),
        # 2022: proportional 10/20/31 table.
        (2022, 300_000, 1_000_000, 0.10),
        (2022, 500_000, 1_000_000, 0.20),
        (2022, 2_000_000, 1_000_000, 0.31),
        (2022, 150_000_000, 1_000_000, 0.31),
    ],
)
def test_is_historical_schedule(year, benefice, ca, expected_rate):
    simulation = _company(
        year=year,
        benefice_fiscal=benefice,
        chiffre_affaires_annuel=ca,
    )
    assert simulation.calculate("taux_is_applique", str(year))[0] == pytest.approx(
        expected_rate, abs=1e-4
    )
    assert simulation.calculate("is_theorique", str(year))[0] == pytest.approx(
        benefice * expected_rate, rel=1e-5
    )


@pytest.mark.parametrize(
    ("year", "benefice", "expected_tax"),
    [
        # 2018: 10 % <=300k, 20 % 300k–1M, 31 % >1M (progressive).
        (2018, 200_000, 20_000),
        (2018, 500_000, 70_000),
        (2018, 2_000_000, 480_000),
        # 2019: middle tranche 17.5 %.
        (2019, 2_000_000, 462_500),
        # 2020–2021: middle tranche 20 %.
        (2020, 2_000_000, 480_000),
        (2021, 2_000_000, 480_000),
    ],
)
def test_is_progressive_2018_to_2021(year, benefice, expected_tax):
    simulation = _company(
        year=year,
        benefice_fiscal=benefice,
        chiffre_affaires_annuel=1_000_000,
    )
    assert simulation.calculate("is_theorique", str(year))[0] == pytest.approx(
        expected_tax, rel=1e-5
    )
    assert simulation.calculate("taux_is_applique", str(year))[0] == pytest.approx(
        expected_tax / benefice, abs=1e-5
    )


def test_benefice_atteint_100m_is_false_before_2023():
    simulation = _company(
        year=2022,
        benefice_fiscal=150_000_000,
        chiffre_affaires_annuel=1_000_000_000,
    )
    assert not simulation.calculate("benefice_atteint_100m", "2022")[0]


@pytest.mark.parametrize(
    ("year", "expected_rate"),
    [
        (2007, 0.396),
        (2008, 0.37),
        (2014, 0.37),
        (2022, 0.37),
    ],
)
def test_financial_rate_history(year, expected_rate):
    simulation = _company(
        year=year,
        benefice_fiscal=200_000,
        chiffre_affaires_annuel=100_000_000,
        est_etablissement_financier=True,
    )
    assert simulation.calculate("taux_is_applique", str(year))[0] == pytest.approx(
        expected_rate
    )


@pytest.mark.parametrize(
    ("date", "normal", "reduced", "minimum"),
    [
        ("2007-01-01", 0.005, 0.0025, 1500.0),
        ("2013-01-01", 0.005, 0.0025, 1500.0),
        ("2014-01-01", 0.005, 0.0025, 3000.0),
        ("2019-01-01", 0.0075, 0.0025, 3000.0),
        ("2020-01-01", 0.005, 0.0025, 3000.0),
        ("2022-01-01", 0.005, 0.0025, 3000.0),
        ("2023-01-01", 0.0025, 0.0015, 3000.0),
        ("2026-01-01", 0.0025, 0.0015, 3000.0),
    ],
)
def test_cm_parameter_history(date, normal, reduced, minimum):
    params = SYSTEM.parameters(date).impot_societes.cotisation_minimale
    assert params.taux_normal == pytest.approx(normal)
    assert params.taux_produits_reduits == pytest.approx(reduced)
    assert params.minimum_societe == pytest.approx(minimum)
    if date >= "2020-01-01" and date < "2023-01-01":
        assert params.taux_majore == pytest.approx(0.006)
    if date >= "2022-01-01" and date < "2023-01-01":
        assert params.taux_reduit_resultat_positif == pytest.approx(0.004)


def test_cm_historical_rates_and_minimums():
    # 2007: 0.50 % on 1M = 5,000 DH; floor is 1,500 DH.
    sim_2007 = _company(year=2007, benefice_fiscal=0, chiffre_affaires_annuel=1_000_000)
    assert sim_2007.calculate("cotisation_minimale", "2007")[0] == pytest.approx(5_000)
    low_2007 = _company(year=2007, benefice_fiscal=0, chiffre_affaires_annuel=100_000)
    assert low_2007.calculate("cotisation_minimale", "2007")[0] == pytest.approx(1_500)
    # 2014: minimum rises to 3,000 DH; normal rate stays 0.50 %.
    low_2014 = _company(year=2014, benefice_fiscal=0, chiffre_affaires_annuel=100_000)
    assert low_2014.calculate("cotisation_minimale", "2014")[0] == pytest.approx(3_000)
    high_2014 = _company(
        year=2014, benefice_fiscal=0, chiffre_affaires_annuel=2_000_000
    )
    assert high_2014.calculate("cotisation_minimale", "2014")[0] == pytest.approx(
        10_000
    )
    # 2019: 0.75 % on 2M = 15,000 DH.
    sim_2019 = _company(year=2019, benefice_fiscal=0, chiffre_affaires_annuel=2_000_000)
    assert sim_2019.calculate("cotisation_minimale", "2019")[0] == pytest.approx(15_000)
    # 2022: reduced products 0.25 %, normal 0.50 %.
    reduced_2022 = _company(
        year=2022,
        benefice_fiscal=0,
        chiffre_affaires_annuel=4_000_000,
        chiffre_affaires_produits_taux_reduit=2_000_000,
    )
    assert reduced_2022.calculate("cotisation_minimale", "2022")[0] == pytest.approx(
        15_000
    )
    # 2023: reduced products 0.15 %, normal 0.25 % => 2M*0.15% + 2M*0.25% = 8,000.
    reduced_2023 = _company(
        year=2023,
        benefice_fiscal=0,
        chiffre_affaires_annuel=4_000_000,
        chiffre_affaires_produits_taux_reduit=2_000_000,
    )
    assert reduced_2023.calculate("cotisation_minimale", "2023")[0] == pytest.approx(
        8_000
    )


def test_cm_modulations_2020_to_2022():
    # 2020: base 0.50 % = 10,000; malus 0.60 % = 12,000.
    base_2020 = _company(
        year=2020, benefice_fiscal=0, chiffre_affaires_annuel=2_000_000
    )
    assert base_2020.calculate("cotisation_minimale", "2020")[0] == pytest.approx(
        10_000
    )
    malus_2020 = _company(
        year=2020,
        benefice_fiscal=0,
        chiffre_affaires_annuel=2_000_000,
        resultat_courant_hors_amortissement_negatif_deux_exercices=True,
    )
    assert malus_2020.calculate("cotisation_minimale", "2020")[0] == pytest.approx(
        12_000
    )
    # 2021: positive flag has no effect; malus still applies.
    ignored_2021 = _company(
        year=2021,
        benefice_fiscal=0,
        chiffre_affaires_annuel=2_000_000,
        resultat_courant_hors_amortissement_positif=True,
    )
    assert ignored_2021.calculate("cotisation_minimale", "2021")[0] == pytest.approx(
        10_000
    )
    # 2022: positive result lowers 0.50 % to 0.40 % = 8,000; malus 0.60 % = 12,000.
    bonus_2022 = _company(
        year=2022,
        benefice_fiscal=0,
        chiffre_affaires_annuel=2_000_000,
        resultat_courant_hors_amortissement_positif=True,
    )
    assert bonus_2022.calculate("cotisation_minimale", "2022")[0] == pytest.approx(
        8_000
    )
    malus_2022 = _company(
        year=2022,
        benefice_fiscal=0,
        chiffre_affaires_annuel=2_000_000,
        resultat_courant_hors_amortissement_negatif_deux_exercices=True,
    )
    assert malus_2022.calculate("cotisation_minimale", "2022")[0] == pytest.approx(
        12_000
    )
    both_2022 = _company(
        year=2022,
        benefice_fiscal=0,
        chiffre_affaires_annuel=2_000_000,
        resultat_courant_hors_amortissement_negatif_deux_exercices=True,
        resultat_courant_hors_amortissement_positif=True,
    )
    assert both_2022.calculate("cotisation_minimale", "2022")[0] == pytest.approx(
        12_000
    )
    # 2019: 0.75 % on 2M = 15,000 DH; 2020–2022 modulation flags have no effect.
    pre_modulation = _company(
        year=2019,
        benefice_fiscal=0,
        chiffre_affaires_annuel=2_000_000,
        resultat_courant_hors_amortissement_negatif_deux_exercices=True,
        resultat_courant_hors_amortissement_positif=True,
    )
    assert pre_modulation.calculate("cotisation_minimale", "2019")[0] == pytest.approx(
        15_000
    )
    # 2023+: modulation leaves no longer apply (unified 0.25 % = 5,000).
    post_reform = _company(
        year=2023,
        benefice_fiscal=0,
        chiffre_affaires_annuel=2_000_000,
        resultat_courant_hors_amortissement_negatif_deux_exercices=True,
        resultat_courant_hors_amortissement_positif=True,
    )
    assert post_reform.calculate("cotisation_minimale", "2023")[0] == pytest.approx(
        5_000
    )


def test_historical_parameter_references_are_dated_and_anchored():
    from pathlib import Path

    import yaml

    def _refs(leaf, date):
        reference = leaf["metadata"]["reference"]
        key = next(k for k in reference if str(k) == date)
        return reference[key]

    parameters = Path(__file__).parents[1] / "parameters" / "impot_societes"
    taux = yaml.safe_load((parameters / "taux.yaml").read_text(encoding="utf-8"))
    for date, leaf in [
        ("2007-01-01", "taux_normal"),
        ("2008-01-01", "taux_normal"),
        ("2011-01-01", "taux_reduit_chiffre_affaires_3m"),
        ("2013-01-01", "taux_reduit_benefice_300k"),
        ("2016-01-01", "seuil_tranche_3"),
        ("2018-01-01", "taux_normal_tranche_3"),
        ("2019-01-01", "taux_normal"),
        ("2020-01-01", "taux_normal"),
        ("2022-01-01", "taux_normal_tranche_3"),
    ]:
        references = _refs(taux[leaf], date)
        assert any(
            ref["href"].startswith("https://www.sgg.gov.ma/")
            and "#page=" in ref["href"]
            for ref in references
        ), (date, leaf)
    cm = yaml.safe_load(
        (parameters / "cotisation_minimale.yaml").read_text(encoding="utf-8")
    )
    for date, leaf in [
        ("2007-01-01", "taux_normal"),
        ("2007-01-01", "taux_produits_reduits"),
        ("2007-01-01", "minimum_societe"),
        ("2014-01-01", "minimum_societe"),
        ("2019-01-01", "taux_normal"),
        ("2020-01-01", "taux_normal"),
        ("2020-01-01", "taux_majore"),
        ("2022-01-01", "taux_reduit_resultat_positif"),
        ("2023-01-01", "taux_normal"),
    ]:
        references = _refs(cm[leaf], date)
        assert any(
            ref["href"].startswith("https://www.sgg.gov.ma/")
            and "#page=" in ref["href"]
            for ref in references
        ), (date, leaf)


@pytest.mark.parametrize(
    ("year", "benefice", "expected_rate"),
    [
        (2023, 300_000, 0.125),
        (2024, 300_000, 0.15),
        (2025, 300_000, 0.175),
        (2026, 300_000, 0.20),
        (2023, 500_000, 0.20),
        (2024, 500_000, 0.20),
        (2025, 500_000, 0.20),
        (2026, 500_000, 0.20),
        (2023, 2_000_000, 0.2825),
        (2024, 2_000_000, 0.255),
        (2025, 2_000_000, 0.2275),
        (2026, 2_000_000, 0.20),
        (2023, 100_000_000, 0.32),
        (2024, 100_000_000, 0.33),
        (2025, 100_000_000, 0.34),
        (2026, 100_000_000, 0.35),
    ],
)
def test_is_convergence_2023_to_2026(year, benefice, expected_rate):
    simulation = _company(
        year=year,
        benefice_fiscal=benefice,
        chiffre_affaires_annuel=1_000_000,
    )
    assert simulation.calculate("taux_is_applique", str(year))[0] == pytest.approx(
        expected_rate
    )
    assert simulation.calculate("is_theorique", str(year))[0] == pytest.approx(
        benefice * expected_rate
    )


@pytest.mark.parametrize(
    ("year", "expected_rate"),
    [
        (2023, 0.3775),
        (2024, 0.385),
        (2025, 0.3925),
        (2026, 0.40),
    ],
)
def test_is_financial_convergence_2023_to_2026(year, expected_rate):
    simulation = _company(
        year=year,
        benefice_fiscal=50_000_000,
        chiffre_affaires_annuel=100_000_000,
        est_etablissement_financier=True,
    )
    assert simulation.calculate("taux_is_applique", str(year))[0] == pytest.approx(
        expected_rate
    )


def test_negative_credit_cannot_increase_the_tax():
    simulation = _company(
        benefice_fiscal=500_000,
        chiffre_affaires_annuel=2_000_000,
        credit_impot=-20_000,
    )
    assert simulation.calculate("is_net_a_payer", "2026")[0] == 100_000


def test_near_threshold_can_be_declared_below_100_million():
    # float32 storage rounds 99,999,999 to 100,000,000; the caller can
    # override the derived flag to keep the 20 % band.
    default = _company(
        benefice_fiscal=99_999_999,
        chiffre_affaires_annuel=1_000_000,
    )
    assert default.calculate("taux_is_applique", "2026")[0] == pytest.approx(0.35)
    declared = _company(
        benefice_fiscal=99_999_999,
        chiffre_affaires_annuel=1_000_000,
        benefice_atteint_100m=False,
    )
    assert declared.calculate("taux_is_applique", "2026")[0] == pytest.approx(0.20)


def test_financial_rate_takes_priority_above_100_million():
    simulation = _company(
        benefice_fiscal=150_000_000,
        chiffre_affaires_annuel=1_000_000_000,
        est_etablissement_financier=True,
    )
    assert simulation.calculate("taux_is_applique", "2026")[0] == pytest.approx(0.40)
    assert simulation.calculate("is_theorique", "2026")[0] == pytest.approx(60_000_000)


def test_exclusion_does_not_override_the_financial_rate():
    simulation = _company(
        benefice_fiscal=150_000_000,
        chiffre_affaires_annuel=1_000_000_000,
        est_etablissement_financier=True,
        exclusion_taux_35=True,
    )
    assert simulation.calculate("taux_is_applique", "2026")[0] == pytest.approx(0.40)


def test_cotisation_minimale_can_exceed_a_positive_is():
    simulation = _company(
        benefice_fiscal=1_000_000,
        chiffre_affaires_annuel=1_000_000_000,
    )
    assert simulation.calculate("is_theorique", "2026")[0] == pytest.approx(200_000)
    assert simulation.calculate("cotisation_minimale", "2026")[0] == pytest.approx(
        2_500_000
    )
    assert simulation.calculate("is_du_brut", "2026")[0] == pytest.approx(2_500_000)


def test_negative_reduced_rate_turnover_is_clipped_to_zero():
    simulation = _company(
        benefice_fiscal=0,
        chiffre_affaires_annuel=10_000_000,
        chiffre_affaires_produits_taux_reduit=-1_000_000,
    )
    assert simulation.calculate("cotisation_minimale", "2026")[0] == pytest.approx(
        25_000
    )


def test_cm_base_clamps_negative_components_separately():
    simulation = _company(
        benefice_fiscal=0,
        chiffre_affaires_annuel=-1_000_000,
        produits_accessoires_financiers=2_000_000,
    )
    assert simulation.calculate("base_cotisation_minimale", "2026")[0] == pytest.approx(
        2_000_000
    )
    assert simulation.calculate("cotisation_minimale", "2026")[0] == pytest.approx(
        5_000
    )


def test_reduced_turnover_is_clipped_to_turnover_not_to_the_cm_base():
    simulation = _company(
        benefice_fiscal=0,
        chiffre_affaires_annuel=10_000_000,
        produits_accessoires_financiers=5_000_000,
        chiffre_affaires_produits_taux_reduit=12_000_000,
    )
    # 10M at 0.15 % + 5M at 0.25 % = 15,000 + 12,500.
    assert simulation.calculate("cotisation_minimale", "2026")[0] == pytest.approx(
        27_500
    )


def test_credit_reduces_the_gross_including_the_cm():
    simulation = _company(
        benefice_fiscal=500_000,
        chiffre_affaires_annuel=1_000_000_000,
        credit_impot=1_000_000,
    )
    assert simulation.calculate("is_du_brut", "2026")[0] == pytest.approx(2_500_000)
    assert simulation.calculate("is_net_a_payer", "2026")[0] == pytest.approx(1_500_000)


def test_credit_can_reduce_the_cm_floor_to_zero():
    simulation = _company(
        benefice_fiscal=0,
        chiffre_affaires_annuel=0,
        credit_impot=3_000,
    )
    assert simulation.calculate("is_du_brut", "2026")[0] == 3_000
    assert simulation.calculate("is_net_a_payer", "2026")[0] == 0


def test_microfinance_sa_exclusion_2026_falls_back_to_general_schedule():
    below = _company(
        year=2026,
        benefice_fiscal=50_000_000,
        chiffre_affaires_annuel=100_000_000,
        est_etablissement_financier=True,
        exclusion_taux_financier_microfinance=True,
    )
    assert below.calculate("taux_is_applique", "2026")[0] == pytest.approx(0.20)
    assert below.calculate("is_theorique", "2026")[0] == pytest.approx(10_000_000)

    at_100m = _company(
        year=2026,
        benefice_fiscal=100_000_000,
        chiffre_affaires_annuel=200_000_000,
        est_etablissement_financier=True,
        exclusion_taux_financier_microfinance=True,
    )
    assert at_100m.calculate("taux_is_applique", "2026")[0] == pytest.approx(0.35)
    assert at_100m.calculate("is_theorique", "2026")[0] == pytest.approx(35_000_000)

    also_excluded_35 = _company(
        year=2026,
        benefice_fiscal=100_000_000,
        chiffre_affaires_annuel=200_000_000,
        est_etablissement_financier=True,
        exclusion_taux_financier_microfinance=True,
        exclusion_taux_35=True,
    )
    assert also_excluded_35.calculate("taux_is_applique", "2026")[0] == pytest.approx(
        0.20
    )

    crossed_prior_year = _company(
        year=2026,
        benefice_fiscal=50_000_000,
        chiffre_affaires_annuel=100_000_000,
        est_etablissement_financier=True,
        exclusion_taux_financier_microfinance=True,
        benefice_sous_seuil_trois_ans=False,
    )
    assert crossed_prior_year.calculate("taux_is_applique", "2026")[0] == pytest.approx(
        0.35
    )


@pytest.mark.parametrize(
    ("year", "expected_rate"),
    [
        (2023, 0.3775),
        (2024, 0.385),
        (2025, 0.3925),
    ],
)
def test_microfinance_exclusion_not_retroactive_before_2026(year, expected_rate):
    simulation = _company(
        year=year,
        benefice_fiscal=50_000_000,
        chiffre_affaires_annuel=100_000_000,
        est_etablissement_financier=True,
        exclusion_taux_financier_microfinance=True,
    )
    assert simulation.calculate("taux_is_applique", str(year))[0] == pytest.approx(
        expected_rate
    )


def test_microfinance_exclusion_flag_has_no_effect_on_non_financial_company():
    simulation = _company(
        year=2026,
        benefice_fiscal=150_000_000,
        chiffre_affaires_annuel=500_000_000,
        est_etablissement_financier=False,
        exclusion_taux_financier_microfinance=True,
    )
    assert simulation.calculate("taux_is_applique", "2026")[0] == pytest.approx(0.35)


def test_microfinance_exclusion_vectorized_and_parameters():
    params_2025 = SYSTEM.parameters("2025-01-01").impot_societes.taux
    params_2026 = SYSTEM.parameters("2026-01-01").impot_societes.taux
    assert params_2025.exclusion_microfinance_en_vigueur == 0
    assert params_2026.exclusion_microfinance_en_vigueur == 1
    assert params_2026.duree_exclusion_microfinance == 5

    situation = {
        "persons": {"G1": {}, "G2": {}, "G3": {}, "G4": {}},
        "companies": {
            "Banque": {
                "membres": ["G1"],
                "benefice_fiscal": {2026: 50_000_000},
                "est_etablissement_financier": {2026: True},
            },
            "MicrofinancePme": {
                "membres": ["G2"],
                "benefice_fiscal": {2026: 50_000_000},
                "est_etablissement_financier": {2026: True},
                "exclusion_taux_financier_microfinance": {2026: True},
            },
            "MicrofinanceGrande": {
                "membres": ["G3"],
                "benefice_fiscal": {2026: 120_000_000},
                "est_etablissement_financier": {2026: True},
                "exclusion_taux_financier_microfinance": {2026: True},
            },
            "Pme": {
                "membres": ["G4"],
                "benefice_fiscal": {2026: 500_000},
            },
        },
    }
    sim = SimulationBuilder().build_from_dict(SYSTEM, situation)
    assert list(sim.calculate("taux_is_applique", "2026")) == pytest.approx(
        [0.40, 0.20, 0.35, 0.20]
    )


# --- Compléments #261 : forfait, crédits, exonérations et exclusions -------


def test_parameter_history_for_new_is_cm_rules():
    taux_2007 = SYSTEM.parameters("2007-01-01").impot_societes.taux
    cm_2007 = SYSTEM.parameters("2007-01-01").impot_societes.cotisation_minimale
    assert taux_2007.taux_forfaitaire_art_16 == pytest.approx(0.08)
    assert cm_2007.duree_exoneration_debut_exploitation_mois == 36
    assert cm_2007.plafond_exoneration_depuis_constitution_mois == 60
    assert SYSTEM.parameters(
        "2026-01-01"
    ).impot_societes.taux.taux_forfaitaire_art_16 == pytest.approx(0.08)


def test_forfait_art_16_rate_excludes_cm_and_uses_contract_base():
    simulation = _company(
        benefice_fiscal=500_000,
        chiffre_affaires_annuel=1_000_000_000,
        option_imposition_forfaitaire_art_16=True,
        montant_marches_art_16_ht=10_000_000,
    )
    assert simulation.calculate("taux_is_applique", "2026")[0] == pytest.approx(0.08)
    assert simulation.calculate("is_theorique", "2026")[0] == pytest.approx(800_000)
    assert simulation.calculate("cotisation_minimale", "2026")[0] == 0
    assert simulation.calculate("is_du_brut", "2026")[0] == pytest.approx(800_000)


@pytest.mark.parametrize("year", [2007, 2018, 2022, 2026])
def test_forfait_art_16_precedes_every_is_schedule(year):
    simulation = _company(
        year=year,
        benefice_fiscal=10_000_000,
        chiffre_affaires_annuel=20_000_000,
        est_etablissement_financier=True,
        option_imposition_forfaitaire_art_16=True,
        montant_marches_art_16_ht=10_000_000,
    )
    assert simulation.calculate("taux_is_applique", str(year))[0] == pytest.approx(0.08)
    assert simulation.calculate("is_theorique", str(year))[0] == pytest.approx(800_000)


def test_forfait_without_contract_amount_yields_zero():
    simulation = _company(
        benefice_fiscal=5_000_000,
        chiffre_affaires_annuel=20_000_000,
        option_imposition_forfaitaire_art_16=True,
    )
    assert simulation.calculate("is_theorique", "2026")[0] == 0
    assert simulation.calculate("cotisation_minimale", "2026")[0] == 0
    assert simulation.calculate("is_du_brut", "2026")[0] == 0


def test_forfait_negative_contract_is_clamped_to_zero():
    simulation = _company(
        benefice_fiscal=5_000_000,
        chiffre_affaires_annuel=20_000_000,
        option_imposition_forfaitaire_art_16=True,
        montant_marches_art_16_ht=-10_000_000,
    )
    assert simulation.calculate("is_theorique", "2026")[0] == 0
    assert simulation.calculate("cotisation_minimale", "2026")[0] == 0
    assert simulation.calculate("is_du_brut", "2026")[0] == 0


def test_forfait_vectorized_with_ordinary_company():
    situation = {
        "persons": {"G1": {}, "G2": {}},
        "companies": {
            "Forfait": {
                "membres": ["G1"],
                "benefice_fiscal": {2026: 500_000},
                "chiffre_affaires_annuel": {2026: 1_000_000_000},
                "option_imposition_forfaitaire_art_16": {2026: True},
                "montant_marches_art_16_ht": {2026: 10_000_000},
            },
            "Ordinaire": {
                "membres": ["G2"],
                "benefice_fiscal": {2026: 500_000},
                "chiffre_affaires_annuel": {2026: 1_000_000_000},
            },
        },
    }
    simulation = SimulationBuilder().build_from_dict(SYSTEM, situation)
    assert list(simulation.calculate("is_theorique", "2026")) == pytest.approx(
        [800_000, 100_000]
    )
    assert list(simulation.calculate("cotisation_minimale", "2026")) == pytest.approx(
        [0, 2_500_000]
    )


def test_forfait_before_2007_raises():
    simulation = _company(
        year=2006,
        option_imposition_forfaitaire_art_16=True,
        montant_marches_art_16_ht=1_000_000,
    )
    with pytest.raises(ValueError):
        simulation.calculate("is_theorique", "2006")


@pytest.mark.parametrize(
    ("credit", "impute", "residual", "net"),
    [
        (0, 0, 0, 100_000),
        (20_000, 20_000, 0, 80_000),
        (100_000, 100_000, 0, 0),
        (150_000, 100_000, 50_000, 0),
        (-20_000, 0, 0, 100_000),
    ],
)
def test_credit_imputation_and_residual(credit, impute, residual, net):
    simulation = _company(
        benefice_fiscal=500_000,
        chiffre_affaires_annuel=1_000_000,
        credit_impot=credit,
    )
    assert simulation.calculate("credit_impot_impute", "2026")[0] == pytest.approx(
        impute
    )
    assert simulation.calculate("credit_impot_non_impute", "2026")[0] == pytest.approx(
        residual
    )
    assert simulation.calculate("is_net_a_payer", "2026")[0] == pytest.approx(net)


def test_credit_residuals_are_vectorized():
    situation = {
        "persons": {"G1": {}, "G2": {}, "G3": {}},
        "companies": {
            "Faible": {
                "membres": ["G1"],
                "benefice_fiscal": {2026: 500_000},
                "chiffre_affaires_annuel": {2026: 1_000_000},
                "credit_impot": {2026: 20_000},
            },
            "Eleve": {
                "membres": ["G2"],
                "benefice_fiscal": {2026: 500_000},
                "chiffre_affaires_annuel": {2026: 1_000_000},
                "credit_impot": {2026: 150_000},
            },
            "Negatif": {
                "membres": ["G3"],
                "benefice_fiscal": {2026: 500_000},
                "chiffre_affaires_annuel": {2026: 1_000_000},
                "credit_impot": {2026: -20_000},
            },
        },
    }
    simulation = SimulationBuilder().build_from_dict(SYSTEM, situation)
    assert list(simulation.calculate("credit_impot_impute", "2026")) == pytest.approx(
        [20_000, 100_000, 0]
    )
    assert list(
        simulation.calculate("credit_impot_non_impute", "2026")
    ) == pytest.approx([0, 50_000, 0])
    assert list(simulation.calculate("is_net_a_payer", "2026")) == pytest.approx(
        [80_000, 0, 100_000]
    )


@pytest.mark.parametrize(
    ("year", "debut", "constitution", "exempt", "floor"),
    [
        (2010, "2010-01-01", "2009-01-01", True, 1500),
        (2012, "2010-01-01", "2009-01-01", True, 1500),
        (2013, "2010-01-01", "2009-01-01", False, 1500),
        (2012, "2012-01-01", "2008-01-01", True, 1500),
        (2013, "2012-01-01", "2008-01-01", False, 1500),
        (2014, "2012-01-01", "2008-01-01", False, 3000),
        (2026, "2025-01-01", "2024-01-01", True, 3000),
    ],
)
def test_cm_startup_exemption_month_boundaries(
    year, debut, constitution, exempt, floor
):
    simulation = _company(
        year=year,
        benefice_fiscal=0,
        chiffre_affaires_annuel=100_000,
        date_debut_exploitation={"ETERNITY": debut},
        date_constitution_societe={"ETERNITY": constitution},
    )
    assert (
        bool(simulation.calculate("exonere_cotisation_minimale", str(year))[0])
        is exempt
    )
    expected_cm = 0 if exempt else floor
    assert simulation.calculate("cotisation_minimale", str(year))[0] == pytest.approx(
        expected_cm
    )


def test_cm_startup_exemption_excludes_public_service_concessionaire():
    simulation = _company(
        year=2026,
        benefice_fiscal=0,
        chiffre_affaires_annuel=100_000,
        date_debut_exploitation={"ETERNITY": "2025-01-01"},
        date_constitution_societe={"ETERNITY": "2024-01-01"},
        est_concessionnaire_service_public=True,
    )
    assert not simulation.calculate("exonere_cotisation_minimale", "2026")[0]
    assert simulation.calculate("cotisation_minimale", "2026")[0] == pytest.approx(
        3_000
    )


def test_cm_startup_exemption_requires_both_dates():
    without_constitution = _company(
        year=2026,
        benefice_fiscal=0,
        chiffre_affaires_annuel=100_000,
        date_debut_exploitation={"ETERNITY": "2025-01-01"},
    )
    without_debut = _company(
        year=2026,
        benefice_fiscal=0,
        chiffre_affaires_annuel=100_000,
        date_constitution_societe={"ETERNITY": "2024-01-01"},
    )
    no_dates = _company(
        year=2026,
        benefice_fiscal=0,
        chiffre_affaires_annuel=100_000,
    )
    for simulation in (without_constitution, without_debut, no_dates):
        assert not simulation.calculate("exonere_cotisation_minimale", "2026")[0]
        assert simulation.calculate("cotisation_minimale", "2026")[0] == pytest.approx(
            3_000
        )


def test_cm_startup_exemption_remains_overridable():
    disabled = _company(
        year=2026,
        benefice_fiscal=0,
        chiffre_affaires_annuel=100_000,
        date_debut_exploitation={"ETERNITY": "2025-01-01"},
        date_constitution_societe={"ETERNITY": "2024-01-01"},
        exonere_cotisation_minimale=False,
    )
    assert not disabled.calculate("exonere_cotisation_minimale", "2026")[0]
    assert disabled.calculate("cotisation_minimale", "2026")[0] == pytest.approx(3_000)

    enabled = _company(
        year=2026,
        benefice_fiscal=0,
        chiffre_affaires_annuel=100_000,
        exonere_cotisation_minimale=True,
    )
    assert enabled.calculate("cotisation_minimale", "2026")[0] == 0


def test_cm_startup_exemption_uses_calendar_month_indices():
    # Day-of-month is ignored: 2020-01-15 to 2023-01-01 is a 36-month index
    # difference, so the exemption is closed for 2023.
    closed = _company(
        year=2023,
        benefice_fiscal=0,
        chiffre_affaires_annuel=100_000,
        date_debut_exploitation={"ETERNITY": "2020-01-15"},
        date_constitution_societe={"ETERNITY": "2019-01-01"},
    )
    assert not closed.calculate("exonere_cotisation_minimale", "2023")[0]

    opened = _company(
        year=2022,
        benefice_fiscal=0,
        chiffre_affaires_annuel=100_000,
        date_debut_exploitation={"ETERNITY": "2020-01-15"},
        date_constitution_societe={"ETERNITY": "2019-01-01"},
    )
    assert opened.calculate("exonere_cotisation_minimale", "2022")[0]


def test_cm_startup_exemption_before_2007_raises():
    simulation = _company(
        year=2006,
        chiffre_affaires_annuel=100_000,
        date_debut_exploitation={"ETERNITY": "2006-01-01"},
        date_constitution_societe={"ETERNITY": "2005-01-01"},
    )
    with pytest.raises(ValueError):
        simulation.calculate("exonere_cotisation_minimale", "2006")


def test_temporary_cessation_waives_only_the_minimum():
    simulation = _company(
        year=2026,
        benefice_fiscal=0,
        chiffre_affaires_annuel=100_000,
        declaration_cessation_temporaire_art_150_bis=True,
    )
    assert simulation.calculate("cotisation_minimale", "2026")[0] == pytest.approx(250)
    assert simulation.calculate("is_du_brut", "2026")[0] == pytest.approx(250)


def test_temporary_cessation_zero_turnover_returns_zero():
    simulation = _company(
        year=2026,
        benefice_fiscal=0,
        chiffre_affaires_annuel=0,
        declaration_cessation_temporaire_art_150_bis=True,
    )
    assert simulation.calculate("cotisation_minimale", "2026")[0] == 0


def test_temporary_cessation_default_keeps_the_minimum():
    simulation = _company(
        year=2026,
        benefice_fiscal=0,
        chiffre_affaires_annuel=100_000,
    )
    assert simulation.calculate("cotisation_minimale", "2026")[0] == pytest.approx(
        3_000
    )


def test_temporary_cessation_is_vectorized():
    situation = {
        "persons": {"G1": {}, "G2": {}},
        "companies": {
            "Cessation": {
                "membres": ["G1"],
                "benefice_fiscal": {2026: 0},
                "chiffre_affaires_annuel": {2026: 100_000},
                "declaration_cessation_temporaire_art_150_bis": {2026: True},
            },
            "Normale": {
                "membres": ["G2"],
                "benefice_fiscal": {2026: 0},
                "chiffre_affaires_annuel": {2026: 100_000},
            },
        },
    }
    simulation = SimulationBuilder().build_from_dict(SYSTEM, situation)
    assert list(simulation.calculate("cotisation_minimale", "2026")) == pytest.approx(
        [250, 3_000]
    )


@pytest.mark.parametrize(("year", "floor"), [(2010, 1_500), (2017, 3_000), (2018, 500)])
def test_temporary_cessation_only_applies_from_2018(year, floor):
    simulation = _company(
        year=year,
        benefice_fiscal=0,
        chiffre_affaires_annuel=100_000,
        declaration_cessation_temporaire_art_150_bis=True,
    )
    assert simulation.calculate("cotisation_minimale", str(year))[0] == pytest.approx(
        floor
    )


@pytest.mark.parametrize(
    "flag",
    [
        "exclusion_taux_35_cfc_service",
        "exclusion_taux_35_zone_acceleration_industrielle",
        "exclusion_taux_35_convention_investissement",
    ],
)
def test_each_narrow_35_exclusion_ground_returns_20_percent(flag):
    simulation = _company(
        year=2026,
        benefice_fiscal=100_000_000,
        chiffre_affaires_annuel=1_000_000,
        **{flag: True},
    )
    assert simulation.calculate("exclusion_taux_35", "2026")[0]
    assert simulation.calculate("taux_is_applique", "2026")[0] == pytest.approx(0.20)


def test_narrow_35_exclusion_also_applies_below_threshold():
    simulation = _company(
        year=2026,
        benefice_fiscal=50_000_000,
        chiffre_affaires_annuel=1_000_000,
        benefice_sous_seuil_trois_ans=False,
        exclusion_taux_35_zone_acceleration_industrielle=True,
    )
    assert simulation.calculate("taux_is_applique", "2026")[0] == pytest.approx(0.20)


def test_legacy_35_aggregate_remains_overridable():
    disabled = _company(
        year=2026,
        benefice_fiscal=100_000_000,
        chiffre_affaires_annuel=1_000_000,
        exclusion_taux_35_cfc_service=True,
        exclusion_taux_35=False,
    )
    assert not disabled.calculate("exclusion_taux_35", "2026")[0]
    assert disabled.calculate("taux_is_applique", "2026")[0] == pytest.approx(0.35)

    enabled = _company(
        year=2026,
        benefice_fiscal=100_000_000,
        chiffre_affaires_annuel=1_000_000,
        exclusion_taux_35=True,
    )
    assert enabled.calculate("taux_is_applique", "2026")[0] == pytest.approx(0.20)


def test_narrow_35_exclusion_has_no_effect_before_2023():
    simulation = _company(
        year=2022,
        benefice_fiscal=150_000_000,
        chiffre_affaires_annuel=1_000_000,
        exclusion_taux_35_cfc_service=True,
    )
    assert simulation.calculate("taux_is_applique", "2022")[0] == pytest.approx(0.31)


@pytest.mark.parametrize(
    ("year", "debut", "expected_flag", "expected_rate"),
    [
        (2025, "2024-01-01", False, 0.3925),
        (2026, "2026-01-01", True, 0.20),
        (2030, "2026-01-01", True, 0.20),
        (2031, "2026-01-01", False, 0.40),
        (2026, "2024-01-01", True, 0.20),
        (2028, "2024-01-01", True, 0.20),
        (2029, "2024-01-01", False, 0.40),
        (2026, "2022-01-01", True, 0.20),
        (2027, "2022-01-01", False, 0.40),
        (2026, "1970-01-01", False, 0.40),
    ],
)
def test_microfinance_exclusion_five_year_clock(
    year, debut, expected_flag, expected_rate
):
    simulation = _company(
        year=year,
        benefice_fiscal=50_000_000,
        chiffre_affaires_annuel=100_000_000,
        est_etablissement_financier=True,
        est_institution_microfinance_sa_apport=True,
        date_debut_exploitation={"ETERNITY": debut},
    )
    assert (
        bool(
            simulation.calculate("exclusion_taux_financier_microfinance", str(year))[0]
        )
        is expected_flag
    )
    assert simulation.calculate("taux_is_applique", str(year))[0] == pytest.approx(
        expected_rate
    )


def test_microfinance_requires_the_qualifying_status():
    simulation = _company(
        year=2026,
        benefice_fiscal=50_000_000,
        chiffre_affaires_annuel=100_000_000,
        est_etablissement_financier=True,
        est_institution_microfinance_sa_apport=False,
        date_debut_exploitation={"ETERNITY": "2026-01-01"},
    )
    assert not simulation.calculate("exclusion_taux_financier_microfinance", "2026")[0]
    assert simulation.calculate("taux_is_applique", "2026")[0] == pytest.approx(0.40)


def test_microfinance_flag_remains_overridable():
    disabled = _company(
        year=2026,
        benefice_fiscal=50_000_000,
        chiffre_affaires_annuel=100_000_000,
        est_etablissement_financier=True,
        est_institution_microfinance_sa_apport=True,
        date_debut_exploitation={"ETERNITY": "2026-01-01"},
        exclusion_taux_financier_microfinance=False,
    )
    assert disabled.calculate("taux_is_applique", "2026")[0] == pytest.approx(0.40)

    enabled = _company(
        year=2026,
        benefice_fiscal=50_000_000,
        chiffre_affaires_annuel=100_000_000,
        est_etablissement_financier=True,
        exclusion_taux_financier_microfinance=True,
    )
    assert enabled.calculate("taux_is_applique", "2026")[0] == pytest.approx(0.20)


def test_microfinance_exclusion_requires_financial_status_for_rate():
    simulation = _company(
        year=2026,
        benefice_fiscal=50_000_000,
        chiffre_affaires_annuel=100_000_000,
        est_etablissement_financier=False,
        est_institution_microfinance_sa_apport=True,
        date_debut_exploitation={"ETERNITY": "2026-01-01"},
    )
    assert simulation.calculate("exclusion_taux_financier_microfinance", "2026")[0]
    assert simulation.calculate("taux_is_applique", "2026")[0] == pytest.approx(0.20)


def test_microfinance_clock_is_vectorized():
    situation = {
        "persons": {"G1": {}, "G2": {}, "G3": {}},
        "companies": {
            "Exclue": {
                "membres": ["G1"],
                "benefice_fiscal": {2026: 50_000_000},
                "chiffre_affaires_annuel": {2026: 100_000_000},
                "est_etablissement_financier": {2026: True},
                "est_institution_microfinance_sa_apport": {2026: True},
                "date_debut_exploitation": {"ETERNITY": "2026-01-01"},
            },
            "HorsFenetre": {
                "membres": ["G2"],
                "benefice_fiscal": {2026: 50_000_000},
                "chiffre_affaires_annuel": {2026: 100_000_000},
                "est_etablissement_financier": {2026: True},
                "est_institution_microfinance_sa_apport": {2026: True},
                "date_debut_exploitation": {"ETERNITY": "2020-01-01"},
            },
            "Banque": {
                "membres": ["G3"],
                "benefice_fiscal": {2026: 50_000_000},
                "chiffre_affaires_annuel": {2026: 100_000_000},
                "est_etablissement_financier": {2026: True},
            },
        },
    }
    simulation = SimulationBuilder().build_from_dict(SYSTEM, situation)
    assert list(simulation.calculate("taux_is_applique", "2026")) == pytest.approx(
        [0.20, 0.40, 0.40]
    )


def test_threshold_crossing_indicator_from_disposal_gains():
    crossed = _company(
        year=2026,
        benefice_fiscal=120_000_000,
        chiffre_affaires_annuel=100_000_000,
        produits_non_courants_cession_immobilisations_art_9_ic1=30_000_000,
    )
    assert crossed.calculate(
        "franchissement_seuil_100m_par_produits_cession_non_courants", "2026"
    )[0]
    # Le taux n'est pas encore câblé sur l'indicateur (revue juridique).
    assert crossed.calculate("taux_is_applique", "2026")[0] == pytest.approx(0.35)

    at_threshold = _company(
        year=2026,
        benefice_fiscal=100_000_000,
        chiffre_affaires_annuel=100_000_000,
        produits_non_courants_cession_immobilisations_art_9_ic1=10_000_000,
    )
    assert at_threshold.calculate(
        "franchissement_seuil_100m_par_produits_cession_non_courants", "2026"
    )[0]


@pytest.mark.parametrize(
    ("benefice", "produits"),
    [
        (120_000_000, 10_000_000),
        (90_000_000, 30_000_000),
        (120_000_000, 0),
        (120_000_000, -5_000_000),
    ],
)
def test_threshold_crossing_indicator_false_cases(benefice, produits):
    simulation = _company(
        year=2026,
        benefice_fiscal=benefice,
        chiffre_affaires_annuel=100_000_000,
        produits_non_courants_cession_immobilisations_art_9_ic1=produits,
    )
    assert not simulation.calculate(
        "franchissement_seuil_100m_par_produits_cession_non_courants", "2026"
    )[0]


@pytest.mark.parametrize("year", [2022, 2023])
def test_threshold_crossing_indicator_false_before_2024(year):
    simulation = _company(
        year=year,
        benefice_fiscal=150_000_000,
        chiffre_affaires_annuel=100_000_000,
        produits_non_courants_cession_immobilisations_art_9_ic1=60_000_000,
    )
    assert not simulation.calculate(
        "franchissement_seuil_100m_par_produits_cession_non_courants", str(year)
    )[0]


def test_threshold_crossing_indicator_true_from_2024():
    simulation = _company(
        year=2024,
        benefice_fiscal=120_000_000,
        chiffre_affaires_annuel=100_000_000,
        produits_non_courants_cession_immobilisations_art_9_ic1=30_000_000,
    )
    assert simulation.calculate(
        "franchissement_seuil_100m_par_produits_cession_non_courants", "2024"
    )[0]


def test_threshold_crossing_indicator_is_vectorized():
    situation = {
        "persons": {"G1": {}, "G2": {}},
        "companies": {
            "Franchit": {
                "membres": ["G1"],
                "benefice_fiscal": {2026: 120_000_000},
                "produits_non_courants_cession_immobilisations_art_9_ic1": {
                    2026: 30_000_000
                },
            },
            "ResteAuDessus": {
                "membres": ["G2"],
                "benefice_fiscal": {2026: 120_000_000},
                "produits_non_courants_cession_immobilisations_art_9_ic1": {
                    2026: 10_000_000
                },
            },
        },
    }
    simulation = SimulationBuilder().build_from_dict(SYSTEM, situation)
    assert list(
        simulation.calculate(
            "franchissement_seuil_100m_par_produits_cession_non_courants", "2026"
        )
    ) == [True, False]
