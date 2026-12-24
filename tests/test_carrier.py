"""Tests for the CarrierOps deck / clearance state machine."""

from __future__ import annotations

import math

import pytest

from carrier_sim.config import NM, SimConfig
from carrier_sim.flight.carrier import CarrierOps
from carrier_sim.messages import Clearance, DeckState


@pytest.fixture()
def config() -> SimConfig:
    return SimConfig(time_scale=1.0)


@pytest.fixture()
def ops(config: SimConfig) -> CarrierOps:
    return CarrierOps(config)


def test_initial_state(ops: CarrierOps) -> None:
    assert ops.deck_state is DeckState.CLEAR
    assert ops.clearance is Clearance.NONE


def test_state_setters(ops: CarrierOps) -> None:
    ops.set_busy()
    assert ops.deck_state is DeckState.BUSY
    ops.set_clear()
    assert ops.deck_state is DeckState.CLEAR
    ops.clear_clearance()
    assert ops.clearance is Clearance.NONE


def test_reset(ops: CarrierOps) -> None:
    ops.set_busy()
    ops.evaluate_request(range_m=100.0, lateral_m=0.0, heading_deg=90.0)
    assert ops.deck_state is DeckState.BUSY
    ops.reset()
    assert ops.deck_state is DeckState.CLEAR
    assert ops.clearance is Clearance.NONE


def test_grant_in_range(ops: CarrierOps) -> None:
    result, reason = ops.evaluate_request(
        range_m=3.0 * NM, lateral_m=0.0, heading_deg=90.0
    )
    assert result is Clearance.GRANTED
    assert reason == "cleared"
    assert ops.clearance is Clearance.GRANTED


def test_grant_at_range_limit(ops: CarrierOps) -> None:
    limit = ops.config.clearance_max_range_nm * NM
    result, _ = ops.evaluate_request(range_m=limit, lateral_m=0.0, heading_deg=90.0)
    assert result is Clearance.GRANTED


def test_deny_out_of_range(ops: CarrierOps) -> None:
    result, reason = ops.evaluate_request(
        range_m=8.0 * NM, lateral_m=0.0, heading_deg=90.0
    )
    assert result is Clearance.DENIED
    assert reason == "out of range"
    assert ops.clearance is Clearance.DENIED


def test_deny_lateral_offset(ops: CarrierOps) -> None:
    result, reason = ops.evaluate_request(
        range_m=2.0 * NM, lateral_m=60.0, heading_deg=90.0
    )
    assert result is Clearance.DENIED
    assert reason == "lateral offset"


def test_deny_negative_lateral_offset(ops: CarrierOps) -> None:
    result, reason = ops.evaluate_request(
        range_m=2.0 * NM, lateral_m=-60.0, heading_deg=90.0
    )
    assert result is Clearance.DENIED
    assert reason == "lateral offset"


def test_deny_heading_error(ops: CarrierOps) -> None:
    result, reason = ops.evaluate_request(
        range_m=2.0 * NM, lateral_m=0.0, heading_deg=115.0
    )
    assert result is Clearance.DENIED
    assert reason == "heading error"


def test_heading_wraps(ops: CarrierOps) -> None:
    # 450 deg == 90 deg, so this is lined up.
    result, _ = ops.evaluate_request(
        range_m=2.0 * NM, lateral_m=0.0, heading_deg=450.0
    )
    assert result is Clearance.GRANTED
    # 270 deg is 180 deg away from 90 -> rejected.
    result, reason = ops.evaluate_request(
        range_m=2.0 * NM, lateral_m=0.0, heading_deg=270.0
    )
    assert result is Clearance.DENIED
    assert reason == "heading error"


def test_deny_deck_busy(ops: CarrierOps) -> None:
    ops.set_busy()
    result, reason = ops.evaluate_request(
        range_m=2.0 * NM, lateral_m=0.0, heading_deg=90.0
    )
    assert result is Clearance.DENIED
    assert reason == "deck busy"


def test_denial_order_range_first(ops: CarrierOps) -> None:
    # Out of range checks first, even with bad lateral/heading.
    ops.set_busy()
    result, reason = ops.evaluate_request(
        range_m=9.0 * NM, lateral_m=100.0, heading_deg=10.0
    )
    assert result is Clearance.DENIED
    assert reason == "out of range"


def test_evaluate_updates_clearance(ops: CarrierOps) -> None:
    ops.evaluate_request(range_m=2.0 * NM, lateral_m=0.0, heading_deg=90.0)
    assert ops.clearance is Clearance.GRANTED
    ops.evaluate_request(range_m=20.0 * NM, lateral_m=0.0, heading_deg=90.0)
    assert ops.clearance is Clearance.DENIED


def test_invalid_inputs(ops: CarrierOps) -> None:
    with pytest.raises(ValueError):
        ops.evaluate_request(range_m=math.nan, lateral_m=0.0, heading_deg=90.0)
    with pytest.raises(ValueError):
        ops.evaluate_request(range_m=100.0, lateral_m=0.0, heading_deg=math.inf)
    with pytest.raises(ValueError):
        ops.evaluate_request(  # type: ignore[arg-type]
            range_m="far", lateral_m=0.0, heading_deg=90.0
        )
