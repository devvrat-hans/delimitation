"""Shared paths and fixed experiment parameters.

Every parameter that shapes a plan is fixed here, *before* any vote data is
loaded, so the neutral phase cannot be tuned to an electoral outcome.
"""
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
RAW = ROOT / "data" / "raw"
REF = ROOT / "data" / "reference"
PROCESSED = ROOT / "data" / "processed"
OUTPUTS = ROOT / "outputs"

# Projected CRS used for all geometry work (WGS 84 / India NSF LCC, metres).
CRS_M = 7755
CRS_LL = 4326

# Seat scenarios. "bill2026" = Constitution (132nd Amendment) Bill, 2026:
# every state/UT's current seats x 1.5, odd counts rounded up (543 -> 824).
SCENARIOS = {
    "s543": "seats_2024",
    "s824": "seats_bill2026",
}

# Every constituency must be within +/-10% of its state's ideal population
# (state 2011 population / seats). This is the band commonly cited for the
# 2002-08 Delimitation Commission's assembly constituencies.
POP_TOL = 0.10

# Building blocks ("units"): each assembly constituency (AC) is cut into
# population-balanced pieces so that a new constituency is made of roughly
# UNITS_PER_SEAT_824 pieces in the 824-seat scenario (~1.5x that at 543).
UNITS_PER_SEAT_824 = 16

# Three independent rounds, each with its own random seed (user request).
ROUND_SEEDS = {1: 20261207, 2: 1131, 3: 777}


def states() -> pd.DataFrame:
    return pd.read_csv(REF / "states.csv")


def seats(scenario: str) -> dict:
    col = SCENARIOS[scenario]
    s = states()
    return dict(zip(s.code, s[col]))
