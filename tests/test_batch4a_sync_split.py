"""Unit tests for Batch 4a split: sync/ domain mixins."""
from __future__ import annotations

from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest

from custom_components.multizone_thermostat.const import (
    EMITTER_TYPE_RADIATOR,
    TRV_CALIB_MODE_AUTO,
    TRV_CALIB_MODE_DISABLED,
    TRV_CALIB_MODE_EXTERNAL,
    TRV_CALIB_MODE_OFFSET,
    VALVE_SCALE_PERCENT,
)
from custom_components.multizone_thermostat.sync import (
    ProportionalValveSyncMixin,
    SwitchPwmSyncMixin,
    TrvCalibrationMixin,
    TrvSyncMixin,
)
from custom_components.multizone_thermostat.sync_manager import (
    EMITTER_PWM_INTERVALS,
    ZoneSyncManager,
)


def test_zone_sync_manager_inherits_all_mixins() -> None:
    """Verify MRO, preserved constants, and method alias."""
    mro = ZoneSyncManager.__mro__
    assert TrvCalibrationMixin in mro
    assert TrvSyncMixin in mro
    assert SwitchPwmSyncMixin in mro
    assert ProportionalValveSyncMixin in mro
    assert EMITTER_PWM_INTERVALS[EMITTER_TYPE_RADIATOR] == 900.0
    assert ZoneSyncManager.async_sync_valves is ZoneSyncManager.async_sync_proportional_valves


def test_resolve_calibration_mode_mixin() -> None:
    """Verify TrvCalibrationMixin resolves offset, external, and disabled modes."""
    hass = SimpleNamespace(states=SimpleNamespace(get=lambda _eid: None))
    coord = SimpleNamespace(_min_cycle_on=5, _min_cycle_off=5)
    mgr = ZoneSyncManager(
        hass,
        coord,
        "Living",
        "climate.living",
        ["climate.trv_1"],
        [],
        {"climate.trv_1": "number.trv_ext"},
        calibration_mode=TRV_CALIB_MODE_AUTO,
    )
    assert mgr.resolve_calibration_mode("number.trv_external_temp", None) == TRV_CALIB_MODE_EXTERNAL
    assert mgr.resolve_calibration_mode("number.trv_local_calibration", None) == TRV_CALIB_MODE_OFFSET
    ext_by_bounds = SimpleNamespace(attributes={"min": 0.0, "max": 40.0})
    assert mgr.resolve_calibration_mode("number.trv_sensor", ext_by_bounds) == TRV_CALIB_MODE_EXTERNAL

    mgr._calibration_mode = TRV_CALIB_MODE_DISABLED
    assert mgr.resolve_calibration_mode("number.trv_external_temp", ext_by_bounds) == TRV_CALIB_MODE_DISABLED


@pytest.mark.asyncio
async def test_proportional_valve_inversion_and_deadband_mixin() -> None:
    """Verify ProportionalValveSyncMixin handles inversion and deadband filtering."""
    calls: list[tuple[str, str, dict]] = []

    async def _call(domain: str, service: str, data: dict, context=None):
        calls.append((domain, service, dict(data)))

    st = SimpleNamespace(state="20.0", attributes={})
    hass = SimpleNamespace(
        states=SimpleNamespace(get=lambda eid: st if eid == "number.valve_1" else None),
        services=SimpleNamespace(async_call=AsyncMock(side_effect=_call)),
    )
    demand_box = {"val": 30.0}
    coord = SimpleNamespace(
        _min_cycle_on=5,
        _min_cycle_off=5,
        get_master_state=lambda: True,
        get_zone_mode=lambda _cid: "primary",
        get_zone_demand=lambda _cid: demand_box["val"],
        enable_heat_pump=False,
        heat_pump_cooling=False,
    )
    mgr = ZoneSyncManager(
        hass,
        coord,
        "Bath",
        "climate.bath",
        [],
        [],
        {},
        valves=["number.valve_1"],
        valve_scale=VALVE_SCALE_PERCENT,
        invert_valve=True,
    )
    await mgr.async_sync_proportional_valves("heat")
    assert calls[-1][2]["value"] == 70.0

    # Small change inside 0.5% deadband -> suppressed
    calls.clear()
    st.state = "70.0"
    demand_box["val"] = 30.2
    await mgr.async_sync_proportional_valves("heat")
    assert calls == []
