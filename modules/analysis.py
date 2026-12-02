"""
Analysis module: classify each extracted test value as Low / Normal / High
against the reference range printed in the report itself.

Rule (per spec, no invented ranges, no guessing):
    if value < reference_low  -> "Low"
    if value > reference_high -> "High"
    otherwise                 -> "Normal"
    if value or range missing/unparseable -> "Unable to determine"
"""
from dataclasses import dataclass
from typing import Optional

from modules.extraction import ExtractedTest

STATUS_LOW = "Low"
STATUS_NORMAL = "Normal"
STATUS_HIGH = "High"
STATUS_UNKNOWN = "Unable to determine"


@dataclass
class ClassifiedTest:
    test_name: str
    value: Optional[float]
    unit: str
    reference_text: str
    reference_low: Optional[float]
    reference_high: Optional[float]
    status: str


def classify(test: ExtractedTest) -> ClassifiedTest:
    if test.value is None or test.reference_low is None or test.reference_high is None:
        status = STATUS_UNKNOWN
    elif test.value < test.reference_low:
        status = STATUS_LOW
    elif test.value > test.reference_high:
        status = STATUS_HIGH
    else:
        status = STATUS_NORMAL

    return ClassifiedTest(
        test_name=test.test_name,
        value=test.value,
        unit=test.unit,
        reference_text=test.reference_text,
        reference_low=test.reference_low,
        reference_high=test.reference_high,
        status=status,
    )


def classify_all(tests):
    return [classify(t) for t in tests]
