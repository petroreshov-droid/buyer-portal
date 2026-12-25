"""FastAPI + SQLite backend for Buyer Order Portal prototype (Order #853933)."""
from __future__ import annotations

from contextlib import asynccontextmanager
import copy
import json
from pathlib import Path
import sqlite3
from typing import Any, Literal

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

ROOT_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT_DIR / "data"
ORDER_JSON_PATH = DATA_DIR / "order.json"
INVOICE_PDF_PATH = DATA_DIR / "invoice-demo.pdf"
DB_PATH = ROOT_DIR / "data" / "portal.sqlite3"

ScenarioKey = Literal["received", "matching", "awaiting_buyer", "fulfillment", "completed"]

SCENARIO_META: dict[ScenarioKey, dict[str, Any]] = {
    "received": {
        "orderStage": "received",
        "stageLabel": "Заявка принята",
        "stageSummary": "Заявка зарегистрирована в учётной системе и передана инженеру снабжения для проверки номенклатуры и подбора складских позиций.",
        "buyerActionRequired": False,
        "buyerActionText": "Действий от вас не требуется. Инженер формирует коммерческое предложение.",
        "nextStepText": "Подбор аналогов поставщиков, расчёт цен и сроков отгрузки по 10 позициям.",
        "paymentStatus": "not_ready",
        "paymentLabel": "Счёт формируется",
        "updatedAt": "25.12.2026, 10:15 МСК",
    },
    "matching": {
        "orderStage": "matching",
        "stageLabel": "В подборе у снабжения (9 из 10)",
        "stageSummary": "Подобраны и расценены 9 из 10 позиций на сумму 131 786,00 ₽. По оставшейся позиции №10 уточняем наличие и цену у поставщиков.",
        "buyerActionRequired": False,
        "buyerActionText": "Вы можете скачать предварительный счёт на 9 готовых позиций или дождаться расчёта последней позиции.",
        "nextStepText": "Завершение подбора позиции №10 («Тройник DN160/110 45°», 4 шт.) и обновление итогового счёта.",
        "paymentStatus": "partial_unpaid",
        "paymentLabel": "Счёт на 9 из 10 поз. · Не оплачен",
        "updatedAt": "25.12.2026, 14:40 МСК",
    },
    "awaiting_buyer": {
        "orderStage": "awaiting_buyer",
        "stageLabel": "Предложение готово · Ждёт подтверждения",
        "stageSummary": "Все 10 из 10 позиций подобраны и зарезервированы под вашу заявку. Проверьте предложенные позиции поставщика и оплатите счёт.",
        "buyerActionRequired": True,
        "buyerActionText": "Проверьте соответствие подобранных позиций и передайте счёт в оплату для запуска отгрузки.",
        "nextStepText": "После поступления оплаты фиксируем резерв и передаём заказ на комплектацию.",
        "paymentStatus": "unpaid",
        "paymentLabel": "Счёт выставлен · Ожидает оплаты",
        "updatedAt": "25.12.2026, 16:05 МСК",
    },
    "fulfillment": {
        "orderStage": "fulfillment",
        "stageLabel": "В комплектации на складе",
        "stageSummary": "Оплата подтверждена. Склад комплектует первую партию (2-3 раб. дня), заказные позиции перемещаются на склад отгрузки (5-7 раб. дней).",
        "buyerActionRequired": False,
        "buyerActionText": "Оплата получена, действий не требуется. Уведомим о готовности первой партии к отгрузке.",
        "nextStepText": "Передача укомплектованных позиций в доставку и выпуск отгрузочных документов (УПД).",
        "paymentStatus": "paid",
        "paymentLabel": "Оплачен по безналичному расчёту",
        "updatedAt": "26.12.2026, 11:20 МСК",
    },
    "completed": {
        "orderStage": "completed",
        "stageLabel": "Отгружена покупателю",
        "stageSummary": "Все 10 позиций укомплектованы и переданы покупателю. Счёт и спецификация доступны в карточке заявки.",
        "buyerActionRequired": False,
        "buyerActionText": "Заказ выполнен. Документы доступны для скачивания.",
        "nextStepText": "Все этапы по заявке №853933 завершены.",
        "paymentStatus": "paid",
        "paymentLabel": "Оплачен · Закрывающие документы готовы",
        "updatedAt": "29.12.2026, 15:10 МСК",
    },
}

ITEM_10_MATCHED = {
    "supplierName": "Тройник ПВХ косой переходной DN160×110, 45° SN4",
    "supplierSku": "DEMO-010",
    "unitPriceKopecks": 114500,
    "lineTotalKopecks": 458000,
    "shippingEta": "5-7 рабочих дней после оплаты",
    "status": "matched",
}


class BuyerCommentIn(BaseModel):
    comment: str


def init_db() -> None:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    raw = json.loads(ORDER_JSON_PATH.read_text(encoding="utf-8"))
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS orders (
                number TEXT PRIMARY KEY,
                payload_json TEXT NOT NULL,
                buyer_note TEXT NOT NULL DEFAULT ''
            )
            """
        )
        cur = conn.execute("SELECT number FROM orders WHERE number = ?", (raw["number"],))
        if cur.fetchone() is None:
            conn.execute(
                "INSERT INTO orders (number, payload_json, buyer_note) VALUES (?, ?, ?)",
                (raw["number"], json.dumps(raw, ensure_ascii=False), ""),
            )
        conn.commit()


def load_base_order(number: str) -> tuple[dict[str, Any], str]:
    init_db()
    with sqlite3.connect(DB_PATH) as conn:
        row = conn.execute(
            "SELECT payload_json, buyer_note FROM orders WHERE number = ?",
            (number,),
        ).fetchone()
    if not row:
        raise HTTPException(status_code=404, detail=f"Order {number} not found")
    return json.loads(row[0]), row[1]


def build_order_view(base: dict[str, Any], scenario: ScenarioKey, buyer_note: str = "") -> dict[str, Any]:
    order = copy.deepcopy(base)
    items: list[dict[str, Any]] = order["items"]

    if scenario == "received":
        for it in items:
            it["supplierName"] = None
            it["supplierSku"] = None
            it["unitPriceKopecks"] = None
            it["lineTotalKopecks"] = None
            it["shippingEta"] = None
            it["status"] = "pending"
    elif scenario in ("awaiting_buyer", "fulfillment", "completed"):
        for it in items:
            if it["id"] == 10:
                it.update(ITEM_10_MATCHED)

    matched_items = [i for i in items if i["status"] == "matched" and i["lineTotalKopecks"] is not None]
    pending_items = [i for i in items if i["status"] != "matched"]
    total_kopecks = sum(int(i["lineTotalKopecks"]) for i in matched_items)

    order["processedCount"] = len(matched_items)
    order["pendingCount"] = len(pending_items)
    order["totalCount"] = len(items)
    order["totalKopecks"] = total_kopecks
    order["isTotalPreliminary"] = len(pending_items) > 0

    meta = SCENARIO_META[scenario]
    order["scenario"] = scenario
    order["orderStage"] = meta["orderStage"]
    order["stageLabel"] = meta["stageLabel"]
    order["stageSummary"] = meta["stageSummary"]
    order["buyerActionRequired"] = meta["buyerActionRequired"]
    order["buyerActionText"] = meta["buyerActionText"]
    order["nextStepText"] = meta["nextStepText"]
    order["paymentStatus"] = meta["paymentStatus"]
    order["paymentLabel"] = meta["paymentLabel"]
    order["updatedAt"] = meta["updatedAt"]
    order["invoiceAvailable"] = len(matched_items) > 0
    order["invoice"]["downloadUrl"] = f"/api/orders/{order['number']}/invoice.pdf"
    order["buyerNote"] = buyer_note

    # Group shipping batches for buyer transparency
    batches: dict[str, dict[str, Any]] = {}
    for it in matched_items:
        eta = it.get("shippingEta") or "Уточняется"
        b = batches.setdefault(eta, {"shippingEta": eta, "positionsCount": 0, "unitsCount": 0, "subtotalKopecks": 0})
        b["positionsCount"] += 1
        b["unitsCount"] += int(it.get("quantity") or 0)
        b["subtotalKopecks"] += int(it.get("lineTotalKopecks") or 0)
    order["shippingBatches"] = list(batches.values())

    return order


@asynccontextmanager
async def lifespan(_app: FastAPI):
    init_db()
    yield


app = FastAPI(
    title="Кабинет покупателя — API заявки",
    version="1.0.0",
    description="Прототип API кабинета покупателя (заявка №853933, статусы обработки и оплаты, PDF-счёт).",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/api/health")
def health() -> dict[str, str]:
    return {"status": "ok", "order": "853933"}


@app.get("/api/orders/{number}")
def get_order(
    number: str,
    scenario: ScenarioKey = Query(default="matching", description="Демо-состояние жизненного цикла заявки"),
) -> dict[str, Any]:
    base, note = load_base_order(number)
    return build_order_view(base, scenario=scenario, buyer_note=note)


@app.post("/api/orders/{number}/comment")
def save_buyer_comment(number: str, body: BuyerCommentIn) -> dict[str, Any]:
    _ = load_base_order(number)
    clean = body.comment.strip()[:500]
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute("UPDATE orders SET buyer_note = ? WHERE number = ?", (clean, number))
        conn.commit()
    return {"ok": True, "buyerNote": clean}


@app.get("/api/orders/{number}/invoice.pdf")
def download_invoice(number: str) -> FileResponse:
    base, _ = load_base_order(number)
    if not INVOICE_PDF_PATH.exists():
        raise HTTPException(status_code=404, detail="Invoice PDF missing")
    filename = (base.get("invoice") or {}).get("filename") or f"invoice-{number}.pdf"
    return FileResponse(
        path=INVOICE_PDF_PATH,
        media_type="application/pdf",
        filename=filename,
    )


FRONTEND_DIST = ROOT_DIR / "frontend" / "dist"
if FRONTEND_DIST.exists():
    app.mount("/", StaticFiles(directory=FRONTEND_DIST, html=True), name="frontend")

