import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from fastapi.testclient import TestClient

from app import app

client = TestClient(app)


def test_home_html():
    resp = client.get("/")
    assert resp.status_code == 200
    assert "MediExplain AI" in resp.text


def test_health():
    resp = client.get("/api/health")
    assert resp.status_code == 200
    data = resp.json()
    assert data["status"] == "ok"
    assert "English" in data["supported_languages"]


def test_sample_report_and_history_cleanup():
    resp = client.post("/api/sample", json={"language": "English"})
    assert resp.status_code == 200
    data = resp.json()
    assert data["ok"] is True
    assert data["filename"] == "sample_report.txt"
    assert len(data["results"]) >= 7

    report_id = data.get("report_id")
    if report_id is not None:
        hist = client.get("/api/history").json()
        ids = [r["id"] for r in hist["reports"]]
        assert report_id in ids

        del_resp = client.delete(f"/api/history/{report_id}")
        assert del_resp.status_code == 200
        assert del_resp.json()["deleted"] is True


def test_analyze_text_and_translate():
    sample_text = "Haemoglobin       9.5   g/dL     12 - 15\nFasting Glucose   105   mg/dL    70-100"
    resp = client.post(
        "/api/analyze-text",
        json={"text": sample_text, "filename": "pasted.txt", "language": "English"},
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["ok"] is True
    assert len(data["results"]) == 2
    assert data["results"][0]["status"] == "Low"
    assert data["results"][1]["status"] == "High"

    tr_resp = client.post(
        "/api/translate",
        json={"results": data["results"], "language": "Hindi"},
    )
    assert tr_resp.status_code == 200
    tr_data = tr_resp.json()
    assert tr_data["ok"] is True
    assert tr_data["language"] == "Hindi"

    if data.get("report_id") is not None:
        client.delete(f"/api/history/{data['report_id']}")


def test_rejects_invalid_file_type():
    resp = client.post(
        "/api/analyze",
        files={"file": ("malware.exe", b"dummy", "application/octet-stream")},
        data={"language": "English"},
    )
    assert resp.status_code == 400
    assert resp.json()["ok"] is False


def test_tts_endpoint_handles_offline_or_online():
    resp = client.post("/api/tts", json={"text": "Haemoglobin result is within normal range.", "language": "English"})
    assert resp.status_code in (200, 422)
    if resp.status_code == 200:
        assert resp.headers["content-type"].startswith("audio/mpeg")
        assert len(resp.content) > 100


if __name__ == "__main__":
    test_home_html()
    test_health()
    test_sample_report_and_history_cleanup()
    test_analyze_text_and_translate()
    test_rejects_invalid_file_type()
    test_tts_endpoint_handles_offline_or_online()
    print("All FastAPI app tests passed.")
