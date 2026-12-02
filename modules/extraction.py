"""
Medical data extraction module.

Takes raw OCR/text-layer text from a lab report and extracts, per test row:
  test_name, value, unit, reference_low, reference_high, reference_text (raw)

This is intentionally rule-based (regex) rather than a black box, per the
spec's requirement that the extraction be transparent and never invent
values. It is tolerant of the common layouts:

    Haemoglobin       9.5   g/dL     12 - 15
    Haemoglobin       9.5 g/dL      Ref: 12-15
    WBC Count         11500 /uL     4000-11000
    Fasting Glucose   105 mg/dL     Normal: 70-100

If a row's reference range can't be reliably parsed as two numbers, the raw
reference text is preserved and passed through as "Unable to determine"
during classification (see modules/analysis.py) rather than guessed.
"""
import re
from dataclasses import dataclass, field
from typing import List, Optional


@dataclass
class ExtractedTest:
    test_name: str
    value: Optional[float]
    unit: str
    reference_low: Optional[float]
    reference_high: Optional[float]
    reference_text: str
    raw_line: str = ""
    uncertain: bool = False


# A reasonably broad unit vocabulary seen on Indian lab reports.
UNIT_PATTERN = (
    r"(g/dL|mg/dL|mmol/L|µIU/mL|uIU/mL|IU/L|mIU/mL|ng/mL|pg/mL|U/L|/uL|/cumm|"
    r"cells/cumm|million/cumm|%|fL|pg|mEq/L|mmHg|/mm3|K/uL|10\^3/uL|10\^6/uL)"
)

# e.g. "12 - 15", "12-15", "70 to 100", "4,000-11,000"
RANGE_PATTERN = re.compile(
    r"(-?\d[\d,]*\.?\d*)\s*(?:-|to|–|—)\s*(-?\d[\d,]*\.?\d*)"
)

# A generic row: test name ... value ... optional unit ... reference range
ROW_PATTERN = re.compile(
    r"^(?P<name>[A-Za-z][A-Za-z0-9 /().%,\-]{2,60}?)\s{1,}"
    r"(?P<value>-?\d[\d,]*\.?\d*)\s*"
    r"(?P<unit>" + UNIT_PATTERN + r")?\s*[:\-]?\s*"
    r"(?P<ref>.*)$"
)

NOISE_LINE_PATTERN = re.compile(
    r"^(patient|name|age|sex|gender|date|report|lab|doctor|dr\.?|address|"
    r"sample|barcode|page|test name|result|units?|reference|range|remarks)\b",
    re.IGNORECASE,
)


def _clean_number(s: str) -> Optional[float]:
    try:
        return float(s.replace(",", ""))
    except (ValueError, AttributeError):
        return None


def _parse_reference(ref_text: str):
    """Try to find a low/high numeric pair anywhere in the reference text."""
    if not ref_text:
        return None, None
    match = RANGE_PATTERN.search(ref_text)
    if not match:
        return None, None
    low = _clean_number(match.group(1))
    high = _clean_number(match.group(2))
    if low is None or high is None:
        return None, None
    if low > high:
        low, high = high, low
    return low, high


def extract_tests(raw_text: str) -> List[ExtractedTest]:
    """
    Parse raw report text line by line and return a list of ExtractedTest.
    Lines that look like headers/patient info rather than test rows are skipped.
    Lines that contain a plausible test name + numeric value are kept even if
    the reference range can't be parsed - they are just marked uncertain.
    """
    results: List[ExtractedTest] = []
    if not raw_text:
        return results

    for raw_line in raw_text.splitlines():
        line = raw_line.strip()
        if not line or len(line) < 4:
            continue
        if NOISE_LINE_PATTERN.match(line):
            continue

        match = ROW_PATTERN.match(line)
        if not match:
            continue

        name = match.group("name").strip(" :.-")
        if len(name) < 2 or name.isdigit():
            continue

        value = _clean_number(match.group("value"))
        unit = (match.group("unit") or "").strip()
        ref_text = (match.group("ref") or "").strip(" :.-")
        ref_low, ref_high = _parse_reference(ref_text)

        uncertain = value is None or (ref_low is None or ref_high is None)

        results.append(
            ExtractedTest(
                test_name=name,
                value=value,
                unit=unit,
                reference_low=ref_low,
                reference_high=ref_high,
                reference_text=ref_text if ref_text else "Not printed / not detected",
                raw_line=line,
                uncertain=uncertain,
            )
        )

    return results
