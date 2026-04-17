# file: update_db.py
import sqlite3

DB_FILE = "pos_system.db"

def update_products_table():
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()

    # جلب الأعمدة الحالية
    c.execute("PRAGMA table_info(products)")
    cols = [col[1] for col in c.fetchall()]

    # إضافة عمود storage إذا مش موجود
    if "storage" not in cols:
        c.execute("ALTER TABLE products ADD COLUMN storage TEXT DEFAULT '-'")
        print("✅ تم إضافة العمود storage")

    # إضافة عمود battery إذا مش موجود
    if "battery" not in cols:
        c.execute("ALTER TABLE products ADD COLUMN battery TEXT DEFAULT '-'")
        print("✅ تم إضافة العمود battery")

    conn.commit()
    conn.close()
    print("تم تحديث جدول المنتجات بنجاح!")

if __name__ == "__main__":
    update_products_table()
