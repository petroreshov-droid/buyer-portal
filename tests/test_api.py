from __future__ import annotations

from fastapi.testclient import TestClient
from backend.app import app

client = TestClient(app)


def test_default_matching_scenario_matches_training_data() -> None:
    resp = client.get("/api/orders/853933")
    assert resp.status_code == 200
    data = resp.json()
    assert data["number"] == "853933"
    assert data["orderStage"] == "matching"
    assert data["paymentStatus"] == "partial_unpaid"
    assert data["processedCount"] == 9
    assert data["pendingCount"] == 1
    assert data["totalCount"] == 10
    assert data["totalKopecks"] == 13178600
    assert data["isTotalPreliminary"] is True
    assert data["invoiceAvailable"] is True
    assert data["payer"]["name"] == "ООО Учебный покупатель"
    assert data["payer"]["inn"] == "0000000000"

    item10 = next(i for i in data["items"] if i["id"] == 10)
    assert item10["status"] == "pending"
    assert item10["unitPriceKopecks"] is None
    assert item10["lineTotalKopecks"] is None

    # Verify shipping batch sum equals evaluated order total
    batch_sum = sum(b["subtotalKopecks"] for b in data["shippingBatches"])
    assert batch_sum == 13178600


def test_lifecycle_scenarios_transition_cleanly() -> None:
    r_rec = client.get("/api/orders/853933?scenario=received").json()
    assert r_rec["processedCount"] == 0
    assert r_rec["pendingCount"] == 10
    assert r_rec["totalKopecks"] == 0
    assert r_rec["invoiceAvailable"] is False
    assert r_rec["paymentStatus"] == "not_ready"

    r_ready = client.get("/api/orders/853933?scenario=awaiting_buyer").json()
    assert r_ready["processedCount"] == 10
    assert r_ready["pendingCount"] == 0
    assert r_ready["isTotalPreliminary"] is False
    assert r_ready["buyerActionRequired"] is True
    assert r_ready["totalKopecks"] == 13178600 + 458000

    r_paid = client.get("/api/orders/853933?scenario=fulfillment").json()
    assert r_paid["paymentStatus"] == "paid"
    assert r_paid["buyerActionRequired"] is False


def test_invoice_pdf_download_works() -> None:
    resp = client.get("/api/orders/853933/invoice.pdf")
    assert resp.status_code == 200
    assert resp.headers["content-type"].startswith("application/pdf")
    assert resp.content.startswith(b"%PDF")
    assert len(resp.content) > 50000


def test_buyer_comment_persistence() -> None:
    r = client.post("/api/orders/853933/comment", json={"comment": "Отгрузить первую партию по готовности"})
    assert r.status_code == 200
    assert r.json()["buyerNote"] == "Отгрузить первую партию по готовности"
    order = client.get("/api/orders/853933").json()
    assert order["buyerNote"] == "Отгрузить первую партию по готовности"
    client.post("/api/orders/853933/comment", json={"comment": ""})
