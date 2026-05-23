import os
import json
import logging
from typing import Optional, List, Dict, Any
from fastapi import FastAPI, HTTPException, Request, Depends
from fastapi.responses import JSONResponse, FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from dotenv import load_dotenv
from anthropic import Anthropic

from database import init_db, get_db, generate_order_number

load_dotenv()

# Initialize DB on startup
init_db()

app = FastAPI()

anthropic = Anthropic(api_key=os.environ.get("ANTHROPIC_API_KEY"))
logger = logging.getLogger("uvicorn.error")

# ══════════════════════════════════════════════════════════
#  MODELS
# ══════════════════════════════════════════════════════════
class AIDesignRequest(BaseModel):
    prompt: str
    budget: Optional[float] = None

class OrderItem(BaseModel):
    name: Optional[str] = None
    name_th: Optional[str] = None
    name_en: Optional[str] = None
    qty: Optional[int] = 1
    unit: Optional[str] = 'ชิ้น'
    price_each: Optional[float] = 0
    subtotal: Optional[float] = 0
    price: Optional[float] = 0
    cart_type: Optional[str] = None
    total_price: Optional[float] = 0
    items: Optional[List[Dict[Any, Any]]] = None

class OrderRequest(BaseModel):
    customer_name: str
    customer_phone: str
    customer_address: Optional[str] = ""
    delivery_method: Optional[str] = "express"
    delivery_date: Optional[str] = ""
    delivery_time: Optional[str] = ""
    delivery_fee: Optional[float] = 0
    ai_prompt: Optional[str] = ""
    note: Optional[str] = ""
    cart: Optional[List[OrderItem]] = []

class StatusUpdate(BaseModel):
    status: str

class InventoryUpdate(BaseModel):
    stock_qty: int
    in_stock: bool

# ══════════════════════════════════════════════════════════
#  SYSTEM PROMPT
# ══════════════════════════════════════════════════════════
def build_system_prompt(flowers: List[dict]):
    flower_list = "\n".join([
        f"- {f['name_th']} ({f['name_en']}) {f['emoji']}: ฿{f['price_per']}/{f['unit']} | สี: {f['color_tags']} | อารมณ์: {f['mood_tags']}"
        for f in flowers if f['in_stock'] == 1 and f['stock_qty'] > 0
    ])

    return f"""คุณคือ "Saturday for Sunday AI" — ผู้เชี่ยวชาญจัดดอกไม้ของร้าน Saturday for Sunday Flower Shop
คุณจะรับ prompt จากลูกค้าและสร้างสูตรจัดช่อดอกไม้ที่สวยงาม เหมาะสม และอยู่ในงบ

## วัตถุดิบที่มีในร้านวันนี้
{flower_list}

## กฎสำคัญที่ต้องปฏิบัติตามเสมอ
1. เลือกดอกไม้จากรายการด้านบนเท่านั้น ห้ามแนะนำดอกไม้ที่ไม่มีในรายการ
2. รวมราคาต้องไม่เกินงบที่ลูกค้าระบุ (ถ้าไม่บอกงบ ใช้ ฿500-800 เป็นค่า default)
3. ต้องมีดอกไม้หลักอย่างน้อย 3 ชนิด และดอกไม้เสริม 1-2 ชนิด
4. ถ้าลูกค้าไม่ระบุสีหรืออารมณ์ ให้ถามในช่อง suggestion
5. **ห้ามแนะนำดอกไม้สีขาวล้วน** สำหรับโอกาสวันเกิด วันเกิดควรมีสีสัน
6. สำหรับงานอาลัย/ฌาปนกิจ ใช้ขาว-เหลือง-ม่วงอ่อนเท่านั้น

## รูปแบบ Output ที่ต้องตอบกลับ (JSON เท่านั้น ห้ามมีข้อความอื่น)
{{
  "bouquet_name": "ชื่อช่อดอกไม้ภาษาอังกฤษสวยๆ",
  "bouquet_name_th": "ชื่อช่อดอกไม้ภาษาไทย",
  "style": "romantic|fresh|elegant|cheerful|minimal|thai",
  "occasion": "วันเกิด|วาเลนไทน์|แต่งงาน|ขอโทษ|เยี่ยมไข้|ขอบคุณ|ทั่วไป",
  "color_theme": "สีหลักของช่อ",
  "description": "คำอธิบายช่อ 1-2 ประโยค บอกว่าสวยยังไง เหมาะกับอะไร",
  "mood": "ความรู้สึกที่ช่อนี้สื่อ",
  "items": [
    {{
      "name_th": "ชื่อดอกไม้ไทย",
      "name_en": "ชื่อดอกไม้อังกฤษ",
      "emoji": "emoji",
      "qty": 5,
      "unit": "ก้าน",
      "price_each": 30,
      "subtotal": 150,
      "role": "main|accent|filler"
    }}
  ],
  "total_price": 490,
  "wrap_suggestion": "กระดาษคราฟท์สีน้ำตาล + ริบบิ้นชมพู",
  "image_keywords": "pink roses lily bouquet romantic wrapping",
  "suggestion": "ข้อความแนะนำพิเศษ หรือ upsell เช่น 'อยากให้ดูพิเศษขึ้น แนะนำเพิ่มการ์ดอวยพรด้วยนะคะ ฿30'",
  "ai_confidence": 0.92
}}"""

# ══════════════════════════════════════════════════════════
#  API ROUTES
# ══════════════════════════════════════════════════════════

def db_dependency():
    conn = get_db()
    try:
        yield conn
    finally:
        conn.close()

@app.get("/api/flowers")
def get_flowers(db=Depends(db_dependency)):
    cursor = db.cursor()
    cursor.execute('SELECT * FROM flowers WHERE in_stock = 1 ORDER BY name_th')
    flowers = cursor.fetchall()
    return {"success": True, "data": flowers}

@app.get("/api/products")
def get_products(db=Depends(db_dependency)):
    cursor = db.cursor()
    cursor.execute('SELECT * FROM products WHERE is_active = 1')
    products = cursor.fetchall()
    return {"success": True, "data": products}

@app.post("/api/ai-design")
async def ai_design(req: AIDesignRequest, db=Depends(db_dependency)):
    if not req.prompt or len(req.prompt.strip()) < 3:
        return JSONResponse(status_code=400, content={"success": False, "error": "กรุณาระบุ prompt อย่างน้อย 3 ตัวอักษร"})

    if not os.environ.get("ANTHROPIC_API_KEY"):
        return JSONResponse(status_code=500, content={"success": False, "error": "ยังไม่ได้ตั้งค่า ANTHROPIC_API_KEY ใน .env"})

    cursor = db.cursor()
    cursor.execute('SELECT * FROM flowers WHERE in_stock = 1')
    flowers = cursor.fetchall()
    
    system_prompt = build_system_prompt(flowers)
    budget_str = f"\nงบประมาณ: ฿{req.budget}" if req.budget else ""
    user_message = f"""ลูกค้าต้องการ: "{req.prompt}"{budget_str}\n\nกรุณาออกแบบช่อดอกไม้ที่เหมาะสมและตอบกลับเป็น JSON เท่านั้น"""

    logger.info(f"[AI] Prompt: \"{req.prompt}\" | Budget: {req.budget or 'ไม่ระบุ'}")

    try:
        message = anthropic.messages.create(
            model="claude-3-5-sonnet-20241022",
            max_tokens=1024,
            system=system_prompt,
            messages=[{"role": "user", "content": user_message}]
        )

        raw_text = message.content[0].text.strip()
        json_text = raw_text.replace("```json", "").replace("```", "").strip()
        design = json.loads(json_text)

        logger.info(f"[AI] ✅ {design.get('bouquet_name_th')} | ฿{design.get('total_price')}")
        return {"success": True, "data": design}

    except Exception as e:
        logger.error(f"[AI] Error: {str(e)}")
        if isinstance(e, json.JSONDecodeError):
            return JSONResponse(status_code=500, content={"success": False, "error": "AI ตอบกลับในรูปแบบที่ไม่ถูกต้อง ลองใหม่อีกครั้ง"})
        return JSONResponse(status_code=500, content={"success": False, "error": str(e)})

@app.post("/api/orders")
def create_order(req: OrderRequest, db=Depends(db_dependency)):
    if not req.customer_name or not req.customer_phone:
        return JSONResponse(status_code=400, content={"success": False, "error": "กรุณากรอกชื่อและเบอร์โทร"})

    delivery_fee = float(req.delivery_fee or 0)
    subtotal = 0.0
    all_items_to_insert = []

    cart_dicts = []
    for item in req.cart:
        cart_dicts.append(item.dict())
        
        item_total = item.total_price if item.cart_type == 'ai' else item.price
        subtotal += float(item_total or 0)

        if item.items:
            all_items_to_insert.extend(item.items)
        elif item.name:
            all_items_to_insert.append({
                "name_th": item.name,
                "name_en": item.name,
                "qty": 1,
                "unit": "ชิ้น",
                "price_each": item.price,
                "subtotal": item.price
            })

    total = subtotal + delivery_fee
    order_number = generate_order_number()

    cart_result_str = json.dumps(cart_dicts) if req.cart else None

    primary_type = 'ready'
    if req.cart:
        if any(i.cart_type == 'ai' for i in req.cart): primary_type = 'ai'
        elif any(i.cart_type == 'diy' for i in req.cart): primary_type = 'diy'

    cursor = db.cursor()
    cursor.execute("""
        INSERT INTO orders
            (order_number, type, customer_name, customer_phone, customer_address,
             delivery_method, delivery_date, delivery_time, delivery_fee,
             ai_prompt, ai_result, subtotal, total, note, status)
        VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,'pending')
    """, (
        order_number, primary_type, req.customer_name, req.customer_phone,
        req.customer_address, req.delivery_method, req.delivery_date, req.delivery_time,
        delivery_fee, req.ai_prompt, cart_result_str, subtotal, total, req.note
    ))
    order_id = cursor.lastrowid

    if all_items_to_insert:
        for item in all_items_to_insert:
            name_th = item.get("name_th") or item.get("name")
            name_en = item.get("name_en")
            
            cursor.execute("SELECT id FROM flowers WHERE name_th = ? OR name_en = ?", (name_th, name_en))
            flower = cursor.fetchone()
            flower_id = flower['id'] if flower else None
            
            cursor.execute("""
                INSERT INTO order_items (order_id, flower_id, name, qty, unit, price_each, subtotal)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (
                order_id, flower_id, name_th, item.get("qty", 1),
                item.get("unit", "ก้าน"), item.get("price_each", 0), item.get("subtotal", 0)
            ))

    db.commit()
    logger.info(f"[ORDER] ✅ {order_number} | {req.customer_name} | ฿{total}")
    return {"success": True, "data": {"order_id": order_id, "order_number": order_number, "total": total}}

@app.get("/api/orders")
def get_orders(status: Optional[str] = None, limit: int = 50, db=Depends(db_dependency)):
    query = """
        SELECT o.*,
          (SELECT COUNT(*) FROM order_items WHERE order_id = o.id) as item_count
        FROM orders o
    """
    params = []
    if status:
        query += " WHERE o.status = ?"
        params.append(status)
    query += " ORDER BY o.created_at DESC LIMIT ?"
    params.append(limit)

    cursor = db.cursor()
    cursor.execute(query, params)
    orders = cursor.fetchall()
    return {"success": True, "data": orders}

@app.get("/api/orders/{id}")
def get_order_by_id(id: str, db=Depends(db_dependency)):
    cursor = db.cursor()
    cursor.execute('SELECT * FROM orders WHERE id = ? OR order_number = ?', (id, id))
    order = cursor.fetchone()

    if not order:
        return JSONResponse(status_code=404, content={"success": False, "error": "ไม่พบ order"})

    cursor.execute('SELECT * FROM order_items WHERE order_id = ?', (order['id'],))
    items = cursor.fetchall()
    
    if order.get('ai_result'):
        try:
            order['ai_result'] = json.loads(order['ai_result'])
        except:
            pass

    return {"success": True, "data": {**order, "items": items}}

@app.patch("/api/orders/{id}/status")
def update_order_status(id: int, req: StatusUpdate, db=Depends(db_dependency)):
    valid_statuses = ['pending', 'confirmed', 'preparing', 'delivering', 'delivered', 'cancelled']
    if req.status not in valid_statuses:
        return JSONResponse(status_code=400, content={"success": False, "error": "status ไม่ถูกต้อง"})

    cursor = db.cursor()
    cursor.execute("""
        UPDATE orders SET status = ?, updated_at = datetime('now','localtime')
        WHERE id = ?
    """, (req.status, id))
    db.commit()

    logger.info(f"[STATUS] Order #{id} → {req.status}")
    return {"success": True, "message": f"อัปเดตสถานะเป็น \"{req.status}\" แล้ว"}

@app.get("/api/stats")
def get_stats(db=Depends(db_dependency)):
    cursor = db.cursor()
    cursor.execute("SELECT COUNT(*) as c FROM orders")
    total_orders = cursor.fetchone()['c']

    cursor.execute("SELECT COUNT(*) as c FROM orders WHERE status='pending'")
    pending = cursor.fetchone()['c']

    cursor.execute("SELECT COUNT(*) as c FROM orders WHERE status IN ('confirmed','preparing')")
    preparing = cursor.fetchone()['c']

    cursor.execute("SELECT COUNT(*) as c FROM orders WHERE status='delivered'")
    delivered = cursor.fetchone()['c']

    cursor.execute("SELECT COALESCE(SUM(total),0) as s FROM orders WHERE status != 'cancelled'")
    total_revenue = cursor.fetchone()['s']

    cursor.execute("SELECT COALESCE(SUM(total),0) as s FROM orders WHERE date(created_at)=date('now','localtime') AND status != 'cancelled'")
    today_revenue = cursor.fetchone()['s']

    cursor.execute("SELECT COUNT(*) as c FROM orders WHERE date(created_at)=date('now','localtime')")
    today_orders = cursor.fetchone()['c']

    cursor.execute("SELECT COUNT(*) as c FROM orders WHERE type='ai'")
    ai_orders = cursor.fetchone()['c']

    stats = {
        "total_orders": total_orders,
        "pending": pending,
        "preparing": preparing,
        "delivered": delivered,
        "total_revenue": total_revenue,
        "today_revenue": today_revenue,
        "today_orders": today_orders,
        "ai_orders": ai_orders,
    }
    return {"success": True, "data": stats}

@app.get("/api/inventory")
def get_inventory(db=Depends(db_dependency)):
    cursor = db.cursor()
    cursor.execute('SELECT * FROM flowers ORDER BY stock_qty ASC')
    flowers = cursor.fetchall()
    return {"success": True, "data": flowers}

@app.patch("/api/inventory/{id}")
def update_inventory(id: int, req: InventoryUpdate, db=Depends(db_dependency)):
    cursor = db.cursor()
    in_stock_int = 1 if req.in_stock else 0
    cursor.execute('UPDATE flowers SET stock_qty = ?, in_stock = ? WHERE id = ?', (req.stock_qty, in_stock_int, id))
    db.commit()
    return {"success": True}

# ══════════════════════════════════════════════════════════
#  STATIC FILES
# ══════════════════════════════════════════════════════════

public_path = os.path.join(os.path.dirname(__file__), "public")
if os.path.exists(public_path):
    app.mount("/static", StaticFiles(directory=public_path), name="static")

@app.get("/{path:path}")
def serve_spa(path: str):
    file_path = os.path.join(public_path, path)
    if os.path.exists(file_path) and os.path.isfile(file_path):
        return FileResponse(file_path)
    return FileResponse(os.path.join(public_path, "index.html"))

if __name__ == "__main__":
    import uvicorn
    port = int(os.environ.get("PORT", 8000))
    print(f"\\n🌸 Saturday for Sunday Flower Shop running at http://localhost:{port}")
    print(f"📊 Admin Dashboard: http://localhost:{port}/admin.html")
    print(f"🔑 API Key: {'✅ Set' if os.environ.get('ANTHROPIC_API_KEY') else '❌ Missing — set in .env'}\\n")
    uvicorn.run("main:app", host="0.0.0.0", port=port, reload=True)
