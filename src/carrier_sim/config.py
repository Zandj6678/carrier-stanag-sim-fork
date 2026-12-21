"""Immutable simulation configuration (single source of truth for constants)."""

from __future__ import annotations

import math
from dataclasses import dataclass

NM = 1852.0  # metres in one nautical mile


@dataclass(frozen=True)
class SimConfig:
    """Tunable constants for the dry-run flight model and the carrier deck.

    Defaults describe a 3.5 deg glideslope onto a 100 m angled-deck segment
    with 12 m/s wind over deck.  Everything is SI unless the name says
    otherwise.
    """

    # --- time -------------------------------------------------------------
    dt: float = 0.05
    time_scale: float = 20.0
    telemetry_hz: float = 2.0

    # --- carrier / deck ---------------------------------------------------
    deck_altitude: float = 20.0
    deck_x_min: float = -100.0
    deck_x_max: float = 100.0
    deck_half_width: float = 14.0
    touchdown_aim_x: float = 30.0
    touchdown_zone: tuple[float, float] = (0.0, 60.0)
    arresting_wires_x: tuple[float, float, float] = (10.0, 30.0, 50.0)
    lineup_half_width: float = 8.0
    carrier_lat_deg: float = 0.0
    carrier_lon_deg: float = 0.0

    # --- approach / landing ----------------------------------------------
    glideslope_deg: float = 3.5
    max_touchdown_sink: float = 4.5
    crash_sink: float = 9.0
    max_descent_rate: float = 7.0
    approach_airspeed: float = 65.0
    wind_over_deck: float = 12.0
    pattern_altitude: float = 300.0
    catapult_end_speed: float = 75.0
    # Arresting-gear deceleration: ~3.6 g, stops a 53 m/s rollout in ~40 m so the
    # aircraft remains on the angled-deck segment even from a late touchdown.
    rollout_decel: float = 35.0
    clearance_max_range_nm: float = 5.0
    clearance_max_lateral_deg: float = 20.0
    clearance_max_offset: float = 50.0

    # --- CASE I pattern ---------------------------------------------------
    pattern_initial_range_nm: float = 2.5
    pattern_initial_altitude: float = 244.0  # MSL, ~735 ft AGL (deck +20 m)
    pattern_downwind_altitude: float = 203.0  # MSL, ~600 ft AGL
    pattern_final_altitude: float = 111.0  # MSL at 0.8 NM capture
    pattern_abm_nm: float = 0.8  # downwind abeam distance
    pattern_initial_speed: float = 180.0
    pattern_break_speed: float = 120.0
    pattern_downwind_speed: float = 70.0
    pattern_final_speed: float = 65.0
    # Turn radii are chosen so the final turn diameter roughly matches the
    # break-out lateral offset: the aircraft rolls out near the centreline and
    # the normal localizer can establish it before the 3/4 NM gate (rather than
    # relying on an unrealistic large crab angle).
    pattern_break_turn_rate_deg_s: float = 8.0
    pattern_final_turn_rate_deg_s: float = 4.0

    # --- LSO (landing signal officer) -------------------------------------
    lso_gate_nm: float = 0.75
    lso_call_interval: float = 2.0
    lso_glideslope_tolerance_m: float = 15.0
    lso_lineup_tolerance_m: float = 8.0
    lso_speed_tolerance: float = 4.0

    def __post_init__(self) -> None:
        if self.dt <= 0:
            raise ValueError("dt must be positive")
        if self.time_scale <= 0:
            raise ValueError("time_scale must be positive")
        if self.telemetry_hz <= 0:
            raise ValueError("telemetry_hz must be positive")
        if self.deck_x_min >= self.deck_x_max:
            raise ValueError("deck_x_min must be < deck_x_max")
        if self.deck_half_width <= 0 or self.lineup_half_width <= 0:
            raise ValueError("deck/lineup widths must be positive")
        if self.lineup_half_width > self.deck_half_width:
            raise ValueError("lineup_half_width must be <= deck_half_width")
        low, high = self.touchdown_zone
        if not (self.deck_x_min <= low < high <= self.deck_x_max):
            raise ValueError("touchdown_zone must lie inside the deck")
        if not (0.0 < self.glideslope_deg < 10.0):
            raise ValueError("glideslope_deg must be in (0, 10)")
        if not (0.0 < self.max_touchdown_sink < self.crash_sink):
            raise ValueError("require 0 < max_touchdown_sink < crash_sink")
        if not (0.0 < self.max_descent_rate):
            raise ValueError("max_descent_rate must be positive")
        if not (0.0 < self.wind_over_deck < self.approach_airspeed):
            raise ValueError("wind_over_deck must be below approach_airspeed")
        if self.catapult_end_speed <= 0 or self.rollout_decel <= 0:
            raise ValueError("catapult_end_speed and rollout_decel must be positive")

        # CASE I pattern geometry.
        if self.pattern_initial_range_nm <= 0 or self.pattern_abm_nm <= 0:
            raise ValueError("pattern ranges must be positive")
        pattern_speeds = (
            self.pattern_initial_speed,
            self.pattern_break_speed,
            self.pattern_downwind_speed,
            self.pattern_final_speed,
        )
        if any(speed <= 0 for speed in pattern_speeds):
            raise ValueError("pattern speeds must be positive")
        if (
            self.pattern_break_turn_rate_deg_s <= 0
            or self.pattern_final_turn_rate_deg_s <= 0
        ):
            raise ValueError("pattern turn rates must be positive")
        if not (
            self.pattern_final_altitude
            < self.pattern_downwind_altitude
            < self.pattern_initial_altitude
        ):
            raise ValueError(
                "require pattern_final_altitude < pattern_downwind_altitude "
                "< pattern_initial_altitude"
            )
        if not (0.0 < self.lso_gate_nm < self.pattern_abm_nm):
            raise ValueError("require 0 < lso_gate_nm < pattern_abm_nm")
        if self.lso_call_interval <= 0:
            raise ValueError("lso_call_interval must be positive")
        if (
            self.lso_glideslope_tolerance_m <= 0
            or self.lso_lineup_tolerance_m <= 0
            or self.lso_speed_tolerance <= 0
        ):
            raise ValueError("LSO tolerances must be positive")
        # The capture altitude must sit on the 3.5 deg glideslope at the
        # abeam distance so the groove hand-off is seamless.
        glide_at_abm = self.deck_altitude + math.tan(
            math.radians(self.glideslope_deg)
        ) * self.pattern_abm_nm * NM
        if abs(self.pattern_final_altitude - glide_at_abm) > 1.0:
            raise ValueError(
                "pattern_final_altitude must match the glideslope altitude at "
                f"the abeam distance ({glide_at_abm:.2f} m)"
            )

    @property
    def telemetry_interval(self) -> float:
        return 1.0 / self.telemetry_hz
