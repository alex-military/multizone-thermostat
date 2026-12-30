"""Curva climatica per il calcolo deterministico della temperatura di mandata.

Unifica la compensazione climatica in un unico componente di dominio puro,
eliminando le doppie compensazioni concorrenti tra stanze e generatori.
Supporta parametri dedicati per emettitore:
  - Radiatori (esponente 1.3, T_min 35°C, T_max 70°C)
  - Pavimento radiante (esponente 1.1, T_min 25°C, T_max 40°C)
  - Ventilconvettori (esponente 1.0, T_min 42°C, T_max 55°C)
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any

EMITTER_RADIATOR = "radiator"
EMITTER_UNDERFLOOR = "underfloor"
EMITTER_FANCOIL = "fancoil"
UNDERFLOOR_MAX_FLOW_TEMP = 40.0
NOMINAL_DEMAND_PIVOT = 0.5  # 50% demand = steady-state climatic equilibrium ceiling(t_out)

EMITTER_PRESETS: dict[str, dict[str, float]] = {
    EMITTER_RADIATOR: {
        "t_min": 35.0,
        "t_max": 70.0,
        "exponent": 1.3,
        "default_curve": 1.2,
        "boost_headroom": 10.0,
    },
    EMITTER_UNDERFLOOR: {
        "t_min": 25.0,
        "t_max": 40.0,
        "exponent": 1.1,
        "default_curve": 0.6,
        "boost_headroom": 5.0,
    },
    EMITTER_FANCOIL: {
        "t_min": 42.0,
        "t_max": 55.0,
        "exponent": 1.0,
        "default_curve": 1.0,
        "boost_headroom": 8.0,
    },
}


def _clamp(v: float, lo: float, hi: float) -> float:
    return max(lo, min(hi, v))


@dataclass(frozen=True)
class FlowCurve:
    """Modello matematico puro per la curva climatica."""

    t_min: float = 35.0          # mandata minima
    t_max: float = 75.0          # mandata alla temperatura esterna di progetto
    t_room_ref: float = 20.0     # temperatura ambiente di riferimento
    t_out_design: float = -5.0   # esterna di progetto della zona climatica
    exponent: float = 1.3        # ~1.3 radiatori, ~1.1 pavimento, ~1.0 fancoil
    curve_multiplier: float = 1.0  # Moltiplicatore pendenza (slider weather_curve)
    boost_headroom: float = 10.0 # Margine extra sopra la curva climatica per recuperi (50-100% domanda)

    def __post_init__(self) -> None:
        if self.t_min >= self.t_max:
            raise ValueError("t_min deve essere < t_max")
        if self.t_out_design >= self.t_room_ref:
            raise ValueError("t_out_design deve essere < t_room_ref")
        if self.exponent <= 0:
            raise ValueError("exponent deve essere > 0")

    def ceiling(self, t_out: float | None) -> float:
        """Mandata massima ammessa con questa temperatura esterna."""
        if t_out is None or self.curve_multiplier <= 0.0:
            # Sonda assente o curva disabilitata: tetto fisso tradizionale
            return self.t_max

        dt = self.t_room_ref - t_out
        if dt <= 0:
            return self.t_min

        base_ratio = dt / (self.t_room_ref - self.t_out_design)
        ratio = base_ratio * self.curve_multiplier
        flow = self.t_room_ref + (self.t_max - self.t_room_ref) * (ratio ** (1.0 / self.exponent))
        return _clamp(flow, self.t_min, self.t_max)

    def flow_for_demand(self, demand_pct: float, t_out: float | None) -> float:
        """Mandata richiesta con compensazione climatica room-compensated.

        - A domanda 0%: t_min.
        - Senza sonda esterna o curva disabilitata: mappatura lineare t_min..t_max.
        - Con curva attiva:
          - 0%..50%: modula da t_min al punto di equilibrio climatico ceiling(t_out).
          - 50%..100%: margine di recupero controllato fino a min(t_max, ceiling + boost_headroom).
        """
        d = _clamp(demand_pct, 0.0, 100.0) / 100.0
        if d <= 0.0:
            return round(self.t_min, 1)
        if t_out is None or self.curve_multiplier <= 0.0:
            return round(self.t_min + d * (self.t_max - self.t_min), 1)
        t_curve = self.ceiling(t_out)
        t_boost = min(self.t_max, t_curve + max(0.0, self.boost_headroom))
        if d <= NOMINAL_DEMAND_PIVOT:
            flow = self.t_min + (d / NOMINAL_DEMAND_PIVOT) * (t_curve - self.t_min)
        else:
            flow = t_curve + ((d - NOMINAL_DEMAND_PIVOT) / (1.0 - NOMINAL_DEMAND_PIVOT)) * (t_boost - t_curve)
        return round(flow, 1)


def create_flow_curve_for_emitter(
    emitter_type: str = EMITTER_RADIATOR,
    t_min: float | None = None,
    t_max: float | None = None,
    curve_multiplier: float = 1.0,
    has_mixing_valve: bool = False,
    is_mixed_underfloor: bool = False,
    t_out_design: float = -5.0,
) -> FlowCurve:
    """Factory helper per costruire una FlowCurve calibrata sull'emettitore."""
    preset = EMITTER_PRESETS.get(emitter_type, EMITTER_PRESETS[EMITTER_RADIATOR])
    eff_min = t_min if t_min is not None else preset["t_min"]
    eff_max = t_max if t_max is not None else preset["t_max"]
    eff_exp = preset["exponent"]
    eff_headroom = preset["boost_headroom"]

    # Se l'emettitore è a bassa temperatura (es. pavimento radiante),
    # clampiamo t_max al tetto fisico dell'emettitore (40°C), a meno che
    # non ci sia una valvola miscelatrice dedicata a valle dell'impianto centrale.
    if emitter_type == EMITTER_UNDERFLOOR and not has_mixing_valve:
        eff_max = min(eff_max, preset["t_max"])
        eff_min = min(eff_min, eff_max - 5.0)

    # Se l'impianto è misto con pavimento e senza valvola miscelatrice,
    # la mandata centrale non può mai superare i 40°C del pavimento!
    if is_mixed_underfloor and not has_mixing_valve:
        eff_max = min(eff_max, UNDERFLOOR_MAX_FLOW_TEMP)
        eff_headroom = min(eff_headroom, EMITTER_PRESETS[EMITTER_UNDERFLOOR]["boost_headroom"])

    # Assicura validità dei limiti
    if eff_min >= eff_max:
        eff_min = eff_max - 5.0

    return FlowCurve(
        t_min=eff_min,
        t_max=eff_max,
        exponent=eff_exp,
        curve_multiplier=max(0.0, curve_multiplier),
        t_out_design=t_out_design,
        boost_headroom=eff_headroom,
    )
