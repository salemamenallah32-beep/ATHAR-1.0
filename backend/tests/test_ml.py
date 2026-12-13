"""ML/DL screening endpoints (/ml). Skipped when the ML stack (torch, xgboost, shap) is not installed."""
import pytest

pytest.importorskip("torch")
pytest.importorskip("xgboost")
pytest.importorskip("shap")

from app.seed import as_  # noqa: E402


def test_ml_info_and_student_screening(client):
    as_(client, "CM-01")
    info = client.get("/ml/info")
    assert info.status_code == 200, info.text
    assert info.json()["n_features"] == 33
    r = client.get("/ml/students/STU-0001/screen")
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["abnormal"] is True
    assert "ATTENDANCE_ACCESS" in body["flagged_categories"]       # transport scenario
    assert "diagnos" in body["note"]                               # always framed as a signal
    assert 0 <= body["indicators"]["attendance_rate"] <= 100


def test_ml_batch_and_roles(client):
    rows = [{"absence_rate_12w": 0.3, "absence_rate_4w": 0.45, "math_mean": 7.0}, {}]
    as_(client, "AGENT-1")
    r = client.post("/ml/screen", json={"rows": rows})
    assert r.status_code == 200 and len(r.json()) == 2
    # a family account must never reach the model
    as_(client, "FAM-0002")
    assert client.post("/ml/screen", json={"rows": rows}).status_code == 403
    client.headers.pop("Authorization")
    assert client.get("/ml/students/STU-0001/screen").status_code == 401
