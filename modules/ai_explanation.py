"""
AI simplification module.

Turns a classified test row into a short, patient-friendly explanation.

Two modes:
  1. LLM mode - used only if ANTHROPIC_API_KEY is set and FORCE_OFFLINE_DEMO
     is false. Uses a strict system prompt that forbids diagnosis, disease
     naming, and treatment/medicine suggestions.
  2. Offline template mode (default / fallback) - a small rule-based
     generator that produces safe, factual explanations with no external
     calls at all. This is what runs out-of-the-box for the college demo
     and whenever the LLM call fails for any reason.
"""
from dataclasses import dataclass

from config.settings import ANTHROPIC_API_KEY, FORCE_OFFLINE_DEMO
from modules.analysis import ClassifiedTest, STATUS_LOW, STATUS_NORMAL, STATUS_HIGH, STATUS_UNKNOWN

SYSTEM_PROMPT = """You are MediExplain AI, a medical-report explanation assistant.
Your job is to simplify laboratory-report information for general understanding.
Use only the extracted information supplied to you.
Explain what a test measures in simple language and explain whether the supplied
result is below, within, or above the supplied reference range.
Do not diagnose a disease. Do not name a disease based on the result.
Do not prescribe medicines, dosage, supplements, or treatment.
Do not claim certainty when extraction is uncertain.
Do not invent reference ranges.
Encourage the user to consult a qualified healthcare professional for
interpretation and medical decisions.
Keep the response concise (2-3 sentences) and easy to understand."""

# A small, safe knowledge base of plain-language "what this measures"
# descriptions for common tests, used by the offline fallback. Anything not
# in this table gets a generic, still-safe description.
TEST_DESCRIPTIONS = {
    "haemoglobin": "the protein in your red blood cells that carries oxygen around your body",
    "hemoglobin": "the protein in your red blood cells that carries oxygen around your body",
    "wbc count": "the number of white blood cells, which help your body fight infection",
    "rbc count": "the number of red blood cells, which carry oxygen in your blood",
    "platelet count": "the number of platelets, which help your blood clot",
    "fasting glucose": "the amount of sugar (glucose) in your blood after fasting",
    "blood glucose": "the amount of sugar (glucose) in your blood",
    "hba1c": "your average blood sugar level over the past 2-3 months",
    "total cholesterol": "the total amount of cholesterol (a fat-like substance) in your blood",
    "ldl cholesterol": "the level of LDL, often called 'bad' cholesterol, in your blood",
    "hdl cholesterol": "the level of HDL, often called 'good' cholesterol, in your blood",
    "triglycerides": "a type of fat found in your blood",
    "tsh": "thyroid-stimulating hormone, which helps regulate your thyroid gland",
    "creatinine": "a waste product that your kidneys filter out of your blood",
    "urea": "a waste product related to protein breakdown that your kidneys filter",
    "sgpt": "an enzyme (ALT) mainly found in the liver",
    "sgot": "an enzyme (AST) found in the liver and muscles",
    "vitamin d": "the level of vitamin D, which supports bone and immune health",
    "vitamin b12": "the level of vitamin B12, which supports nerve and blood cell health",
}


def _generic_description(test_name: str) -> str:
    key = test_name.strip().lower()
    if key in TEST_DESCRIPTIONS:
        return TEST_DESCRIPTIONS[key]
    return "a value reported in your lab test"


def _offline_explanation(test: ClassifiedTest) -> str:
    what_it_measures = _generic_description(test.test_name)

    if test.status == STATUS_UNKNOWN:
        return (
            f"{test.test_name} measures {what_it_measures}. "
            "We could not reliably read the value or the reference range for this "
            "test from the report, so no Low/Normal/High status is shown. "
            "Please check the original report or consult a healthcare professional."
        )

    value_str = f"{test.value:g} {test.unit}".strip()
    range_str = (
        f"{test.reference_low:g}-{test.reference_high:g} {test.unit}".strip()
        if test.reference_low is not None
        else test.reference_text
    )

    if test.status == STATUS_NORMAL:
        body = (
            f"Your {test.test_name} result of {value_str} falls within the report's "
            f"reference range ({range_str}), which is generally considered normal for this test."
        )
    elif test.status == STATUS_LOW:
        body = (
            f"Your {test.test_name} result of {value_str} is below the report's "
            f"reference range ({range_str})."
        )
    else:  # HIGH
        body = (
            f"Your {test.test_name} result of {value_str} is above the report's "
            f"reference range ({range_str})."
        )

    return (
        f"{test.test_name} measures {what_it_measures}. {body} "
        "This is not a diagnosis - please consult a qualified healthcare "
        "professional to understand what this means for you."
    )


def _llm_explanation(test: ClassifiedTest) -> str:
    import anthropic

    client = anthropic.Anthropic(api_key=ANTHROPIC_API_KEY)
    user_content = (
        f"Test name: {test.test_name}\n"
        f"Value: {test.value if test.value is not None else 'unknown'} {test.unit}\n"
        f"Reference range as printed on report: {test.reference_text}\n"
        f"Computed status: {test.status}\n\n"
        "Write the explanation now, following your system instructions exactly."
    )
    response = client.messages.create(
        model="claude-sonnet-4-6",
        max_tokens=300,
        system=SYSTEM_PROMPT,
        messages=[{"role": "user", "content": user_content}],
    )
    text_parts = [block.text for block in response.content if getattr(block, "type", "") == "text"]
    text = "\n".join(text_parts).strip()
    if not text:
        raise ValueError("Empty response from LLM")
    return text


def explain(test: ClassifiedTest) -> dict:
    """
    Returns {"text": str, "source": "llm" | "offline-template"}
    Always falls back to the offline template on any error so the demo
    never breaks because of a missing/invalid API key or no internet.
    """
    if ANTHROPIC_API_KEY and not FORCE_OFFLINE_DEMO:
        try:
            return {"text": _llm_explanation(test), "source": "llm"}
        except Exception:
            pass  # silently fall back - the UI shows the fallback badge instead
    return {"text": _offline_explanation(test), "source": "offline-template"}
