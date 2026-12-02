import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.extraction import extract_tests


def test_extracts_basic_row():
    text = "Haemoglobin       9.5   g/dL     12 - 15"
    rows = extract_tests(text)
    assert len(rows) == 1
    assert rows[0].test_name == "Haemoglobin"
    assert rows[0].value == 9.5
    assert rows[0].unit == "g/dL"
    assert rows[0].reference_low == 12
    assert rows[0].reference_high == 15
    assert rows[0].uncertain is False


def test_skips_header_lines():
    text = "Patient Name: Demo Patient\nTest Name   Result   Unit   Reference Range"
    rows = extract_tests(text)
    assert rows == []


def test_marks_uncertain_when_range_missing():
    text = "Some Weird Test    42   mg/dL"
    rows = extract_tests(text)
    assert len(rows) == 1
    assert rows[0].uncertain is True
    assert rows[0].reference_low is None


def test_full_sample_report():
    sample_path = os.path.join(
        os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "sample_report.txt"
    )
    with open(sample_path, "r", encoding="utf-8") as f:
        text = f.read()
    rows = extract_tests(text)
    names = [r.test_name for r in rows]
    assert "Haemoglobin" in names
    assert "Fasting Glucose" in names
    assert len(rows) >= 7


if __name__ == "__main__":
    test_extracts_basic_row()
    test_skips_header_lines()
    test_marks_uncertain_when_range_missing()
    test_full_sample_report()
    print("All extraction tests passed.")
