# POD Control Tower — HTTPS API & Sync Bundle

## โครงสร้างไฟล์
- `api/main.py` — โค้ด FastAPI สำหรับนำไป Deploy บน Cloud (Render / Railway / Vercel) เพื่อคุยกับ Neon PostgreSQL
- `api/requirements.txt` — ไลบรารีสำหรับฝั่ง Cloud API
- `client/sync_pod_via_api.py` — สคริปต์รันบนเครื่องทำงานเพื่ออ่าน Excel แล้วส่งเข้า API ผ่าน HTTPS (พอร์ต 443)
- `client/requirements.txt` — ไลบรารีสำหรับฝั่งเครื่องทำงาน
- `client/.env.example` — ตัวอย่างการตั้งค่า Environment Variable (ก๊อปปี้เปลี่ยนชื่อเป็น `.env` ก่อนใช้งาน)
- `.gitignore` — กันไฟล์ `.env` หลุดขึ้น Git

## ขั้นตอนการติดตั้งและทดสอบ
1. **ฝั่ง Cloud API (เช่น Render / Railway):**
   - อัปโหลดโฟลเดอร์ `api/` ขึ้น GitHub แล้วเชื่อมกับ Render / Railway
   - ตั้ง Start Command: `uvicorn main:app --host 0.0.0.0 --port $PORT`
   - ตั้ง Environment Variables 2 ตัว:
     - `DATABASE_URL` = Connection String จาก Neon (ไม่มี `psql ` และไม่มี `'`)
     - `SYNC_API_KEY` = รหัสลับที่คุณตั้งเอง
2. **ฝั่งเครื่องทำงาน (`client/`):**
   - ติดตั้งไลบรารี: `pip install -r requirements.txt`
   - เปลี่ยนชื่อ `.env.example` เป็น `.env` แล้วใส่ `POD_API_URL` (ที่ได้จากข้อ 1) และ `SYNC_API_KEY`
   - รันทดสอบ: `python sync_pod_via_api.py`
