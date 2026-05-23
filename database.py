import sqlite3
import os
import random
from datetime import datetime

DB_PATH = os.environ.get('DB_PATH', os.path.join(os.path.dirname(__file__), 'flower_shop.db'))

def dict_factory(cursor, row):
    d = {}
    for idx, col in enumerate(cursor.description):
        d[col[0]] = row[idx]
    return d

def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = dict_factory
    # Enable WAL mode
    conn.execute('PRAGMA journal_mode = WAL')
    return conn

def init_db():
    conn = get_db()
    cursor = conn.cursor()
    
    # Create tables
    cursor.executescript("""
        CREATE TABLE IF NOT EXISTS flowers (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            name_th     TEXT NOT NULL,
            name_en     TEXT NOT NULL,
            emoji       TEXT DEFAULT '🌸',
            price_per   REAL NOT NULL,
            unit        TEXT DEFAULT 'ก้าน',
            color_tags  TEXT DEFAULT '',
            mood_tags   TEXT DEFAULT '',
            in_stock    INTEGER DEFAULT 1,
            stock_qty   INTEGER DEFAULT 50,
            created_at  TEXT DEFAULT (datetime('now','localtime'))
        );

        CREATE TABLE IF NOT EXISTS products (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            name        TEXT NOT NULL,
            type        TEXT CHECK(type IN ('ready','diy','ai')) NOT NULL,
            description TEXT,
            price       REAL NOT NULL,
            image_emoji TEXT DEFAULT '💐',
            color_theme TEXT,
            is_active   INTEGER DEFAULT 1,
            created_at  TEXT DEFAULT (datetime('now','localtime'))
        );

        CREATE TABLE IF NOT EXISTS orders (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            order_number    TEXT UNIQUE NOT NULL,
            type            TEXT CHECK(type IN ('ready','diy','ai')) NOT NULL,
            customer_name   TEXT NOT NULL,
            customer_phone  TEXT NOT NULL,
            customer_address TEXT,
            delivery_method TEXT CHECK(delivery_method IN ('express','scheduled','pickup')) DEFAULT 'express',
            delivery_date   TEXT,
            delivery_time   TEXT,
            delivery_fee    REAL DEFAULT 0,
            ai_prompt       TEXT,
            ai_result       TEXT,
            product_id      INTEGER REFERENCES products(id),
            subtotal        REAL NOT NULL DEFAULT 0,
            total           REAL NOT NULL DEFAULT 0,
            note            TEXT,
            status          TEXT CHECK(status IN ('pending','confirmed','preparing','delivering','delivered','cancelled')) DEFAULT 'pending',
            created_at      TEXT DEFAULT (datetime('now','localtime')),
            updated_at      TEXT DEFAULT (datetime('now','localtime'))
        );

        CREATE TABLE IF NOT EXISTS order_items (
            id         INTEGER PRIMARY KEY AUTOINCREMENT,
            order_id   INTEGER NOT NULL REFERENCES orders(id),
            flower_id  INTEGER REFERENCES flowers(id),
            name       TEXT NOT NULL,
            qty        INTEGER NOT NULL,
            unit       TEXT DEFAULT 'ก้าน',
            price_each REAL NOT NULL,
            subtotal   REAL NOT NULL
        );
    """)
    conn.commit()

    # Seed flowers
    cursor.execute('SELECT name_th FROM flowers')
    existing_flowers = [row['name_th'] for row in cursor.fetchall()]
    
    flowers_data = [
        ('กุหลาบแดง',    'Red Rose',         '🌹', 35, 'ก้าน', 'แดง',         'รัก,โรแมนติก,วาเลนไทน์',    60),
        ('กุหลาบชมพู',   'Pink Rose',        '🌸', 30, 'ก้าน', 'ชมพู',        'หวาน,วันเกิด,ขอโทษ',        60),
        ('กุหลาบขาว',    'White Rose',       '🤍', 30, 'ก้าน', 'ขาว',         'บริสุทธิ์,แต่งงาน,อาลัย',   40),
        ('กุหลาบเหลือง', 'Yellow Rose',      '💛', 28, 'ก้าน', 'เหลือง',      'มิตรภาพ,ขอบคุณ,สดชื่น',     40),
        ('ลิลลี่ขาว',    'White Lily',       '🌷', 40, 'ก้าน', 'ขาว,ครีม',    'หรูหรา,แต่งงาน,สงบ',        30),
        ('ลิลลี่ชมพู',   'Pink Lily',        '🌸', 40, 'ก้าน', 'ชมพู',        'หวาน,วันเกิด,เป็นทางการ',   30),
        ('ทานตะวัน',     'Sunflower',        '🌻', 25, 'ก้าน', 'เหลือง,ส้ม',  'สดชื่น,แจ่มใส,เยี่ยมไข้',   50),
        ('เบบี้บรีธ',    "Baby's Breath",    '🤍', 20, 'กำ',   'ขาว',         'ทุกโอกาส,เสริมช่อ',          80),
        ('ยูคาลิปตัส',   'Eucalyptus',       '🌿', 15, 'แขนง', 'เขียว',       'ทุกโอกาส,เสริมช่อ,ธรรมชาติ',80),
        ('ดอกหน้าวัว',   'Anthurium',        '🌺', 45, 'ก้าน', 'แดง,ส้ม,ชมพู','เป็นทางการ,สวยงาม',          25),
        ('ดอกมะลิ',      'Jasmine',          '🌼', 10, 'กำ',   'ขาว',         'ไทย,หอม,บริสุทธิ์',          60),
        ('ดาวเรือง',     'Marigold',         '🌼', 12, 'ก้าน', 'เหลือง,ส้ม',  'สิริมงคล,ไทย,เปิดร้าน',      70),
        ('ออร์คิด',      'Orchid',           '💜', 55, 'ก้าน', 'ม่วง,ขาว,ชมพู','หรูหรา,พิเศษ,เป็นทางการ',    20),
        ('คาร์เนชั่น',   'Carnation',        '🌸', 20, 'ก้าน', 'แดง,ชมพู,ขาว','วันแม่,ขอบคุณ,รัก',           50),
        ('ลวงดอก',       'Ribbon & Wrap',    '🎀', 80, 'ชุด',  'ทุกสี',       'เสริมช่อ',                    100),
        ('ทิวลิป',       'Tulip',            '🌷', 60, 'ก้าน', 'ชมพู,เหลือง,ขาว','สวยงาม,หรูหรา,วันเกิด',      40),
        ('ไฮเดรนเยีย',    'Hydrangea',        '🌸', 120,'หัว',  'ฟ้า,ม่วง,ชมพู', 'หรูหรา,แต่งงาน,ขอโทษ',       15),
        ('พีโอนี',        'Peony',            '🌺', 150,'ก้าน', 'ชมพู,ขาว',     'หรูหรา,พรีเมียม,แต่งงาน',      10),
        ('เดซี่',        'Daisy',            '🌼', 15, 'ก้าน', 'ขาว,เหลือง',   'สดใส,น่ารัก,มิตรภาพ',        60),
        ('เยอบีร่า',      'Gerbera',          '🌸', 25, 'ก้าน', 'ส้ม,ชมพู,แดง', 'สดชื่น,เยี่ยมไข้,กำลังใจ',    50),
        ('คัตเตอร์',      'Cutter Aster',     '🌿', 15, 'กำ',   'ขาว,ม่วงอ่อน', 'ตกแต่ง,เสริมช่อ',            80),
    ]
    
    flowers_to_insert = [f for f in flowers_data if f[0] not in existing_flowers]
    if flowers_to_insert:
        cursor.executemany("""
            INSERT INTO flowers (name_th, name_en, emoji, price_per, unit, color_tags, mood_tags, stock_qty)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, flowers_to_insert)
        conn.commit()
        print(f"✅ Seeded {len(flowers_to_insert)} new flowers")

    # Seed products
    cursor.execute('SELECT COUNT(*) as c FROM products')
    product_count = cursor.fetchone()['c']
    if product_count == 0:
        products_data = [
            ('Romantic Blush',    'ready', 'กุหลาบชมพู + ลิลลี่ + เบบี้บรีธ ห่อกระดาษคราฟท์', 590, '💐', 'ชมพู'),
            ('Sunflower Joy',     'ready', 'ทานตะวัน + ดาวเรือง + ใบเฟิน สดใสแจ่มใส',           380, '🌻', 'เหลือง'),
            ('White Elegance',    'ready', 'กุหลาบขาว + ลิลลี่ขาว + ยูคาลิปตัส minimal',         620, '🤍', 'ขาว'),
            ('Garden Fresh Kit',  'diy',   'วัตถุดิบ 8-10 ชนิด + คู่มือจัด + กระดาษห่อ',          450, '🌿', 'เขียว'),
            ('Pastel Dream Kit',  'diy',   'วัตถุดิบโทนพาสเทล + ริบบิ้น + แจกัน mini',            550, '🎀', 'พาสเทล'),
            ('AI Custom Design',  'ai',    'ออกแบบเองด้วย AI prompt — ราคาขึ้นอยู่กับวัตถุดิบ',  0,   '✨', 'custom'),
        ]
        cursor.executemany("""
            INSERT INTO products (name, type, description, price, image_emoji, color_theme)
            VALUES (?, ?, ?, ?, ?, ?)
        """, products_data)
        conn.commit()
        print('✅ Seeded products table')
        
    conn.close()

def generate_order_number():
    d = datetime.now()
    ymd = d.strftime("%Y%m%d")
    rand = random.randint(1000, 9999)
    return f"SFS-{ymd}-{rand}"

if __name__ == "__main__":
    init_db()
