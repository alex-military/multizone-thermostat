"""Shared Phase 12 Hydraulics flow mixins for ConfigFlow and OptionsFlow."""
from __future__ import annotations

from typing import Any
import voluptuous as vol

from homeassistant import config_entries

from ..const import (
    CIRCULATOR_TYPE_ON_OFF,
    CONF_CIRCULATOR_ENTITY,
    CONF_CIRCULATOR_ID,
    CONF_CIRCULATOR_NAME,
    CONF_CIRCULATOR_TYPE,
    CONF_CONDENSATION_SENSOR,
    CONF_DEHUMIDIFIER_ENTITY,
    CONF_MIXER_EMITTER_TYPE,
    CONF_MIXER_HARDWARE_SAFETY_ACK,
    CONF_MIXER_ID,
    CONF_MIXER_MAX_FLOW_TEMP,
    CONF_MIXER_MIN_FLOW_TEMP,
    CONF_MIXER_NAME,
    CONF_MIXER_SETPOINT_ENTITY,
    CONF_MIXER_SUPPLY_SENSOR,
    CONF_MIXER_TYPE,
    CONF_MIXER_VALVE_ENTITY,
    CONF_ZONE_CIRCULATOR_ID,
    CONF_ZONE_MIXING_VALVE_ID,
    CONF_ZONE_NAME,
    DEFAULT_MIXER_MIN_FLOW_C,
    DEFAULT_MIXER_UFH_MAX_FLOW_C,
    EMITTER_TYPE_UNDERFLOOR,
    MIXER_TYPE_MECHANICAL,
)
from .helpers import (
    build_circulator_dict,
    build_mixer_dict,
    flatten_circulator_user_input,
    flatten_hydraulics_prompt_input,
    flatten_mixer_user_input,
)
from .registry_cleanup import cleanup_circulator_registry, cleanup_mixer_registry
from .schemas_hydraulics import (
    get_assign_zone_hydraulics_schema,
    get_circulator_schema,
    get_hydraulics_prompt_schema,
    get_mixer_schema,
    get_options_dew_point_schema,
    get_options_hydraulics_menu_schema,
)
from .validators import validate_circulator_input, validate_mixer_input


def _validate_circulator_submission(
    user_input: dict[str, Any],
    existing_names: list[str],
) -> tuple[dict[str, Any], dict[str, str]]:
    """Flatten and validate a circulator form submission."""
    flat = flatten_circulator_user_input(user_input)
    errors = validate_circulator_input(
        str(flat.get(CONF_CIRCULATOR_NAME) or ""),
        flat.get(CONF_CIRCULATOR_ENTITY),
        existing_names,
        str(flat.get(CONF_CIRCULATOR_TYPE) or CIRCULATOR_TYPE_ON_OFF),
    )
    return flat, errors


def _validate_mixer_submission(
    user_input: dict[str, Any],
    existing_names: list[str],
) -> tuple[dict[str, Any], dict[str, str]]:
    """Flatten and validate a mixing valve form submission."""
    flat = flatten_mixer_user_input(user_input)
    errors = validate_mixer_input(
        str(flat.get(CONF_MIXER_NAME) or ""),
        str(flat.get(CONF_MIXER_TYPE) or MIXER_TYPE_MECHANICAL),
        existing_names,
        float(flat.get(CONF_MIXER_MIN_FLOW_TEMP, DEFAULT_MIXER_MIN_FLOW_C)),
        float(flat.get(CONF_MIXER_MAX_FLOW_TEMP, DEFAULT_MIXER_UFH_MAX_FLOW_C)),
        str(flat.get(CONF_MIXER_EMITTER_TYPE) or EMITTER_TYPE_UNDERFLOOR),
        setpoint_entity=flat.get(CONF_MIXER_SETPOINT_ENTITY),
        hardware_safety_ack=bool(flat.get(CONF_MIXER_HARDWARE_SAFETY_ACK, False)),
        valve_entity=flat.get(CONF_MIXER_VALVE_ENTITY),
        supply_temp_sensor=flat.get(CONF_MIXER_SUPPLY_SENSOR),
    )
    return flat, errors


class HydraulicsConfigFlowMixin:
    """ConfigFlow steps for external circulators, mixing valves & dew-point watchdog."""

    async def async_step_hydraulics(
        self, user_input: dict[str, Any] | None = None
    ) -> config_entries.FlowResult:
        """Step: Optional external circulators, mixing valves & dew-point watchdog (Phase 12)."""
        if user_input is not None:
            flat = flatten_hydraulics_prompt_input(user_input)
            self._want_circulators = bool(flat.get("has_external_circulators", False))
            self._want_mixers = bool(flat.get("has_mixing_valves", False))
            dehum = flat.get(CONF_DEHUMIDIFIER_ENTITY)
            self._dehumidifier_entity = dehum if (dehum and dehum != "none") else None
            cond = flat.get(CONF_CONDENSATION_SENSOR)
            self._condensation_sensor = cond if (cond and cond != "none") else None
            if self._want_circulators:
                return await self.async_step_add_circulator()
            if self._want_mixers:
                return await self.async_step_add_mixer()
            return await self.async_step_confirm()

        return self.async_show_form(
            step_id="hydraulics",
            data_schema=get_hydraulics_prompt_schema(
                has_circulators=self._want_circulators,
                has_mixers=self._want_mixers,
                dehumidifier_entity=self._dehumidifier_entity,
                condensation_sensor=self._condensation_sensor,
            ),
        )

    async def async_step_add_circulator(
        self, user_input: dict[str, Any] | None = None
    ) -> config_entries.FlowResult:
        """Step: Add an external circulator pump."""
        errors: dict[str, str] = {}
        if user_input is not None:
            existing_names = [str(c.get(CONF_CIRCULATOR_NAME) or "") for c in self._circulators]
            flat, errors = _validate_circulator_submission(user_input, existing_names)
            if not errors:
                self._circulators.append(build_circulator_dict(flat))
                if flat.get("add_another", False):
                    return await self.async_step_add_circulator()
                if self._want_mixers:
                    return await self.async_step_add_mixer()
                return await self.async_step_assign_zone_hydraulics()

        return self.async_show_form(
            step_id="add_circulator",
            data_schema=get_circulator_schema(include_add_another=True),
            errors=errors,
            description_placeholders={"count": str(len(self._circulators) + 1)},
        )

    async def async_step_add_mixer(
        self, user_input: dict[str, Any] | None = None
    ) -> config_entries.FlowResult:
        """Step: Add a mixing valve circuit."""
        errors: dict[str, str] = {}
        if user_input is not None:
            existing_names = [str(m.get(CONF_MIXER_NAME) or "") for m in self._mixing_valves]
            flat, errors = _validate_mixer_submission(user_input, existing_names)
            if not errors:
                self._mixing_valves.append(build_mixer_dict(flat))
                if flat.get("add_another", False):
                    return await self.async_step_add_mixer()
                return await self.async_step_assign_zone_hydraulics()

        return self.async_show_form(
            step_id="add_mixer",
            data_schema=get_mixer_schema(include_add_another=True),
            errors=errors,
            description_placeholders={"count": str(len(self._mixing_valves) + 1)},
        )

    async def async_step_assign_zone_hydraulics(
        self, user_input: dict[str, Any] | None = None
    ) -> config_entries.FlowResult:
        """Step: Assign configured circulators and mixing valves to zones."""
        if not self._circulators and not self._mixing_valves:
            return await self.async_step_confirm()

        if user_input is not None:
            for i, z in enumerate(self._zones):
                if self._circulators:
                    val_c = user_input.get(f"zone_circ_{i}")
                    if val_c and val_c != "none":
                        z[CONF_ZONE_CIRCULATOR_ID] = val_c
                    else:
                        z.pop(CONF_ZONE_CIRCULATOR_ID, None)
                if self._mixing_valves:
                    val_m = user_input.get(f"zone_mixer_{i}")
                    if val_m and val_m != "none":
                        z[CONF_ZONE_MIXING_VALVE_ID] = val_m
                    else:
                        z.pop(CONF_ZONE_MIXING_VALVE_ID, None)
            return await self.async_step_confirm()

        return self.async_show_form(
            step_id="assign_zone_hydraulics",
            data_schema=get_assign_zone_hydraulics_schema(
                self._zones, self._circulators, self._mixing_valves
            ),
            description_placeholders={
                "zones_list": ", ".join(
                    f"{i}: {z.get(CONF_ZONE_NAME, 'Zone')}" for i, z in enumerate(self._zones)
                )
            },
        )


class HydraulicsOptionsFlowMixin:
    """OptionsFlow steps for external circulators, mixing valves & dew-point watchdog."""

    async def async_step_manage_hydraulics(
        self, user_input: dict[str, Any] | None = None
    ) -> config_entries.FlowResult:
        """Manage external circulators, mixing valves & dew-point watchdog."""
        if user_input is not None:
            act = user_input.get("hydraulics_action")
            if act == "add_circulator":
                return await self.async_step_add_circulator()
            if act == "edit_circulator":
                return await self.async_step_edit_circulator()
            if act == "remove_circulator":
                return await self.async_step_remove_circulator()
            if act == "add_mixer":
                return await self.async_step_add_mixer()
            if act == "edit_mixer":
                return await self.async_step_edit_mixer()
            if act == "remove_mixer":
                return await self.async_step_remove_mixer()
            if act == "edit_dew_point":
                return await self.async_step_edit_dew_point()

        return self.async_show_form(
            step_id="manage_hydraulics",
            data_schema=get_options_hydraulics_menu_schema(
                bool(self._circulators), bool(self._mixing_valves)
            ),
        )

    async def async_step_add_circulator(
        self, user_input: dict[str, Any] | None = None
    ) -> config_entries.FlowResult:
        """Add an external circulator pump in Options Flow."""
        errors: dict[str, str] = {}
        if user_input is not None:
            existing_names = [str(c.get(CONF_CIRCULATOR_NAME) or "") for c in self._circulators]
            flat, errors = _validate_circulator_submission(user_input, existing_names)
            if not errors:
                self._circulators.append(build_circulator_dict(flat))
                return self._save_options()

        return self.async_show_form(
            step_id="add_circulator",
            data_schema=get_circulator_schema(include_add_another=False),
            errors=errors,
        )

    async def async_step_edit_circulator(
        self, user_input: dict[str, Any] | None = None
    ) -> config_entries.FlowResult:
        """Edit an existing external circulator pump."""
        if not self._circulators:
            return self.async_abort(reason="zone_not_found")
        errors: dict[str, str] = {}

        if self._editing_circulator_id is None:
            if user_input is not None and CONF_CIRCULATOR_ID in user_input:
                self._editing_circulator_id = user_input[CONF_CIRCULATOR_ID]
            else:
                opts = {
                    str(c[CONF_CIRCULATOR_ID]): str(c.get(CONF_CIRCULATOR_NAME) or c[CONF_CIRCULATOR_ID])
                    for c in self._circulators
                }
                return self.async_show_form(
                    step_id="edit_circulator",
                    data_schema=vol.Schema({vol.Required(CONF_CIRCULATOR_ID): vol.In(opts)}),
                )
        elif user_input is not None:
            other_names = [
                str(c.get(CONF_CIRCULATOR_NAME) or "")
                for c in self._circulators
                if c.get(CONF_CIRCULATOR_ID) != self._editing_circulator_id
            ]
            flat, errors = _validate_circulator_submission(user_input, other_names)
            if not errors:
                updated = build_circulator_dict(flat, existing_id=self._editing_circulator_id)
                self._circulators = [
                    updated if c.get(CONF_CIRCULATOR_ID) == self._editing_circulator_id else c
                    for c in self._circulators
                ]
                self._editing_circulator_id = None
                return self._save_options()

        target = next((c for c in self._circulators if c.get(CONF_CIRCULATOR_ID) == self._editing_circulator_id), None)
        if target is None:
            self._editing_circulator_id = None
            return self.async_abort(reason="zone_not_found")
        return self.async_show_form(
            step_id="edit_circulator",
            data_schema=get_circulator_schema(current_data=target, include_add_another=False),
            errors=errors,
        )

    def _cleanup_circulator_registry(self, circulator_id: str) -> None:
        cleanup_circulator_registry(self.hass, self.config_entry.entry_id, circulator_id)

    async def async_step_remove_circulator(
        self, user_input: dict[str, Any] | None = None
    ) -> config_entries.FlowResult:
        """Remove an external circulator and unassign it from all zones."""
        if not self._circulators:
            return self.async_abort(reason="zone_not_found")
        opts = {
            str(c[CONF_CIRCULATOR_ID]): str(c.get(CONF_CIRCULATOR_NAME) or c[CONF_CIRCULATOR_ID])
            for c in self._circulators
        }
        if user_input is not None and CONF_CIRCULATOR_ID in user_input:
            cid = user_input[CONF_CIRCULATOR_ID]
            self._circulators = [c for c in self._circulators if c.get(CONF_CIRCULATOR_ID) != cid]
            for z in self._zones:
                if z.get(CONF_ZONE_CIRCULATOR_ID) == cid:
                    z.pop(CONF_ZONE_CIRCULATOR_ID, None)
            self._cleanup_circulator_registry(cid)
            return self._save_options()

        return self.async_show_form(
            step_id="remove_circulator",
            data_schema=vol.Schema({vol.Required(CONF_CIRCULATOR_ID): vol.In(opts)}),
        )

    async def async_step_add_mixer(
        self, user_input: dict[str, Any] | None = None
    ) -> config_entries.FlowResult:
        """Add a mixing valve circuit in Options Flow."""
        errors: dict[str, str] = {}
        if user_input is not None:
            existing_names = [str(m.get(CONF_MIXER_NAME) or "") for m in self._mixing_valves]
            flat, errors = _validate_mixer_submission(user_input, existing_names)
            if not errors:
                self._mixing_valves.append(build_mixer_dict(flat))
                return self._save_options()

        return self.async_show_form(
            step_id="add_mixer",
            data_schema=get_mixer_schema(include_add_another=False),
            errors=errors,
        )

    async def async_step_edit_mixer(
        self, user_input: dict[str, Any] | None = None
    ) -> config_entries.FlowResult:
        """Edit an existing mixing valve circuit."""
        if not self._mixing_valves:
            return self.async_abort(reason="zone_not_found")
        errors: dict[str, str] = {}

        if self._editing_mixer_id is None:
            if user_input is not None and CONF_MIXER_ID in user_input:
                self._editing_mixer_id = user_input[CONF_MIXER_ID]
            else:
                opts = {
                    str(m[CONF_MIXER_ID]): str(m.get(CONF_MIXER_NAME) or m[CONF_MIXER_ID])
                    for m in self._mixing_valves
                }
                return self.async_show_form(
                    step_id="edit_mixer",
                    data_schema=vol.Schema({vol.Required(CONF_MIXER_ID): vol.In(opts)}),
                )
        elif user_input is not None:
            other_names = [
                str(m.get(CONF_MIXER_NAME) or "")
                for m in self._mixing_valves
                if m.get(CONF_MIXER_ID) != self._editing_mixer_id
            ]
            flat, errors = _validate_mixer_submission(user_input, other_names)
            if not errors:
                updated = build_mixer_dict(flat, existing_id=self._editing_mixer_id)
                self._mixing_valves = [
                    updated if m.get(CONF_MIXER_ID) == self._editing_mixer_id else m
                    for m in self._mixing_valves
                ]
                self._editing_mixer_id = None
                return self._save_options()

        target = next((m for m in self._mixing_valves if m.get(CONF_MIXER_ID) == self._editing_mixer_id), None)
        if target is None:
            self._editing_mixer_id = None
            return self.async_abort(reason="zone_not_found")
        return self.async_show_form(
            step_id="edit_mixer",
            data_schema=get_mixer_schema(current_data=target, include_add_another=False),
            errors=errors,
        )

    def _cleanup_mixer_registry(self, mixer_id: str) -> None:
        cleanup_mixer_registry(self.hass, self.config_entry.entry_id, mixer_id)

    async def async_step_remove_mixer(
        self, user_input: dict[str, Any] | None = None
    ) -> config_entries.FlowResult:
        """Remove a mixing valve and unassign it from all zones."""
        if not self._mixing_valves:
            return self.async_abort(reason="zone_not_found")
        opts = {
            str(m[CONF_MIXER_ID]): str(m.get(CONF_MIXER_NAME) or m[CONF_MIXER_ID])
            for m in self._mixing_valves
        }
        if user_input is not None and CONF_MIXER_ID in user_input:
            mid = user_input[CONF_MIXER_ID]
            self._mixing_valves = [m for m in self._mixing_valves if m.get(CONF_MIXER_ID) != mid]
            for z in self._zones:
                if z.get(CONF_ZONE_MIXING_VALVE_ID) == mid:
                    z.pop(CONF_ZONE_MIXING_VALVE_ID, None)
            self._cleanup_mixer_registry(mid)
            return self._save_options()

        return self.async_show_form(
            step_id="remove_mixer",
            data_schema=vol.Schema({vol.Required(CONF_MIXER_ID): vol.In(opts)}),
        )

    async def async_step_edit_dew_point(
        self, user_input: dict[str, Any] | None = None
    ) -> config_entries.FlowResult:
        """Edit global dew-point watchdog & dehumidifier settings."""
        if user_input is not None:
            dehum = user_input.get(CONF_DEHUMIDIFIER_ENTITY)
            self._dehumidifier_entity = dehum if (dehum and dehum != "none") else None
            cond = user_input.get(CONF_CONDENSATION_SENSOR)
            self._condensation_sensor = cond if (cond and cond != "none") else None
            return self._save_options()

        return self.async_show_form(
            step_id="edit_dew_point",
            data_schema=get_options_dew_point_schema(
                self._dehumidifier_entity, self._condensation_sensor
            ),
        )
