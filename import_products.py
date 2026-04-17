import sqlite3
import pandas as pd

# اسم قاعدة البيانات
DB_FILE = "pos_system.db"

# تحميل ملف CSV
df = pd.read_csv("csv_export (1).csv")

# نختار الأعمدة اللي محتاجينها
df_needed = df[['SKU', 'Name', 'Stock', 'Sale price']].copy()

# نضيف عمود purchase_price بقيمة صفر مبدئيًا
df_needed['Purchase price'] = 0

# نبدأ الاتصال بقاعدة البيانات
conn = sqlite3.connect(DB_FILE)
c = conn.cursor()

# إنشاء الجدول لو مش موجود
c.execute("""
CREATE TABLE IF NOT EXISTS products (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    serial TEXT UNIQUE,
    name TEXT,
    quantity INTEGER,
    purchase_price REAL,
    sale_price REAL
)
""")

# إدخال البيانات
for _, row in df_needed.iterrows():
    try:
        c.execute("""
        INSERT OR IGNORE INTO products (serial, name, quantity, purchase_price, sale_price)
        VALUES (?, ?, ?, ?, ?)
        """, (
            str(row['SKU']),
            str(row['Name']),
            int(row['Stock']) if not pd.isna(row['Stock']) else 0,
            float(row['Purchase price']),
            float(row['Sale price']) if not pd.isna(row['Sale price']) else 0.0
        ))
    except Exception as e:
        print("❌ خطأ في الصف:", row['Name'], "-", e)

conn.commit()
conn.close()

print("✅ تم إضافة المنتجات بنجاح!")
