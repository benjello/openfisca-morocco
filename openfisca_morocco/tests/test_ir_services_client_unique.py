"""Single-client service surplus withholding (CGI arts. 40-I, 42 bis, 45 bis-II).

The levy is a distinct liberatory withholding on CPU and auto-entrepreneur
service turnover above the per-client threshold (80,000 DH and 30 % in
2023-2026; 100,000 DH and 20 % from 2027). It is excluded from the ordinary
regime tax and from the annual IR credit/refund.
"""

import pytest
from openfisca_core.simulation_builder import SimulationBuilder

from openfisca_morocco import CountryTaxBenefitSystem

SYSTEM = CountryTaxBenefitSystem()

CPU_SERVICE = {
    "regime_professionnel": "cpu",
    "nature_activite_professionnelle": "services",
    "categorie_professionnelle": "autres_prestations",
}
AE_SERVICE = {
    "regime_professionnel": "auto_entrepreneur",
    "nature_activite_professionnelle": "services",
}


def _simulate(year=2026, **person_inputs):
    situation = {
        "persons": {"contribuable": {k: {year: v} for k, v in person_inputs.items()}},
        "households": {"menage": {"adults": ["contribuable"]}},
    }
    return SimulationBuilder().build_from_dict(SYSTEM, situation)


def _declared(turnover, clients_turnover, clients):
    return {
        "chiffre_affaires_professionnel": turnover,
        "chiffre_affaires_services_clients_depassant_seuil": clients_turnover,
        "nombre_clients_services_depassant_seuil": clients,
    }


def test_parameter_history():
    for period in ("2023-01-01", "2026-12-31"):
        params = SYSTEM.parameters(
            period
        ).impot_revenu.regimes_professionnels.services_client_unique
        assert params.seuil_par_client == pytest.approx(80_000)
        assert params.taux_surplus == pytest.approx(0.30)
    params_2027 = SYSTEM.parameters(
        "2027-01-01"
    ).impot_revenu.regimes_professionnels.services_client_unique
    assert params_2027.seuil_par_client == pytest.approx(100_000)
    assert params_2027.taux_surplus == pytest.approx(0.20)


def test_inputs_default_to_zero():
    simulation = _simulate()
    assert (
        simulation.calculate(
            "chiffre_affaires_services_clients_depassant_seuil", "2026"
        )[0]
        == 0
    )
    assert (
        simulation.calculate("nombre_clients_services_depassant_seuil", "2026")[0] == 0
    )
    assert simulation.calculate("surplus_services_client_unique", "2026")[0] == 0
    assert (
        simulation.calculate("retenue_surplus_services_client_unique", "2026")[0] == 0
    )


@pytest.mark.parametrize(
    ("turnover", "expected_surplus", "expected_withholding"),
    [
        (80_000, 0, 0),
        (80_001, 1, 0.30),
        (100_000, 20_000, 6_000),
    ],
)
def test_cpu_service_threshold_2026(turnover, expected_surplus, expected_withholding):
    simulation = _simulate(2026, **CPU_SERVICE, **_declared(turnover, turnover, 1))
    assert simulation.calculate("surplus_services_client_unique", "2026")[
        0
    ] == pytest.approx(expected_surplus)
    assert simulation.calculate("retenue_surplus_services_client_unique", "2026")[
        0
    ] == pytest.approx(expected_withholding)


def test_2023_boundary_and_rate():
    simulation = _simulate(2023, **CPU_SERVICE, **_declared(80_000, 80_000, 1))
    assert simulation.calculate("surplus_services_client_unique", "2023")[0] == 0
    assert (
        simulation.calculate("retenue_surplus_services_client_unique", "2023")[0] == 0
    )

    simulation = _simulate(2023, **CPU_SERVICE, **_declared(80_001, 80_001, 1))
    assert simulation.calculate("surplus_services_client_unique", "2023")[
        0
    ] == pytest.approx(1)
    assert simulation.calculate("retenue_surplus_services_client_unique", "2023")[
        0
    ] == pytest.approx(0.30)


def test_2027_threshold_100000_and_rate_20_percent():
    simulation = _simulate(2027, **CPU_SERVICE, **_declared(100_000, 100_000, 1))
    assert simulation.calculate("surplus_services_client_unique", "2027")[0] == 0
    assert (
        simulation.calculate("retenue_surplus_services_client_unique", "2027")[0] == 0
    )

    simulation = _simulate(2027, **CPU_SERVICE, **_declared(100_001, 100_001, 1))
    assert simulation.calculate("surplus_services_client_unique", "2027")[
        0
    ] == pytest.approx(1)
    assert simulation.calculate("retenue_surplus_services_client_unique", "2027")[
        0
    ] == pytest.approx(0.20)

    simulation = _simulate(2027, **CPU_SERVICE, **_declared(120_000, 120_000, 1))
    assert simulation.calculate("surplus_services_client_unique", "2027")[
        0
    ] == pytest.approx(20_000)
    assert simulation.calculate("retenue_surplus_services_client_unique", "2027")[
        0
    ] == pytest.approx(4_000)


def test_multiple_clients_each_get_the_per_client_threshold():
    simulation = _simulate(2026, **CPU_SERVICE, **_declared(180_000, 180_000, 2))
    assert simulation.calculate("surplus_services_client_unique", "2026")[
        0
    ] == pytest.approx(20_000)
    assert simulation.calculate("retenue_surplus_services_client_unique", "2026")[
        0
    ] == pytest.approx(6_000)


def test_surplus_is_capped_by_total_turnover():
    simulation = _simulate(2026, **CPU_SERVICE, **_declared(90_000, 200_000, 1))
    assert simulation.calculate("surplus_services_client_unique", "2026")[
        0
    ] == pytest.approx(90_000)
    assert simulation.calculate("retenue_surplus_services_client_unique", "2026")[
        0
    ] == pytest.approx(27_000)


def test_negative_declarations_are_clamped():
    simulation = _simulate(2026, **CPU_SERVICE, **_declared(100_000, -5_000, 1))
    assert simulation.calculate("surplus_services_client_unique", "2026")[0] == 0

    simulation = _simulate(2026, **CPU_SERVICE, **_declared(100_000, -5_000, -1))
    assert simulation.calculate("surplus_services_client_unique", "2026")[0] == 0

    # A zero client count cancels the per-client allowance: the declared
    # turnover is entirely surplus, capped by the total turnover.
    simulation = _simulate(2026, **CPU_SERVICE, **_declared(100_000, 100_000, 0))
    assert simulation.calculate("surplus_services_client_unique", "2026")[
        0
    ] == pytest.approx(100_000)
    assert simulation.calculate("retenue_surplus_services_client_unique", "2026")[
        0
    ] == pytest.approx(30_000)


def test_auto_entrepreneur_service_activity_matches_cpu_rule():
    simulation = _simulate(2026, **AE_SERVICE, **_declared(180_000, 180_000, 2))
    assert simulation.calculate("surplus_services_client_unique", "2026")[
        0
    ] == pytest.approx(20_000)
    assert simulation.calculate("retenue_surplus_services_client_unique", "2026")[
        0
    ] == pytest.approx(6_000)
    # Ordinary AE tax: 1 % × 180 000 = 1 800 + 2 280 complementary duty.
    assert simulation.calculate("impot_auto_entrepreneur", "2026")[0] == pytest.approx(
        4_080
    )
    assert simulation.calculate("impot_regimes_professionnels", "2026")[
        0
    ] == pytest.approx(4_080)


def test_cpu_service_category_without_default_nature_is_eligible():
    simulation = _simulate(
        2026,
        regime_professionnel="cpu",
        categorie_professionnelle="entretien",
        **_declared(100_000, 100_000, 1),
    )
    assert simulation.calculate("surplus_services_client_unique", "2026")[
        0
    ] == pytest.approx(20_000)


def test_commercial_activity_returns_zero_without_declaration():
    simulation = _simulate(
        2026,
        regime_professionnel="auto_entrepreneur",
        nature_activite_professionnelle="commercial",
        chiffre_affaires_professionnel=100_000,
    )
    assert simulation.calculate("surplus_services_client_unique", "2026")[0] == 0
    assert (
        simulation.calculate("retenue_surplus_services_client_unique", "2026")[0] == 0
    )


@pytest.mark.parametrize(
    ("inputs", "match"),
    [
        (
            {
                "regime_professionnel": "auto_entrepreneur",
                "nature_activite_professionnelle": "commercial",
                "chiffre_affaires_professionnel": 100_000,
            },
            "CPU and auto-entrepreneur service",
        ),
        (
            {
                "regime_professionnel": "cpu",
                "categorie_professionnelle": "alimentation_generale",
                "chiffre_affaires_professionnel": 100_000,
            },
            "CPU and auto-entrepreneur service",
        ),
        (
            {
                "regime_professionnel": "net_reel",
                "chiffre_affaires_professionnel": 100_000,
            },
            "CPU and auto-entrepreneur service",
        ),
        (
            {
                "regime_professionnel": "auto_entrepreneur",
                "nature_activite_professionnelle": "services",
                "chiffre_affaires_professionnel": 250_000,
            },
            "CPU and auto-entrepreneur service",
        ),
        (
            {
                "regime_professionnel": "cpu",
                "categorie_professionnelle": "autres_prestations",
                "chiffre_affaires_professionnel": 600_000,
            },
            "CPU and auto-entrepreneur service",
        ),
    ],
)
def test_declared_inputs_outside_eligible_regime_raise(inputs, match):
    simulation = _simulate(
        2026,
        **inputs,
        chiffre_affaires_services_clients_depassant_seuil=100_000,
        nombre_clients_services_depassant_seuil=1,
    )
    with pytest.raises(ValueError, match=match):
        simulation.calculate("surplus_services_client_unique", "2026")


def test_pre_2023_declared_inputs_raise():
    simulation = _simulate(2022, **CPU_SERVICE, **_declared(100_000, 100_000, 1))
    with pytest.raises(ValueError, match="only modelled from 2023"):
        simulation.calculate("surplus_services_client_unique", "2022")
    with pytest.raises(ValueError, match="only modelled from 2023"):
        simulation.calculate("retenue_surplus_services_client_unique", "2022")


def test_2022_without_declaration_returns_zero_and_normal_regime_tax():
    simulation = _simulate(
        2022,
        **CPU_SERVICE,
        chiffre_affaires_professionnel=100_000,
    )
    assert simulation.calculate("surplus_services_client_unique", "2022")[0] == 0
    assert (
        simulation.calculate("retenue_surplus_services_client_unique", "2022")[0] == 0
    )
    assert simulation.calculate("impot_contribution_professionnelle_unique", "2022")[
        0
    ] == pytest.approx(4_280)


def test_liberatory_withholding_is_outside_annual_reconciliation():
    simulation = _simulate(2026, **AE_SERVICE, **_declared(180_000, 180_000, 2))
    assert simulation.calculate("retenue_surplus_services_client_unique", "2026")[
        0
    ] == pytest.approx(6_000)
    assert simulation.calculate("impot_sur_le_revenu", "2026")[0] == 0
    assert simulation.calculate("impot_revenu_annuel_avant_retenues", "2026")[0] == 0
    assert simulation.calculate("total_retenues_ir_imputables", "2026")[0] == 0
    assert simulation.calculate("credit_retenues_ir", "2026")[0] == 0
    assert simulation.calculate("remboursement_retenues_ir", "2026")[0] == 0
    assert simulation.calculate("solde_ir_annuel_apres_retenues", "2026")[0] == 0


def test_vectorized_mixed_population():
    def annualised(inputs):
        return {key: {"2026": value} for key, value in inputs.items()}

    situation = {
        "persons": {
            "cpu_surplus": annualised(
                {
                    **CPU_SERVICE,
                    **_declared(180_000, 180_000, 2),
                }
            ),
            "cpu_below": annualised(
                {
                    **CPU_SERVICE,
                    **_declared(60_000, 60_000, 1),
                }
            ),
            "net_reel": annualised({"revenu_professionnel_net": 100_000}),
            "ae_services": annualised(
                {
                    **AE_SERVICE,
                    **_declared(180_000, 180_000, 2),
                }
            ),
            "ae_below": annualised(
                {
                    **AE_SERVICE,
                    "chiffre_affaires_professionnel": 100_000,
                }
            ),
        },
        "households": {
            "menage1": {"adults": ["cpu_surplus"]},
            "menage2": {"adults": ["cpu_below"]},
            "menage3": {"adults": ["net_reel"]},
            "menage4": {"adults": ["ae_services"]},
            "menage5": {"adults": ["ae_below"]},
        },
    }
    simulation = SimulationBuilder().build_from_dict(SYSTEM, situation)
    assert list(
        simulation.calculate("surplus_services_client_unique", "2026")
    ) == pytest.approx([20_000, 0, 0, 20_000, 0])
    assert list(
        simulation.calculate("retenue_surplus_services_client_unique", "2026")
    ) == pytest.approx([6_000, 0, 0, 6_000, 0])


def test_500_person_population_is_vectorized():
    persons = {}
    households = {}
    for index in range(500):
        name = f"person{index}"
        persons[name] = {
            key: {"2026": value}
            for key, value in {
                **CPU_SERVICE,
                **_declared(100_000, 100_000, 1),
            }.items()
        }
        households[f"menage{index}"] = {"adults": [name]}
    simulation = SimulationBuilder().build_from_dict(
        SYSTEM, {"persons": persons, "households": households}
    )
    surpluses = simulation.calculate("surplus_services_client_unique", "2026")
    withholdings = simulation.calculate(
        "retenue_surplus_services_client_unique", "2026"
    )
    assert surpluses.shape == (500,)
    assert withholdings.shape == (500,)
    assert (surpluses == 20_000).all()
    assert (withholdings == 6_000).all()
