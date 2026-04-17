# update_products_columns.py
import sqlite3

DB_FILE = "pos_system.db"

def update_products_table():
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()

    # جلب الأعمدة الحالية
    c.execute("PRAGMA table_info(products)")
    existing_columns = [col[1] for col in c.fetchall()]

    # إضافة العمود purchase_price لو مش موجود
    if "purchase_price" not in existing_columns:
        c.execute("ALTER TABLE products ADD COLUMN purchase_price REAL")
        print("✅ تم إضافة العمود purchase_price")

    # إضافة العمود sale_price لو مش موجود
    if "sale_price" not in existing_columns:
        c.execute("ALTER TABLE products ADD COLUMN sale_price REAL")
        print("✅ تم إضافة العمود sale_price")

    # إضافة العمود repair_serial لو مش موجود
    if "repair_serial" not in existing_columns:
        c.execute("ALTER TABLE products ADD COLUMN repair_serial TEXT")
        print("✅ تم إضافة العمود repair_serial")

    conn.commit()
    conn.close()
    print("✅ تم تحديث الجدول بنجاح!")

if __name__ == "__main__":
    update_products_table()
