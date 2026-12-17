import os
from typing import List, Optional
from fastapi import FastAPI, Header, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import psycopg
from psycopg.rows import dict_row

app = FastAPI(title="POD Control Tower API")

# เปิด CORS เพื่อให้หน้าเว็บ Dashboard (app.js) ดึงข้อมูลได้
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # ตอนขึ้นใช้งานจริงแนะนำให้เปลี่ยนเป็นโดเมนเว็บของคุณ
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

DATABASE_URL = os.environ.get("DATABASE_URL")
SYNC_API_KEY = os.environ.get("SYNC_API_KEY")


class PodRecord(BaseModel):
    client_code: str = "adidas"
    order_no: str
    sub: str = "Unassigned"
    zone: str = "Unassigned"
    region: str = "Unassigned"
    province: str = "Unassigned"
    month: Optional[str] = None
    delivery_status: Optional[str] = None
    pod_status: Optional[str] = None
    loading_date: Optional[str] = None
    plan_pod_return: Optional[str] = None
    actual_pod_return: Optional[str] = None
    delivery_date: Optional[str] = None


class SyncPayload(BaseModel):
    records: List[PodRecord]


@app.get("/")
def health_check():
    return {"status": "ok", "service": "pod-control-tower-api"}


@app.post("/api/pod-sync")
def sync_pod_records(
    payload: SyncPayload,
    x_api_key: Optional[str] = Header(default=None),
):
    if SYNC_API_KEY and x_api_key != SYNC_API_KEY:
        raise HTTPException(status_code=401, detail="Invalid API Key")

    if not DATABASE_URL:
        raise HTTPException(status_code=500, detail="DATABASE_URL is not configured")

    if not payload.records:
        return {"status": "ok", "synced": 0}

    sql = """
    INSERT INTO pod_records (
        client_code, order_no, sub, zone, region, province, month,
        delivery_status, pod_status, loading_date, plan_pod_return, actual_pod_return, delivery_date,
        updated_at
    )
    VALUES (
        %s, %s, %s, %s, %s, %s, %s,
        %s, %s, %s, %s, %s, %s,
        NOW()
    )
    ON CONFLICT (client_code, order_no) DO UPDATE SET
        sub = EXCLUDED.sub,
        zone = EXCLUDED.zone,
        region = EXCLUDED.region,
        province = EXCLUDED.province,
        month = EXCLUDED.month,
        delivery_status = EXCLUDED.delivery_status,
        pod_status = EXCLUDED.pod_status,
        loading_date = EXCLUDED.loading_date,
        plan_pod_return = EXCLUDED.plan_pod_return,
        actual_pod_return = EXCLUDED.actual_pod_return,
        delivery_date = EXCLUDED.delivery_date,
        updated_at = NOW();
    """

    rows = [
        (
            r.client_code,
            r.order_no,
            r.sub,
            r.zone,
            r.region,
            r.province,
            r.month,
            r.delivery_status,
            r.pod_status,
            r.loading_date,
            r.plan_pod_return,
            r.actual_pod_return,
            r.delivery_date,
        )
        for r in payload.records
    ]

    with psycopg.connect(DATABASE_URL) as conn:
        with conn.cursor() as cur:
            cur.executemany(sql, rows)
        conn.commit()

    return {"status": "ok", "synced": len(rows)}


@app.get("/api/pod-records")
def get_pod_records(client: str = Query(default="adidas")):
    if not DATABASE_URL:
        raise HTTPException(status_code=500, detail="DATABASE_URL is not configured")

    with psycopg.connect(DATABASE_URL, row_factory=dict_row) as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT
                    client_code, order_no, sub, zone, region, province, month,
                    delivery_status, pod_status,
                    loading_date::text, plan_pod_return::text,
                    actual_pod_return::text, delivery_date::text,
                    updated_at
                FROM pod_records
                WHERE client_code = %s
                ORDER BY loading_date DESC NULLS LAST
                """,
                (client,),
            )
            rows = cur.fetchall()

    return {"client": client, "count": len(rows), "data": rows}
