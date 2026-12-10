"""
MedCare Pharmacy & Medical Store — Python FastAPI + SQLite Backend
Run with: uvicorn backend:app --reload
"""

from datetime import datetime, timezone
import hashlib
import json
import math
import os
import sqlite3
from typing import Any, Dict, List, Optional

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from pydantic import BaseModel
from dotenv import load_dotenv

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
load_dotenv(os.path.join(BASE_DIR, ".env"), override=True)
DB_PATH = os.path.join(BASE_DIR, "medical_store.db")

app = FastAPI(title="MedCare Pharmacy & Medical Store API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class Medicine(BaseModel):
    id: Optional[str] = None
    name: str
    generic: Optional[str] = ""
    brand: Optional[str] = ""
    category: Optional[str] = "Tablet"
    schedule: Optional[str] = "OTC"
    batch: Optional[str] = ""
    expiry: Optional[str] = ""
    rack: Optional[str] = ""
    pack: Optional[str] = ""
    hsn: Optional[str] = "3004"
    purchaseRate: float = 0.0
    mrp: float = 0.0
    gst: float = 12.0
    qty: int = 0
    minQty: int = 10
    supplierId: Optional[str] = ""


class Supplier(BaseModel):
    id: Optional[str] = None
    name: str
    phone: Optional[str] = ""
    dl: Optional[str] = ""
    gstin: Optional[str] = ""
    city: Optional[str] = ""
    totalPurchased: float = 0.0
    pending: float = 0.0


class ChatRequest(BaseModel):
    message: str


def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def month_offset_from_now(offset_months: int) -> str:
    now = datetime.now()
    total_months = now.year * 12 + (now.month - 1) + offset_months
    year = total_months // 12
    month = (total_months % 12) + 1
    return f"{year:04d}-{month:02d}"


def get_default_data() -> dict:
    today_iso = datetime.now().strftime("%Y-%m-%d")
    now_iso = datetime.now(timezone.utc).isoformat()
    return {
        "settings": {
            "storeName": "MedCare Pharmacy & Medical Store",
            "dlNo": "TN-CHE-20B/21B-10482",
            "gstin": "33AABCM4829K1Z5",
            "phone": "+91 98401 22445",
            "address": "42, Anna Salai, Teynampet, Chennai - 600018",
            "expiryWarningDays": 60,
        },
        "suppliers": [
            {"id": "sup1", "name": "Apollo Medico Distributors", "phone": "9840011223", "dl": "DL-20B-8812", "gstin": "33AAACA1111A1Z1", "city": "Chennai", "totalPurchased": 18500, "pending": 4200},
            {"id": "sup2", "name": "Sri Murugan Pharma Agencies", "phone": "9444055667", "dl": "DL-20B-5531", "gstin": "33AABCS2222B1Z4", "city": "Madurai", "totalPurchased": 12400, "pending": 0},
            {"id": "sup3", "name": "South India Surgicals & Drugs", "phone": "9884277889", "dl": "DL-21B-3309", "gstin": "33AABCI3333C1Z8", "city": "Coimbatore", "totalPurchased": 7800, "pending": 1500},
        ],
        "medicines": [
            {"id": "m1", "name": "Dolo 650mg Tablet", "generic": "Paracetamol IP 650mg", "brand": "Micro Labs", "category": "Tablet", "schedule": "OTC", "batch": "DL2611A", "expiry": month_offset_from_now(14), "rack": "R1-A1", "pack": "Strip of 15", "hsn": "3004", "purchaseRate": 24.50, "mrp": 33.75, "gst": 12, "qty": 85, "minQty": 20, "supplierId": "sup1"},
            {"id": "m2", "name": "Augmentin 625 Duo Tablet", "generic": "Amoxycillin 500mg + Clavulanic Acid 125mg", "brand": "GSK", "category": "Tablet", "schedule": "H1", "batch": "AG2510B", "expiry": month_offset_from_now(10), "rack": "R1-B2", "pack": "Strip of 10", "hsn": "3004", "purchaseRate": 162.00, "mrp": 223.15, "gst": 12, "qty": 32, "minQty": 15, "supplierId": "sup1"},
            {"id": "m3", "name": "Azithral 500 Tablet", "generic": "Azithromycin 500mg", "brand": "Alembic", "category": "Tablet", "schedule": "H1", "batch": "AZ2604C", "expiry": month_offset_from_now(9), "rack": "R1-B4", "pack": "Strip of 5", "hsn": "3004", "purchaseRate": 88.00, "mrp": 119.50, "gst": 12, "qty": 9, "minQty": 15, "supplierId": "sup2"},
            {"id": "m4", "name": "Pan-D Capsule", "generic": "Pantoprazole 40mg + Domperidone 30mg SR", "brand": "Alkem", "category": "Capsule", "schedule": "H", "batch": "PD2602", "expiry": month_offset_from_now(12), "rack": "R2-A1", "pack": "Strip of 15", "hsn": "3004", "purchaseRate": 148.00, "mrp": 204.00, "gst": 12, "qty": 44, "minQty": 12, "supplierId": "sup1"},
            {"id": "m5", "name": "Glycomet-GP 1 Tablet", "generic": "Glimepiride 1mg + Metformin 500mg SR", "brand": "USV", "category": "Tablet", "schedule": "H", "batch": "GL2509", "expiry": month_offset_from_now(1), "rack": "R2-C3", "pack": "Strip of 15", "hsn": "3004", "purchaseRate": 96.00, "mrp": 136.80, "gst": 12, "qty": 18, "minQty": 10, "supplierId": "sup2"},
            {"id": "m6", "name": "Ascoril LS Syrup 100ml", "generic": "Ambroxol + Levosalbutamol + Guaiphenesin", "brand": "Glenmark", "category": "Syrup", "schedule": "H", "batch": "AS2508", "expiry": month_offset_from_now(11), "rack": "R3-S1", "pack": "100 ml Bottle", "hsn": "3004", "purchaseRate": 92.00, "mrp": 128.00, "gst": 12, "qty": 24, "minQty": 10, "supplierId": "sup1"},
            {"id": "m7", "name": "Electral ORS Powder 21.8g", "generic": "WHO Oral Rehydration Salts", "brand": "FDC", "category": "Supplement", "schedule": "OTC", "batch": "EL2605", "expiry": month_offset_from_now(18), "rack": "R4-O2", "pack": "Sachet 21.8g", "hsn": "2106", "purchaseRate": 15.20, "mrp": 21.50, "gst": 12, "qty": 65, "minQty": 20, "supplierId": "sup2"},
            {"id": "m8", "name": "Betadine 5% Ointment 20g", "generic": "Povidone-Iodine 5% w/w", "brand": "Win-Medicare", "category": "Ointment", "schedule": "OTC", "batch": "BT2401", "expiry": month_offset_from_now(-1), "rack": "R5-D1", "pack": "20g Tube", "hsn": "3004", "purchaseRate": 85.00, "mrp": 118.00, "gst": 12, "qty": 6, "minQty": 8, "supplierId": "sup3"},
            {"id": "m9", "name": "Ciplox Eye/Ear Drops 10ml", "generic": "Ciprofloxacin 0.3% w/v", "brand": "Cipla", "category": "Drops", "schedule": "H", "batch": "CP2603", "expiry": month_offset_from_now(7), "rack": "R5-E2", "pack": "10 ml Vial", "hsn": "3004", "purchaseRate": 14.00, "mrp": 19.60, "gst": 12, "qty": 0, "minQty": 10, "supplierId": "sup1"},
            {"id": "m10", "name": "Shelcal 500 Tablet", "generic": "Calcium 500mg + Vitamin D3 250 IU", "brand": "Torrent", "category": "Supplement", "schedule": "OTC", "batch": "SH2607", "expiry": month_offset_from_now(16), "rack": "R4-V1", "pack": "Strip of 15", "hsn": "3004", "purchaseRate": 98.00, "mrp": 144.30, "gst": 12, "qty": 38, "minQty": 10, "supplierId": "sup2"},
            {"id": "m11", "name": "Insulin Mixtard 30/70 Vial", "generic": "Human Insulin 40 IU/ml", "brand": "Novo Nordisk", "category": "Injection", "schedule": "H", "batch": "IN2601", "expiry": month_offset_from_now(6), "rack": "FRIDGE-1", "pack": "10 ml Vial", "hsn": "3004", "purchaseRate": 132.00, "mrp": 164.50, "gst": 5, "qty": 12, "minQty": 5, "supplierId": "sup1"},
            {"id": "m12", "name": "Cotton Bandage & Gauze Roll", "generic": "Sterile Absorbent Cotton Gauze", "brand": "Surgicare", "category": "Surgical", "schedule": "OTC", "batch": "SG2609", "expiry": month_offset_from_now(24), "rack": "R6-S3", "pack": "1 Roll", "hsn": "3005", "purchaseRate": 22.00, "mrp": 35.00, "gst": 5, "qty": 45, "minQty": 15, "supplierId": "sup3"},
        ],
        "sales": [
            {
                "id": "s1",
                "billNo": "BILL-1001",
                "date": now_iso,
                "dateOnly": today_iso,
                "patient": "Karthik Subramanian",
                "phone": "9840199887",
                "doctor": "Dr. Ramesh Kumar (MD)",
                "paymentMode": "UPI",
                "paid": True,
                "discountPct": 5,
                "subTotal": 342.65,
                "discountAmt": 17.13,
                "taxableAmt": 290.64,
                "gstAmt": 34.88,
                "grandTotal": 325.52,
                "costTotal": 250.00,
                "hasRx": True,
                "items": [
                    {"medId": "m2", "name": "Augmentin 625 Duo Tablet", "batch": "AG2510B", "expiry": month_offset_from_now(10), "qty": 1, "mrp": 223.15, "cost": 162.00, "gst": 12, "schedule": "H1"},
                    {"medId": "m3", "name": "Azithral 500 Tablet", "batch": "AZ2604C", "expiry": month_offset_from_now(9), "qty": 1, "mrp": 119.50, "cost": 88.00, "gst": 12, "schedule": "H1"},
                ],
            }
        ],
        "purchases": [
            {"id": "p1", "date": today_iso, "invoiceNo": "AP-2026-412", "supplierId": "sup1", "supplierName": "Apollo Medico Distributors", "medId": "m1", "medName": "Dolo 650mg Tablet", "batch": "DL2611A", "expiry": month_offset_from_now(14), "qty": 50, "rate": 24.50, "total": 1225.00, "status": "Paid"}
        ],
        "auditLog": [
            {"time": now_iso, "medName": "Dolo 650mg Tablet", "type": "Purchase", "change": "+50", "note": "Invoice AP-2026-412"},
            {"time": now_iso, "medName": "Augmentin 625 Duo Tablet", "type": "Sale", "change": "-1", "note": "BILL-1001 (Dr. Ramesh Kumar)"},
        ],
        "nextBillSeq": 1002,
    }


def init_db():
    conn = get_db()
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS store_kv (
            key TEXT PRIMARY KEY,
            value TEXT NOT NULL
        )
        """
    )
    row = conn.execute("SELECT value FROM store_kv WHERE key = 'store'").fetchone()
    if row is None:
        conn.execute(
            "INSERT INTO store_kv (key, value) VALUES ('store', ?)",
            (json.dumps(get_default_data()),),
        )
    conn.commit()
    conn.close()


def read_store() -> dict:
    conn = get_db()
    row = conn.execute("SELECT value FROM store_kv WHERE key = 'store'").fetchone()
    conn.close()
    if row is None:
        return get_default_data()
    return json.loads(row["value"])


def write_store(data: dict) -> None:
    conn = get_db()
    conn.execute(
        "INSERT OR REPLACE INTO store_kv (key, value) VALUES ('store', ?)",
        (json.dumps(data),),
    )
    conn.commit()
    conn.close()


init_db()


@app.get("/")
def serve_index():
    return FileResponse(os.path.join(BASE_DIR, "index.html"))


@app.get("/api/health")
def health():
    return {"status": "ok", "framework": "FastAPI", "database": DB_PATH}


@app.get("/api/store")
def get_store():
    return read_store()


@app.put("/api/store")
def save_store(payload: Dict[str, Any]):
    if "medicines" not in payload:
        raise HTTPException(status_code=400, detail="Invalid store payload")
    write_store(payload)
    return {"status": "saved"}


@app.get("/api/medicines")
def get_medicines():
    return read_store().get("medicines", [])


@app.post("/api/medicines", status_code=201)
def create_medicine(med: Medicine):
    store = read_store()
    data = med.model_dump()
    if not data.get("id"):
        data["id"] = f"m{int(datetime.now().timestamp() * 1000)}"
    store["medicines"].append(data)
    write_store(store)
    return data


@app.put("/api/medicines/{med_id}")
def update_medicine(med_id: str, updates: Dict[str, Any]):
    store = read_store()
    meds = store.get("medicines", [])
    idx = next((i for i, m in enumerate(meds) if m.get("id") == med_id), None)
    if idx is None:
        raise HTTPException(status_code=404, detail="Medicine not found")
    meds[idx].update(updates)
    write_store(store)
    return meds[idx]


@app.delete("/api/medicines/{med_id}")
def delete_medicine(med_id: str):
    store = read_store()
    meds = store.get("medicines", [])
    idx = next((i for i, m in enumerate(meds) if m.get("id") == med_id), None)
    if idx is None:
        raise HTTPException(status_code=404, detail="Medicine not found")
    removed = meds.pop(idx)
    write_store(store)
    return {"deleted": removed["id"]}


@app.get("/api/suppliers")
def get_suppliers():
    return read_store().get("suppliers", [])


@app.post("/api/suppliers", status_code=201)
def create_supplier(sup: Supplier):
    store = read_store()
    data = sup.model_dump()
    if not data.get("id"):
        data["id"] = f"sup{int(datetime.now().timestamp() * 1000)}"
    store["suppliers"].append(data)
    write_store(store)
    return data


@app.get("/api/sales")
def get_sales():
    return read_store().get("sales", [])


@app.post("/api/sales", status_code=201)
def create_sale(sale: Dict[str, Any]):
    store = read_store()
    if not sale.get("id"):
        sale["id"] = f"s{int(datetime.now().timestamp() * 1000)}"
    store["sales"].insert(0, sale)
    write_store(store)
    return sale


@app.get("/api/purchases")
def get_purchases():
    return read_store().get("purchases", [])


@app.post("/api/purchases", status_code=201)
def create_purchase(purchase: Dict[str, Any]):
    store = read_store()
    if not purchase.get("id"):
        purchase["id"] = f"p{int(datetime.now().timestamp() * 1000)}"
    store["purchases"].insert(0, purchase)
    write_store(store)
    return purchase


@app.get("/api/settings")
def get_settings():
    return read_store().get("settings", {})


@app.put("/api/settings")
def update_settings(updates: Dict[str, Any]):
    store = read_store()
    store["settings"].update(updates)
    write_store(store)
    return store["settings"]


@app.get("/api/audit-log")
def get_audit_log():
    return read_store().get("auditLog", [])


def read_chat_history() -> list:
    conn = get_db()
    row = conn.execute("SELECT value FROM store_kv WHERE key = 'chat_history'").fetchone()
    conn.close()
    return json.loads(row["value"]) if row else []


def write_chat_history(history: list) -> None:
    conn = get_db()
    conn.execute(
        "INSERT OR REPLACE INTO store_kv (key, value) VALUES ('chat_history', ?)",
        (json.dumps(history[-50:]),),
    )
    conn.commit()
    conn.close()


@app.get("/api/chat/history")
def get_chat_history():
    return read_chat_history()


@app.delete("/api/chat/history")
def clear_chat_history():
    write_chat_history([])
    return {"status": "cleared"}


DOCS_PATH = os.path.join(BASE_DIR, "medical_docs.txt")
RAG_THRESHOLD = 0.45


def chunk_document(text: str) -> List[str]:
    chunks = []
    for block in text.split("\n\n"):
        lines = [ln.strip() for ln in block.splitlines() if ln.strip()]
        if not lines:
            continue
        for ln in lines:
            if len(ln) > 25:
                chunks.append(ln)
    return chunks


def cosine_similarity(a: List[float], b: List[float]) -> float:
    dot = sum(x * y for x, y in zip(a, b))
    na = math.sqrt(sum(x * x for x in a))
    nb = math.sqrt(sum(y * y for y in b))
    return dot / (na * nb) if na and nb else 0.0


def embed_text(text: str) -> List[float]:
    api_key = (os.getenv("GEMINI_EMBEDDING_API_KEY") or os.getenv("GEMINI_API_KEY") or "").strip()
    if not api_key:
        raise RuntimeError("GEMINI_EMBEDDING_API_KEY / GEMINI_API_KEY is missing in .env")
    emb_model = os.getenv("GEMINI_EMBEDDING_MODEL", "gemini-embedding-001").strip() or "gemini-embedding-001"
    from google import genai

    client = genai.Client(api_key=api_key)
    res = client.models.embed_content(model=emb_model, contents=text)
    return list(res.embeddings[0].values)


def ensure_rag_index() -> List[Dict[str, Any]]:
    if not os.path.exists(DOCS_PATH):
        return []
    with open(DOCS_PATH, "r", encoding="utf-8") as f:
        content = f.read()
    doc_hash = hashlib.sha256(content.encode("utf-8")).hexdigest()

    conn = get_db()
    hash_row = conn.execute("SELECT value FROM store_kv WHERE key = 'rag_hash'").fetchone()
    vec_row = conn.execute("SELECT value FROM store_kv WHERE key = 'rag_vectors'").fetchone()
    if hash_row and vec_row and hash_row["value"] == doc_hash:
        conn.close()
        return json.loads(vec_row["value"])

    chunks = chunk_document(content)
    vectors = []
    for idx, ch in enumerate(chunks):
        vec = embed_text(ch)
        vectors.append({"id": idx, "text": ch, "vector": vec})

    conn.execute("INSERT OR REPLACE INTO store_kv (key, value) VALUES ('rag_hash', ?)", (doc_hash,))
    conn.execute("INSERT OR REPLACE INTO store_kv (key, value) VALUES ('rag_vectors', ?)", (json.dumps(vectors),))
    conn.commit()
    conn.close()
    return vectors


@app.post("/api/chat")
def ai_assistant_chat(req: ChatRequest):
    msg_raw = (req.message or "").strip()
    if not msg_raw:
        return {"reply": "Please ask me something about medical management."}

    history = read_chat_history()

    def save_and_return(reply_text: str, provider: str = "rag"):
        history.append({"role": "user", "text": msg_raw, "time": datetime.now(timezone.utc).isoformat()})
        history.append({"role": "assistant", "text": reply_text, "time": datetime.now(timezone.utc).isoformat()})
        write_chat_history(history)
        return {"reply": reply_text, "provider": provider}

    try:
        vectors = ensure_rag_index()
        if not vectors:
            return save_and_return("Content not found. Please ask me only about medical management.", provider="rag-no-match")

        query_vec = embed_text(msg_raw)
        scored = [(cosine_similarity(query_vec, item["vector"]), item["text"]) for item in vectors]
        scored.sort(key=lambda x: x[0], reverse=True)
        best_score, top1_chunk = scored[0]

        if best_score < RAG_THRESHOLD:
            return save_and_return("Content not found. Please ask me only about medical management.", provider="rag-no-match")

        from google import genai

        client = genai.Client(api_key=os.getenv("GEMINI_API_KEY", "").strip())
        model_name = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite").strip() or "gemini-3.5-flash-lite"
        recent_turns = "\n".join(
            f"{'User' if h['role'] == 'user' else 'Assistant'}: {h['text']}"
            for h in history[-6:]
        )
        prompt = (
            "You are MedCare AI Assistant. Answer the user's question ONLY using the CONTEXT below. "
            "Be concise and helpful.\n\n"
            f"CONTEXT (Top 1 Match):\n{top1_chunk}\n\n"
            f"PREVIOUS CONVERSATION:\n{recent_turns or 'None'}\n\n"
            f"USER QUESTION: {msg_raw}"
        )
        response = client.models.generate_content(model=model_name, contents=prompt)
        if response and response.text:
            return save_and_return(response.text.strip(), provider="gemini-rag")
        return save_and_return("Gemini returned an empty response.", provider="gemini-error")
    except Exception as exc:
        return save_and_return(f"RAG/Gemini Error: {exc}", provider="gemini-error")

    if any(k in msg for k in ["low stock", "out of stock", "shortage", "restock", "min"]):
        out = [m["name"] for m in meds if m.get("qty", 0) <= 0]
        low = [f"{m['name']} ({m.get('qty', 0)} left)" for m in meds if 0 < m.get("qty", 0) <= m.get("minQty", 10)]
        parts = []
        if out:
            parts.append("Out of stock: " + ", ".join(out))
        if low:
            parts.append("Low stock: " + ", ".join(low))
        return save_and_return("\n".join(parts) if parts else "All medicines are sufficiently stocked!")

    if any(k in msg for k in ["expir", "expired", "expiring"]):
        now = datetime.now()
        expired, soon = [], []
        for m in meds:
            exp = m.get("expiry", "")
            if "-" in exp:
                y, mo = map(int, exp.split("-")[:2])
                days = (datetime(y, mo, 28) - now).days
                if days < 0:
                    expired.append(f"{m['name']} ({exp})")
                elif days <= warn_days:
                    soon.append(f"{m['name']} ({exp})")
        parts = []
        if expired:
            parts.append("Expired: " + ", ".join(expired))
        if soon:
            parts.append(f"Expiring within {warn_days} days: " + ", ".join(soon))
        return save_and_return("\n".join(parts) if parts else "No expired or soon-to-expire medicines found.")

    if any(k in msg for k in ["sale", "revenue", "bill", "income", "profit"]):
        total_rev = sum(float(s.get("grandTotal", 0)) for s in sales)
        return save_and_return(f"Total Bills: {len(sales)} | Total Revenue: ₹{total_rev:,.2f}")

    if any(k in msg for k in ["supplier", "vendor", "pending", "credit"]):
        pending_sups = [f"{s['name']} (Pending: ₹{s.get('pending', 0):,.2f})" for s in suppliers if s.get("pending", 0) > 0]
        return save_and_return(f"Total Suppliers: {len(suppliers)}. " + ("Pending payments: " + ", ".join(pending_sups) if pending_sups else "No pending supplier payments."))

    matches = [m for m in meds if msg in m.get("name", "").lower() or msg in m.get("generic", "").lower() or msg in m.get("category", "").lower()]
    if matches:
        lines = [f"• {m['name']} — Stock: {m.get('qty', 0)}, MRP: ₹{m.get('mrp', 0)}, Rack: {m.get('rack', '-')}, Exp: {m.get('expiry', '-')}" for m in matches[:5]]
        return save_and_return("Found:\n" + "\n".join(lines))

    return save_and_return(
        f"I'm your MedCare AI Assistant! You currently have {len(meds)} medicines, "
        f"{len(sales)} sales bills, and {len(suppliers)} suppliers.\n"
        "Try asking about: 'low stock', 'expired', 'sales', 'suppliers', or a medicine name like 'Dolo'."
    )


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("backend:app", host="127.0.0.1", port=8000, reload=True)
