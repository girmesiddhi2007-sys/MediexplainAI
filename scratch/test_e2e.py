import os
import sys

# Add project root to sys.path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from database import db
from modules import extraction, analysis, ai_explanation, translation, text_to_speech

def test_full_pipeline():
    db.init_db()
    
    # Read sample report text
    sample_path = os.path.join("data", "sample_report.txt")
    with open(sample_path, "r", encoding="utf-8") as f:
        text = f.read()
        
    print("1. Extracting tests...")
    extracted = extraction.extract_tests(text)
    assert len(extracted) >= 7
    print(f"   Extracted {len(extracted)} tests.")
    
    print("2. Classifying tests...")
    classified = analysis.classify_all(extracted)
    statuses = {c.test_name: c.status for c in classified}
    print(f"   Classified statuses: {statuses}")
    assert statuses["Haemoglobin"] == "Low"
    assert statuses["Platelet Count"] == "Normal"
    assert statuses["Fasting Glucose"] == "High"
    
    print("3. AI Explanation (Offline template mode)...")
    exp = ai_explanation.explain(classified[0])
    print(f"   Explanation sample: {exp['text']}")
    assert "Haemoglobin" in exp['text']
    
    sys.stdout.reconfigure(encoding='utf-8')
    print("4. Translation (Hindi & Marathi fallbacks)...")
    tr_hi = translation.translate(exp['text'], "hi")
    tr_mr = translation.translate(exp['text'], "mr")
    print(f"   Hindi translation: {tr_hi['text']}")
    print(f"   Marathi translation: {tr_mr['text']}")
    
    print("5. Database storage...")
    report_id = db.save_report("Hindi", "sample_report.txt", [
        {"test_name": c.test_name, "value": c.value, "status": c.status} for c in classified
    ])
    saved = db.get_report(report_id)
    assert saved is not None
    print(f"   Saved report #{report_id} into database successfully.")
    
    print("6. Cleaning up DB...")
    db.delete_report(report_id)
    print("   Deleted test report from DB successfully.")
    
    print("\nALL END-TO-END SYSTEM CHECKS PASSED PERFECTLY!")

if __name__ == "__main__":
    test_full_pipeline()
