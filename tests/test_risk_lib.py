import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from risk_lib import band, likelihood, rating, wilson


@pytest.mark.parametrize(
    ("rate", "expected"),
    [(0.0, 1), (0.0099, 1), (0.01, 2), (0.05, 3), (0.15, 4), (0.35, 5), (1.0, 5)],
)
def test_band_boundaries(rate, expected):
    assert band(rate) == expected


@pytest.mark.parametrize("rate", [-0.01, 1.01, float("nan"), float("inf"), True, "0.1"])
def test_band_rejects_invalid_rates(rate):
    with pytest.raises(ValueError):
        band(rate)


@pytest.mark.parametrize(
    ("failures", "trials"),
    [(-1, 5), (6, 5), (1, 0), (1.5, 5), (True, 5)],
)
def test_wilson_rejects_invalid_counts(failures, trials):
    with pytest.raises(ValueError):
        wilson(failures, trials)


def test_likelihood_rejects_small_measured_sample_without_manual_rating():
    with pytest.raises(ValueError):
        likelihood({"failures": 1, "trials": 2})


def test_likelihood_measured_sample_returns_confidence_interval():
    result = likelihood({"failures": 2, "trials": 20})
    assert result["kind"] == "measured"
    assert 1 <= result["point"] <= 5
    assert 1 <= result["conservative"] <= 5


@pytest.mark.parametrize("value", [0, 6, True, 2.5, "3"])
def test_likelihood_rejects_invalid_manual_rating(value):
    with pytest.raises(ValueError):
        likelihood({"likelihood": value})


def test_likelihood_accepts_valid_manual_rating():
    result = likelihood({"likelihood": 3, "type": "judgment"})
    assert result["point"] == 3
    assert result["conservative"] == 3


@pytest.mark.parametrize(
    ("score", "expected"),
    [(0, "Low"), (4, "Low"), (5, "Medium"), (10, "High"), (15, "Critical")],
)
def test_rating_boundaries(score, expected):
    assert rating(score) == expected
