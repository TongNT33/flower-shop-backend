# 🌸 Saturday for Sunday Flower Shop — Prototype

ร้านดอกไม้ AI-Powered พร้อม Claude API, SQLite database และ Admin Dashboard

---

## 🚀 วิธีรัน (ทำตามลำดับ)

### 1. ติดตั้ง Node.js
ดาวน์โหลดจาก https://nodejs.org/ (แนะนำ version 18+)

### 2. Clone / วางโฟลเดอร์
```
flower-shop/
├── server.js
├── database.js
├── package.json
├── .env.example
└── public/
    ├── index.html   ← หน้าร้าน
    └── admin.html   ← Admin dashboard
```

### 3. ติดตั้ง dependencies
```bash
cd flower-shop
npm install
```

### 4. ตั้งค่า API Key
```bash
# Copy ไฟล์ example
cp .env.example .env

# เปิดไฟล์ .env แล้วใส่ API Key ของคุณ
# ไปสมัครที่ https://console.anthropic.com/
ANTHROPIC_API_KEY=sk-ant-xxxxxx...
```

### 5. รันเซิร์ฟเวอร์
```bash
node server.js

# หรือถ้าต้องการ auto-restart เมื่อแก้โค้ด:
npm run dev
```

### 6. เปิดเบราว์เซอร์
- **หน้าร้าน**: http://localhost:3000
- **Admin**: http://localhost:3000/admin.html

---

## 📁 โครงสร้าง Database (SQLite)

ไฟล์ `flower_shop.db` จะถูกสร้างอัตโนมัติเมื่อรันครั้งแรก

### ตาราง flowers
เก็บรายการดอกไม้และราคา — seed data 15 ชนิดพร้อมใช้

| คอลัมน์ | ประเภท | คำอธิบาย |
|---------|--------|----------|
| id | INTEGER | Primary key |
| name_th | TEXT | ชื่อภาษาไทย |
| name_en | TEXT | ชื่อภาษาอังกฤษ |
| price_per | REAL | ราคาต่อหน่วย |
| unit | TEXT | หน่วย (ก้าน/กำ/แขนง) |
| color_tags | TEXT | แท็กสี |
| mood_tags | TEXT | แท็กอารมณ์/โอกาส |
| stock_qty | INTEGER | จำนวนสต็อก |
| in_stock | INTEGER | 1=มี, 0=หมด |

### ตาราง orders
เก็บคำสั่งซื้อทั้งหมด

| คอลัมน์ | ประเภท | คำอธิบาย |
|---------|--------|----------|
| order_number | TEXT | เลข order เช่น SFS-20240518-1234 |
| type | TEXT | ready / diy / ai |
| customer_name | TEXT | ชื่อลูกค้า |
| ai_prompt | TEXT | prompt ที่ลูกค้าพิมพ์ |
| ai_result | TEXT | JSON ผลลัพธ์จาก AI |
| status | TEXT | pending → confirmed → preparing → delivering → delivered |

---

## 🤖 วิธีที่ AI ทำงาน

```
ลูกค้าพิมพ์ prompt
       ↓
server.js รับ POST /api/ai-design
       ↓
ดึงรายการดอกไม้จาก SQLite (เฉพาะที่มีสต็อก)
       ↓
สร้าง System Prompt แบบ dynamic
(ใส่รายการดอกไม้ + ราคา + กฎการจัด)
       ↓
ส่งหา Claude API (claude-sonnet-4)
       ↓
รับ JSON กลับมา → แสดงผลหน้าเว็บ
       ↓
ลูกค้ากดสั่งซื้อ → บันทึกลง SQLite
```

---

## 🔌 API Endpoints

| Method | Path | คำอธิบาย |
|--------|------|----------|
| GET | /api/products | รายการสินค้า |
| GET | /api/flowers | รายการดอกไม้ |
| POST | /api/ai-design | เรียก Claude API |
| POST | /api/orders | สร้าง order |
| GET | /api/orders | ดู order ทั้งหมด |
| GET | /api/orders/:id | ดู order เดียว |
| PATCH | /api/orders/:id/status | เปลี่ยนสถานะ |
| GET | /api/stats | สถิติ dashboard |
| GET | /api/inventory | สต็อกดอกไม้ |
| PATCH | /api/inventory/:id | อัปเดตสต็อก |

---

## 💡 ปรับแต่ง System Prompt

แก้ได้ในฟังก์ชัน `buildSystemPrompt()` ใน `server.js`

สิ่งที่ควรปรับ:
- เพิ่มกฎพิเศษตามวัฒนธรรมไทย
- เพิ่ม seasonal flowers
- ปรับ default budget
- เพิ่ม upsell logic

---

## 📦 ต่อยอด Phase 2

- [ ] เชื่อม Grab Express API
- [ ] LINE Notify เมื่อมี order ใหม่
- [ ] Image generation (DALL-E/Flux)
- [ ] Payment gateway (Omise/PromptPay)
- [ ] Deploy บน Railway / Render (ฟรี)
