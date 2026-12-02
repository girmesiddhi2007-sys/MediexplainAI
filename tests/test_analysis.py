import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.extraction import ExtractedTest
from modules.analysis import classify, STATUS_LOW, STATUS_NORMAL, STATUS_HIGH, STATUS_UNKNOWN


def _t(value, low, high):
    return ExtractedTest(
        test_name="Test", value=value, unit="mg/dL",
        reference_low=low, reference_high=high, reference_text=f"{low}-{high}",
    )


def test_low():
    assert classify(_t(5, 10, 20)).status == STATUS_LOW


def test_normal():
    assert classify(_t(15, 10, 20)).status == STATUS_NORMAL


def test_high():
    assert classify(_t(25, 10, 20)).status == STATUS_HIGH


def test_boundary_values_are_normal():
    assert classify(_t(10, 10, 20)).status == STATUS_NORMAL
    assert classify(_t(20, 10, 20)).status == STATUS_NORMAL


def test_missing_range_is_unknown():
    t = ExtractedTest(test_name="Test", value=5, unit="", reference_low=None, reference_high=None, reference_text="?")
    assert classify(t).status == STATUS_UNKNOWN


def test_missing_value_is_unknown():
    t = ExtractedTest(test_name="Test", value=None, unit="", reference_low=1, reference_high=2, reference_text="1-2")
    assert classify(t).status == STATUS_UNKNOWN


if __name__ == "__main__":
    test_low()
    test_normal()
    test_high()
    test_boundary_values_are_normal()
    test_missing_range_is_unknown()
    test_missing_value_is_unknown()
    print("All analysis tests passed.")
