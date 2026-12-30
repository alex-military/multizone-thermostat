"""Unit tests for the unified FlowCurve and multi-emitter presets."""
import pytest
from custom_components.multizone_thermostat.boiler.flow_curve import (
    FlowCurve,
    create_flow_curve_for_emitter,
    EMITTER_RADIATOR,
    EMITTER_UNDERFLOOR,
    EMITTER_FANCOIL,
)


def test_radiator_flow_curve():
    """Verify radiator flow curve uses exponent 1.3 and respects limits."""
    curve = create_flow_curve_for_emitter(EMITTER_RADIATOR, t_min=35.0, t_max=70.0)
    assert curve.exponent == 1.3
    assert curve.t_min == 35.0
    assert curve.t_max == 70.0

    # Mild weather (10°C): ceiling should be bounded around 47°C, never 70°C
    c10 = curve.ceiling(10.0)
    assert 40.0 < c10 < 52.0

    # Cold design day (-5°C): ceiling reaches t_max
    assert curve.ceiling(-5.0) == 70.0

    # Flow at demand 0% is t_min
    assert curve.flow_for_demand(0.0, 10.0) == 35.0

    # Flow at demand 50% reaches steady-state climatic equilibrium ceiling(10.0)
    assert curve.flow_for_demand(50.0, 10.0) == round(c10, 1)

    # Flow at demand 100% adds bounded recovery boost headroom (+10°C, capped at t_max)
    assert curve.flow_for_demand(100.0, 10.0) == round(min(70.0, c10 + 10.0), 1)

    # Monotonic across demand sweep
    samples = [curve.flow_for_demand(d, 10.0) for d in (0.0, 10.0, 25.0, 50.0, 75.0, 100.0)]
    assert samples == sorted(samples)
    assert samples[0] < samples[3] < samples[-1]


def test_flow_curve_linear_when_disabled_or_no_outdoor():
    """When curve_multiplier == 0 or t_out is None, mapping stays strictly linear."""
    c_off = create_flow_curve_for_emitter(EMITTER_RADIATOR, t_min=35.0, t_max=75.0, curve_multiplier=0.0)
    assert c_off.flow_for_demand(0.0, 10.0) == 35.0
    assert c_off.flow_for_demand(50.0, 10.0) == 55.0
    assert c_off.flow_for_demand(100.0, 10.0) == 75.0

    c_none = create_flow_curve_for_emitter(EMITTER_RADIATOR, t_min=35.0, t_max=75.0, curve_multiplier=1.0)
    assert c_none.flow_for_demand(50.0, None) == 55.0
    assert c_none.flow_for_demand(100.0, None) == 75.0


def test_low_temp_condensing_recovery_reaches_tmax():
    """Low-temp condensing setup (38-48°C, t_out=5°C) reaches 48°C at 100% demand instead of clamping at ~38.9°C."""
    curve = create_flow_curve_for_emitter(EMITTER_RADIATOR, t_min=38.0, t_max=48.0, curve_multiplier=1.0)
    c5 = curve.ceiling(5.0)
    assert c5 < 40.0
    assert curve.flow_for_demand(50.0, 5.0) == round(c5, 1)
    assert curve.flow_for_demand(100.0, 5.0) == 48.0


def test_underfloor_flow_curve_and_safety():
    """Verify underfloor curve limits and mixed-plant safety cap."""
    # Dedicated underfloor
    uf_curve = create_flow_curve_for_emitter(EMITTER_UNDERFLOOR)
    assert uf_curve.exponent == 1.1
    assert uf_curve.t_min == 25.0
    assert uf_curve.t_max == 40.0
    assert uf_curve.ceiling(-10.0) == 40.0
    assert uf_curve.boost_headroom == 5.0
    assert uf_curve.flow_for_demand(100.0, -10.0) <= 40.0

    # Mixed underfloor + radiators WITHOUT mixing valve: must clamp t_max to 40°C and headroom <= 5°C
    mixed_no_valve = create_flow_curve_for_emitter(
        EMITTER_RADIATOR,
        t_max=70.0,
        has_mixing_valve=False,
        is_mixed_underfloor=True,
    )
    assert mixed_no_valve.t_max <= 40.0
    assert mixed_no_valve.boost_headroom <= 5.0
    assert mixed_no_valve.flow_for_demand(100.0, -10.0) <= 40.0

    # Mixed underfloor + radiators WITH mixing valve: generator can go up to 70°C
    mixed_with_valve = create_flow_curve_for_emitter(
        EMITTER_RADIATOR,
        t_max=70.0,
        has_mixing_valve=True,
        is_mixed_underfloor=True,
    )
    assert mixed_with_valve.t_max == 70.0


def test_fancoil_flow_curve():
    """Verify fancoil curve uses linear exponent and comfortable min temp."""
    fc_curve = create_flow_curve_for_emitter(EMITTER_FANCOIL)
    assert fc_curve.exponent == 1.0
    assert fc_curve.t_min == 42.0
    assert fc_curve.t_max == 55.0
    assert fc_curve.flow_for_demand(0.0, 5.0) == 42.0
