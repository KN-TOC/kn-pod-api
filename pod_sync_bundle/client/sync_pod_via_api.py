import os
from pathlib import Path
import pandas as pd
import requests
import urllib3
from dotenv import load_dotenv

# ปิดแจ้งเตือน SSL warning กรณีเน็ตออฟฟิศต้องใช้ verify=False
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env", override=True)

POD_API_URL = os.environ.get("POD_API_URL")
SYNC_API_KEY = os.environ.get("SYNC_API_KEY")
CLIENT_CODE = "adidas"

COLUMN_MAP = {
    "Externorderkey": "order_no",
    "Sub": "sub",
    "Zone": "zone",
    "Region": "region",
    "Province": "province",
    "Month": "month",
    "Adjust Delivery Status": "delivery_status",
    "Adjust POD Status": "pod_status",
    "Loading date": "loading_date",
    "Plan POD Return": "plan_pod_return",
    "Actual POD Return": "actual_pod_return",
    "Delivery Date": "delivery_date",
}

DATE_COLS = ["loading_date", "plan_pod_return", "actual_pod_return", "delivery_date"]
TEXT_DEFAULT_COLS = {
    "sub": "Unassigned",
    "zone": "Unassigned",
    "region": "Unassigned",
    "province": "Unassigned",
}


def clean_excel_to_dicts(excel_path: str, sheet_name=0, client_code: str = CLIENT_CODE):
    df = pd.read_excel(excel_path, sheet_name=sheet_name)

    existing_map = {k: v for k, v in COLUMN_MAP.items() if k in df.columns}
    df = df[list(existing_map.keys())].rename(columns=existing_map)

    if "order_no" not in df.columns:
        raise ValueError("ไม่พบคอลัมน์ order_no (เช่น Externorderkey) ในไฟล์ Excel")

    df["order_no"] = df["order_no"].astype(str).str.strip()
    df = df[df["order_no"].notna() & (df["order_no"] != "") & (df["order_no"].str.lower() != "nan")]

    for col in DATE_COLS:
        if col in df.columns:
            parsed = pd.to_datetime(df[col], errors="coerce")
            df[col] = parsed.dt.strftime("%Y-%m-%d")
            df[col] = df[col].where(parsed.notna(), None)
        else:
            df[col] = None

    for col, default_val in TEXT_DEFAULT_COLS.items():
        if col in df.columns:
            df[col] = df[col].fillna(default_val).astype(str).str.strip()
            df.loc[df[col] == "", col] = default_val
        else:
            df[col] = default_val

    for opt_col in ["month", "delivery_status", "pod_status"]:
        if opt_col in df.columns:
            df[opt_col] = df[opt_col].where(df[opt_col].notna(), None)
            df[opt_col] = df[opt_col].apply(lambda x: str(x).strip() if x is not None else None)
        else:
            df[opt_col] = None

    df["client_code"] = client_code
    df = df.drop_duplicates(subset=["client_code", "order_no"], keep="last")

    df = df.where(pd.notna(df), None)
    return df.to_dict(orient="records")


def send_records_to_api(records, chunk_size=500):
    if not POD_API_URL:
        raise RuntimeError("ยังไม่ได้ตั้งค่า POD_API_URL ในไฟล์ .env")
    if not records:
        print("ไม่มีแถวข้อมูลสำหรับส่ง")
        return

    headers = {"Content-Type": "application/json"}
    if SYNC_API_KEY:
        headers["x-api-key"] = SYNC_API_KEY

    total_synced = 0
    for i in range(0, len(records), chunk_size):
        chunk = records[i : i + chunk_size]
        response = requests.post(
            POD_API_URL,
            json={"records": chunk},
            headers=headers,
            timeout=60,
            verify=False,
        )
        response.raise_for_status()
        res_json = response.json()
        total_synced += res_json.get("synced", len(chunk))
        print(f"ส่งชุดที่ {i // chunk_size + 1} สำเร็จ ({total_synced}/{len(records)} แถว)")

    print(f"ซิงก์ข้อมูลทั้งหมดสำเร็จ {total_synced} แถวผ่าน HTTPS API แล้ว")


if __name__ == "__main__":
    sample_file = r"C:\Users\w.phattarawongamorn\Downloads\POD Dashboard\POD Return_261217.xlsx"
    records = clean_excel_to_dicts(sample_file, sheet_name=0, client_code="adidas")
    send_records_to_api(records)
