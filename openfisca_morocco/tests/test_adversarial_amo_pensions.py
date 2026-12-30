"""Adversarial stress-test suite for the AMO contributions withheld on pensions.

Covers:
1. Pre-2006 periods raise ParameterNotFoundError (loi 65-00 art. 147).
2. Negative and mixed-sign pension inputs are clamped component-wise.
3. Statutory threshold boundaries across the 2006, 2007-08, 2011-10 and 2016
   steps (1 289 / 910 DH, 500 DH, CNSS minimum monthly pension, 4 % / 4.52 %).
4. Survivor-pension exemption approximation and RCAR 70 DH floor / 400 DH cap.
5. Large-vector population (N >= 500) vectorization.
6. Cross-scheme aggregation, partial-year annual sum and metadata integrity.
"""

import numpy as np
import pytest
from openfisca_core.errors.parameter_not_found_error import ParameterNotFoundError
from openfisca_core.simulations import SimulationBuilder

from openfisca_morocco import CountryTaxBenefitSystem

TBS = CountryTaxBenefitSystem()


def _sim(person_inputs):
    return SimulationBuilder().build_from_dict(
        TBS, {"persons": {"pensioner": person_inputs}}
    )


def test_pension_amo_before_2006_raises():
    sim = _sim({"pension_vieillesse_cnss": {"2005-12": 3000}})
    with pytest.raises(ParameterNotFoundError, match="amo"):
        sim.calculate("cotisation_amo_pension_cnss", "2005-12")
    with pytest.raises(ParameterNotFoundError, match="amo"):
        sim.calculate("cotisation_amo_pensions", "2005-12")

    sim_rcar = _sim({"pension_retraite_rcar": {"2005-12": 10_000}})
    with pytest.raises(ParameterNotFoundError, match="amo"):
        sim_rcar.calculate("cotisation_amo_pension_rcar", "2005-12")


def test_negative_pensions_clamp_to_zero():
    sim = _sim(
        {
            "pension_vieillesse_cnss": {"2026-01": -3000},
            "pension_invalidite_cnss": {"2026-01": -1000},
            "pension_survivants_cnss": {"2026-01": -500},
            "pension_retraite_rcar": {"2026-01": -10_000},
        }
    )
    assert sim.calculate("cotisation_amo_pension_cnss", "2026-01")[0] == 0.0
    assert sim.calculate("cotisation_amo_pension_rcar", "2026-01")[0] == 0.0
    assert sim.calculate("cotisation_amo_pensions", "2026-01")[0] == 0.0


def test_mixed_sign_components_clamped_before_aggregation():
    sim = _sim(
        {
            "pension_vieillesse_cnss": {"2026-01": -1000},
            "pension_survivants_cnss": {"2026-01": 500},
        }
    )
    # Only the positive survivor component enters the global base, and the
    # positive survivor pension triggers the 2011 threshold exemption.
    assert sim.calculate("cotisation_amo_pension_cnss", "2026-01")[0] == pytest.approx(
        500 * 0.0452
    )


@pytest.mark.parametrize(
    ("variable", "period", "inputs", "expected"),
    [
        # 2006-01..2007-07: 1 289 DH non-agricultural threshold, 4 %.
        (
            "cotisation_amo_pension_cnss",
            "2006-01",
            {"pension_vieillesse_cnss": {"2006-01": 1288.99}},
            0.0,
        ),
        (
            "cotisation_amo_pension_cnss",
            "2006-01",
            {"pension_vieillesse_cnss": {"2006-01": 1289}},
            51.56,
        ),
        (
            "cotisation_amo_pension_cnss",
            "2006-01",
            {
                "secteur_agricole": {"2006-01": True},
                "pension_vieillesse_cnss": {"2006-01": 909.99},
            },
            0.0,
        ),
        (
            "cotisation_amo_pension_cnss",
            "2006-01",
            {
                "secteur_agricole": {"2006-01": True},
                "pension_vieillesse_cnss": {"2006-01": 910},
            },
            36.4,
        ),
        # 2007-08..2011-09: single 500 DH threshold, 4 %.
        (
            "cotisation_amo_pension_cnss",
            "2007-08",
            {"pension_vieillesse_cnss": {"2007-08": 499.99}},
            0.0,
        ),
        (
            "cotisation_amo_pension_cnss",
            "2007-08",
            {"pension_vieillesse_cnss": {"2007-08": 500}},
            20.0,
        ),
        (
            "cotisation_amo_pension_cnss",
            "2007-08",
            {
                "secteur_agricole": {"2007-08": True},
                "pension_vieillesse_cnss": {"2007-08": 500},
            },
            20.0,
        ),
        # 2011-09 still uses the 500 DH decree threshold.
        (
            "cotisation_amo_pension_cnss",
            "2011-09",
            {"pension_vieillesse_cnss": {"2011-09": 500}},
            20.0,
        ),
        # 2011-10..2015-12: CNSS minimum monthly pension (1 000 DH), 4 %.
        (
            "cotisation_amo_pension_cnss",
            "2011-10",
            {"pension_vieillesse_cnss": {"2011-10": 999.99}},
            0.0,
        ),
        (
            "cotisation_amo_pension_cnss",
            "2011-10",
            {"pension_vieillesse_cnss": {"2011-10": 1000}},
            40.0,
        ),
        # Survivor exemption applies below the threshold from 2011-10.
        (
            "cotisation_amo_pension_cnss",
            "2011-10",
            {"pension_survivants_cnss": {"2011-10": 300}},
            12.0,
        ),
        # 2016-01 onward: 4.52 %.
        (
            "cotisation_amo_pension_cnss",
            "2016-01",
            {"pension_vieillesse_cnss": {"2016-01": 999.99}},
            0.0,
        ),
        (
            "cotisation_amo_pension_cnss",
            "2016-01",
            {"pension_vieillesse_cnss": {"2016-01": 1000}},
            45.2,
        ),
        (
            "cotisation_amo_pension_cnss",
            "2016-01",
            {"pension_survivants_cnss": {"2016-01": 300}},
            13.56,
        ),
        # RCAR: 2.5 %, 70 DH floor, 400 DH ceiling.
        (
            "cotisation_amo_pension_rcar",
            "2026-01",
            {"pension_retraite_rcar": {"2026-01": 2799.99}},
            70.0,
        ),
        (
            "cotisation_amo_pension_rcar",
            "2026-01",
            {"pension_retraite_rcar": {"2026-01": 2800}},
            70.0,
        ),
        (
            "cotisation_amo_pension_rcar",
            "2026-01",
            {"pension_retraite_rcar": {"2026-01": 16_000}},
            400.0,
        ),
        (
            "cotisation_amo_pension_rcar",
            "2026-01",
            {"pension_retraite_rcar": {"2026-01": 16_000.01}},
            400.0,
        ),
    ],
)
def test_statutory_threshold_boundaries(variable, period, inputs, expected):
    sim = _sim(inputs)
    assert sim.calculate(variable, period)[0] == pytest.approx(expected, abs=0.01)


def test_vectorized_500_persons_across_regimes_and_periods():
    persons = {}
    for i in range(500):
        bucket = i % 5
        if bucket == 0:
            # Below the 1 000 DH CNSS minimum threshold.
            persons[f"p{i}"] = {"pension_vieillesse_cnss": {"2015-12": 999.0}}
        elif bucket == 1:
            # 3 000 × 4 % = 120.
            persons[f"p{i}"] = {"pension_vieillesse_cnss": {"2015-12": 3000.0}}
        elif bucket == 2:
            # Survivor 250 × 4 % = 10 (threshold exemption).
            persons[f"p{i}"] = {"pension_survivants_cnss": {"2015-12": 250.0}}
        elif bucket == 3:
            # RCAR 10 000 × 2.5 % = 250.
            persons[f"p{i}"] = {"pension_retraite_rcar": {"2015-12": 10_000.0}}
        else:
            # Agricultural flag has no effect after 2011-10: 1 200 × 4 % = 48.
            persons[f"p{i}"] = {
                "secteur_agricole": {"2015-12": True},
                "pension_vieillesse_cnss": {"2015-12": 1200.0},
            }

    sim = SimulationBuilder().build_from_dict(TBS, {"persons": persons})
    cnss = sim.calculate("cotisation_amo_pension_cnss", "2015-12")
    rcar = sim.calculate("cotisation_amo_pension_rcar", "2015-12")
    total = sim.calculate("cotisation_amo_pensions", "2015-12")

    assert len(cnss) == len(rcar) == len(total) == 500
    assert np.allclose(total, cnss + rcar)
    for i in range(500):
        bucket = i % 5
        if bucket == 0:
            assert cnss[i] == pytest.approx(0.0)
            assert rcar[i] == 0.0
        elif bucket == 1:
            assert cnss[i] == pytest.approx(120.0)
        elif bucket == 2:
            assert cnss[i] == pytest.approx(10.0)
        elif bucket == 3:
            assert rcar[i] == pytest.approx(250.0)
        else:
            assert cnss[i] == pytest.approx(48.0)


def test_cross_scheme_partial_year_annual_sum():
    months = [f"2026-{m:02d}" for m in range(1, 7)]
    inputs = {}
    for month in months:
        # CNSS 3 000 × 4.52 % = 135.60; RCAR 10 000 × 2.5 % = 250.
        inputs.setdefault("pension_vieillesse_cnss", {})[month] = 3000.0
        inputs.setdefault("pension_retraite_rcar", {})[month] = 10_000.0
    sim = _sim(inputs)
    assert sim.calculate("cotisations_pensions", "2026")[0] == pytest.approx(6 * 385.6)


def test_variable_metadata_and_descriptions():
    from openfisca_core.periods import MONTH

    from openfisca_morocco.entities import Person
    from openfisca_morocco.variables.prelevements_obligatoires.cotisations_sociales import (
        cotisation_amo_pension_cnss,
        cotisation_amo_pension_rcar,
        cotisation_amo_pensions,
    )

    for var in (
        cotisation_amo_pension_cnss,
        cotisation_amo_pension_rcar,
        cotisation_amo_pensions,
    ):
        assert var.value_type is float
        assert var.entity is Person
        assert var.definition_period is MONTH
        assert var.unit == "currency-MAD"
        assert var.label and var.reference
