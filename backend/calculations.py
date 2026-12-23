"""Validated calculation functions shared by the SmartLab API and clients."""

from __future__ import annotations

from __future__ import annotations

import math
from typing import Any


def calculate_buffer(
    *, target_ph: float, pka: float, concentration_mm: float, volume_ml: float,
    acid_mw: float, base_mw: float,
) -> dict[str, Any]:
    _bounded("target_ph", target_ph, 0, 14)
    _bounded("pka", pka, 0, 14)
    _positive("concentration_mm", concentration_mm)
    _positive("volume_ml", volume_ml)
    _positive("acid_mw", acid_mw)
    _positive("base_mw", base_mw)
    ratio = 10 ** (target_ph - pka)
    acid_fraction = 1 / (1 + ratio)
    base_fraction = ratio / (1 + ratio)
    total_mol = concentration_mm * volume_ml / 1_000_000
    return {
        "base_to_acid_ratio": ratio,
        "acid_fraction": acid_fraction,
        "base_fraction": base_fraction,
        "acid_amount_mmol": total_mol * acid_fraction * 1000,
        "base_amount_mmol": total_mol * base_fraction * 1000,
        "acid_mass_g": total_mol * acid_fraction * acid_mw,
        "base_mass_g": total_mol * base_fraction * base_mw,
    }


CONVERSIONS = {
    "Mass": {"mg → g": ("mg", "g", .001), "g → mg": ("g", "mg", 1000), "g → kg": ("g", "kg", .001), "kg → g": ("kg", "g", 1000)},
    "Volume": {"µL → mL": ("µL", "mL", .001), "mL → µL": ("mL", "µL", 1000), "mL → L": ("mL", "L", .001), "L → mL": ("L", "mL", 1000)},
    "Length": {"mm → cm": ("mm", "cm", .1), "cm → mm": ("cm", "mm", 10), "cm → m": ("cm", "m", .01), "m → cm": ("m", "cm", 100)},
    "Amount": {"µmol → mmol": ("µmol", "mmol", .001), "mmol → µmol": ("mmol", "µmol", 1000), "mmol → mol": ("mmol", "mol", .001), "mol → mmol": ("mol", "mmol", 1000)},
    "Concentration": {"µM → mM": ("µM", "mM", .001), "mM → µM": ("mM", "µM", 1000), "mM → M": ("mM", "M", .001), "M → mM": ("M", "mM", 1000)},
}


def convert_units(*, category: str, conversion: str, value: float) -> dict[str, Any]:
    if not math.isfinite(value):
        raise ValueError("value must be finite")
    try:
        source, target, factor = CONVERSIONS[category][conversion]
    except KeyError as exc:
        raise ValueError("unsupported category or conversion") from exc
    return {"category": category, "conversion": conversion, "source_unit": source,
            "target_unit": target, "value": value, "factor": factor, "result": value * factor}


def calculate_media(*, concentration_g_l: float, volume_l: float) -> dict[str, float]:
    _positive("concentration_g_l", concentration_g_l)
    _positive("volume_l", volume_l)
    return {"concentration_g_l": concentration_g_l, "volume_l": volume_l,
            "required_mass_g": concentration_g_l * volume_l}


def simulate_growth(*, initial_od: float, maximum_od: float, growth_rate: float,
                    duration_hours: float, interval_hours: float, glucose_g_l: float) -> dict[str, Any]:
    _positive("initial_od", initial_od)
    _positive("maximum_od", maximum_od)
    if initial_od >= maximum_od:
        raise ValueError("initial_od must be lower than maximum_od")
    _positive("growth_rate", growth_rate)
    _positive("duration_hours", duration_hours)
    _positive("interval_hours", interval_hours)
    if duration_hours > 240:
        raise ValueError("duration_hours must not exceed 240")
    if glucose_g_l < 0 or not math.isfinite(glucose_g_l):
        raise ValueError("glucose_g_l must be finite and non-negative")
    steps = min(1000, int(duration_hours / interval_hours) + 1)
    times = [min(i * interval_hours, duration_hours) for i in range(steps)]
    if not times or times[-1] < duration_hours:
        times.append(duration_hours)
    points = [{"time_hours": t, "od600": maximum_od / (1 + ((maximum_od - initial_od) / initial_od) * math.exp(-growth_rate * t)),
               "glucose_g_l": glucose_g_l} for t in times]
    return {"points": points, "final_od": points[-1]["od600"]}


def _positive(name: str, value: float) -> None:
    if not math.isfinite(value) or value <= 0:
        raise ValueError(f"{name} must be finite and greater than zero")


def _bounded(name: str, value: float, minimum: float, maximum: float) -> None:
    if not math.isfinite(value) or not minimum <= value <= maximum:
        raise ValueError(f"{name} must be between {minimum} and {maximum}")
