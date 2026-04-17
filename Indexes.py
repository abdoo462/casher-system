import sqlite3

conn = sqlite3.connect("pos_system.db")
c = conn.cursor()

# إنشاء فهارس لتسريع البحث
c.execute("CREATE INDEX IF NOT EXISTS idx_serial ON products(serial)")
c.execute("CREATE INDEX IF NOT EXISTS idx_name ON products(name)")
c.execute("CREATE INDEX IF NOT EXISTS idx_category ON products(category)")
conn.commit()
conn.close()

print("✅ تم إنشاء الفهارس بنجاح")
