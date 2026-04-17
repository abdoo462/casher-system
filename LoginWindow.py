# -*- coding: utf-8 -*-
"""
Dubai Store System - Login + Admin + Seller (متكامل)
"""

import os, sys, sqlite3
import tkinter as tk
from tkinter import ttk, messagebox
import customtkinter as ctk
from datetime import date
from datetime import datetime
import pandas as pd
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas
from tkinter import simpledialog
import subprocess
import arabic_reshaper
from bidi.algorithm import get_display
import win32print
import win32ui
import win32api
import barcode
from barcode.writer import ImageWriter
from PIL import Image, ImageDraw, ImageFont
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.units import mm






def resource_path(relative_path):
    """Get absolute path to resource, works for dev and for PyInstaller"""
    try:
        base_path = sys._MEIPASS  # PyInstaller temp folder
    except Exception:
        base_path = os.path.abspath(".")
    return os.path.join(base_path, relative_path)

font_path = resource_path("fonts/arial.ttf")
font = ImageFont.truetype(font_path, 20)

# # ================= إعداد الثيم والواجهة =================
# ctk.set_appearance_mode("light")  # أو "dark" حسب تفضيلك
# # ctk.set_default_color_theme("gray")  # يخلي الأزرار والإطارات رمادي موحد


# ================= إعدادات عامة =================
WIDTH, HEIGHT = 1024, 720
BG_COLOR = "#FBF7F2"
ACCENT_COLOR = "#5f5f5f"
CARD_BG = "#FFFFFF"
FONT_NAME = "Cairo"
DB_FILE = "dubai_store.db"
REPORTS_DIR = "reports"
os.makedirs(REPORTS_DIR, exist_ok=True)

SHOP_NAME = "دبي ستور لخدمات المحمول"
SHOP_PHONE = "01222969090"
SHOP_ADDRESS = "بلبيس - أمام صرافة الأهلى - بجوار حلوانى قصر الوالى"

ctk.set_appearance_mode("Light")
ctk.set_default_color_theme("blue")

# ================= قاعدة البيانات =================
import sqlite3

DB_FILE = "pos_system.db"

def init_db():
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()

    # ===== إنشاء جدول المستخدمين أولاً =====
    c.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE,
            password TEXT,
            role TEXT
        )
    """)

    # ===== إضافة مستخدم أدمن افتراضي (wael) =====
    # يُفضّل استخدام استعلامات مع المعاملات لحماية من SQL injection
    c.execute("SELECT * FROM users WHERE username = ?", ("wael",))
    if not c.fetchone():
        c.execute(
            "INSERT INTO users (username, password, role) VALUES (?, ?, ?)",
            ("wael", "01222969090", "admin")
        )


    # ===== إضافة بائع افتراضي =====
    c.execute("SELECT * FROM users WHERE username='seller'")
    if not c.fetchone():
        c.execute("INSERT INTO users (username, password, role) VALUES ('seller', '0000', 'seller')")

    #  # 🧱 جدول المستخدمين
    # c.execute("""
    #     CREATE TABLE IF NOT EXISTS users (
    #         id INTEGER PRIMARY KEY AUTOINCREMENT,
    #         username TEXT UNIQUE,
    #         password TEXT,
    #         role TEXT
    #     )
    # """)

    # 🧱 جدول المنتجات (بعد الإضافة)
    c.execute("""
        CREATE TABLE IF NOT EXISTS products (
            serial TEXT PRIMARY KEY,
            name TEXT,
            category TEXT,
            purchase_price REAL,
            sale_price REAL,
            quantity INTEGER,
            storage TEXT,
            battery TEXT,
            repair_serial TEXT,
            pdf_path TEXT
        )
    """)



    # 🧱 جدول المبيعات
    c.execute("""
        CREATE TABLE IF NOT EXISTS sales (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            shift_id INTEGER,
            product_name TEXT,
            quantity INTEGER,
            price REAL,
            total REAL,
            sale_time TEXT,
            is_return INTEGER DEFAULT 0,
            FOREIGN KEY(shift_id) REFERENCES shifts(id)
        )
    """)
    try:
        c.execute("ALTER TABLE sales ADD COLUMN invoice_no TEXT")
    except sqlite3.OperationalError:
        pass  # العمود موجود مسبقاً
    try:
        c.execute("ALTER TABLE sales ADD COLUMN date TEXT")
    except sqlite3.OperationalError:
        pass  # العمود موجود مسبقاً

    # تأكد أن جدول sales يحتوي على عمود original_sale_id
    c.execute("PRAGMA table_info(sales)")
    cols = [row[1] for row in c.fetchall()]
    if "original_sale_id" not in cols:
        c.execute("ALTER TABLE sales ADD COLUMN original_sale_id INTEGER")

    # التحقق من وجود العمود pdf_path
    c.execute("PRAGMA table_info(sales)")
    cols = [col[1] for col in c.fetchall()]
    if "pdf_path" not in cols:
        c.execute("ALTER TABLE sales ADD COLUMN pdf_path TEXT")
        print("✅ تم إضافة العمود pdf_path")

    # 🧱 تفاصيل المبيعات
    c.execute("""
        CREATE TABLE IF NOT EXISTS sales_items (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            sale_id INTEGER,
            product_serial TEXT,
            product_name TEXT,
            quantity INTEGER,
            unit_price REAL,
            total_price REAL,
            FOREIGN KEY(sale_id) REFERENCES sales(id),
            FOREIGN KEY(product_serial) REFERENCES products(serial)
        )
    """)
    try:
        c.execute("ALTER TABLE sales_items ADD COLUMN serial TEXT")
    except sqlite3.OperationalError:
        pass  # العمود موجود مسبقاً
    try:
        c.execute("ALTER TABLE sales_items ADD COLUMN name TEXT")
    except sqlite3.OperationalError:
        pass  # العمود موجود مسبقاً
    try:
        c.execute("ALTER TABLE sales_items ADD COLUMN qty TEXT")
    except sqlite3.OperationalError:
        pass  # العمود موجود مسبقاً
    try:
        c.execute("ALTER TABLE sales_items ADD COLUMN price TEXT")
    except sqlite3.OperationalError:
        pass  # العمود موجود مسبقاً
    conn.commit()
    
    


    # 🧱 جدول الشيفتات
    c.execute("""
        CREATE TABLE IF NOT EXISTS shifts (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        start_time TEXT,
        end_time TEXT,
        opening_cash REAL,
        closing_cash REAL,
        total_sales REAL,
        is_open INTEGER DEFAULT 1
)
""")

    # تحديث أي سطور ناقصة في sales_items
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='sales_items'")
    if c.fetchone():  # يعني الجدول موجود
        c.execute("""
            UPDATE sales_items
            SET product_serial = (
                SELECT serial FROM products WHERE products.name = sales_items.product_name
            )
            WHERE product_serial IS NULL
        """)
    conn.commit()

    
    # ===== إدخال منتجات تجريبية =====
    sample_products = [
        ("1001", "كابل شحن سريع", "إكسسوارات", 20.0, 50.0, 40),
        ("1002", "شاحن حائط 25W", "إكسسوارات", 45.0, 85.0, 30),
        ("1003", "جراب سيليكون آيفون", "إكسسوارات", 15.0, 35.0, 25),
        ("1004", "سماعات بلوتوث", "إلكترونيات", 100.0, 180.0, 20),
        ("1005", "زجاج حماية شاشة", "إكسسوارات", 5.0, 15.0, 100),
        ("1006", "باور بنك 10000mAh", "إلكترونيات", 120.0, 250.0, 15),
        ("1007", "كابل Type-C", "إكسسوارات", 10.0, 25.0, 50),
        ("1008", "سماعات سلكية", "إلكترونيات", 20.0, 50.0, 35),
    ]

    for p in sample_products:
        c.execute("SELECT serial FROM products WHERE serial=?", (p[0],))
        if not c.fetchone():
            # تحديث الأعمدة لتشمل الجديدة (storage, battery, repair_serial, pdf_path)
            c.execute("""
                INSERT INTO products (serial, name, category, purchase_price, sale_price, quantity, storage, battery, repair_serial, pdf_path)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                p[0],  # serial
                p[1],  # name
                p[2],  # category
                p[3],  # purchase_price
                p[4],  # sale_price
                p[5],  # quantity
                None,  # storage
                None,  # battery
                None,  # repair_serial
                None   # pdf_path
            ))


    conn.commit()
    conn.close()
    print("✅ تم تهيئة قاعدة البيانات وإنشاء جميع الجداول بنجاح")
    

    

def record_sale_to_db(shift_id, cart_items, total_amount, is_return=False):
    """تسجيل الفاتورة أو المرتجع في قاعدة البيانات"""
    import datetime
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()

    sale_time = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    # إضافة الفاتورة (بيع أو مرتجع)
    c.execute("""
        INSERT INTO sales (shift_id, total, sale_time, is_return)
        VALUES (?, ?, ?, ?)
    """, (shift_id, total_amount, sale_time, 1 if is_return else 0))
    sale_id = c.lastrowid

    # تفاصيل المنتجات
    for item in cart_items:
        name = item["name"]
        serial = item.get("serial", name)
        qty = int(item["qty"])
        price = float(item["price"])
        total = qty * price

        c.execute("""
            INSERT INTO sales_items (sale_id, product_serial, product_name, quantity, unit_price, total_price)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (sale_id, serial, name, qty, price, total))

        # تعديل المخزون حسب العملية
        if is_return:
            c.execute("UPDATE products SET quantity = quantity + ? WHERE serial=?", (qty, serial))
        else:
            c.execute("UPDATE products SET quantity = quantity - ? WHERE serial=?", (qty, serial))

    # تحديث إجمالي الشيفت فقط لو بيع
    if not is_return:
        c.execute("UPDATE shifts SET total_sales = total_sales + ? WHERE id=?", (total_amount, shift_id))

    conn.commit()
    conn.close()
    return sale_id





# بيانات افتراضية للمنتجات (مؤقتًا)
DUMMY_PRODUCTS = [
    ("1001", "كابل شحن سريع", 120.00, 10),
    ("1002", "شاحن أصلي سامسونج", 250.00, 5),
    ("1003", "سماعات بلوتوث", 300.00, 8),
    ("1004", "جراب شاومي", 80.00, 12),
    ("1005", "حافظة شاشة", 50.00, 15),
]



def check_user(username, password):
    conn = sqlite3.connect(DB_FILE, timeout=5)
    c = conn.cursor()
    c.execute("SELECT role FROM users WHERE username=? AND password=?", (username,password))
    row = c.fetchone()
    conn.close()
    return row[0] if row else None

def fetch_products():
    conn = sqlite3.connect(DB_FILE, timeout=5)
    c = conn.cursor()
    c.execute("SELECT serial,name,category,purchase_price,sale_price,quantity FROM products ORDER BY name")
    rows = c.fetchall()
    conn.close()
    return rows

def add_product_db(serial, name, category, purchase_price, sale_price, quantity, storage=None, battery=None, repair_serial=None):
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute("""
        INSERT INTO products (serial, name, category, purchase_price, sale_price, quantity, storage, battery, repair_serial)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (serial, name, category, purchase_price, sale_price, quantity, storage, battery, repair_serial))
    conn.commit()
    conn.close()



def update_product_db(serial, name, category, purchase, sale, qty):
    conn = sqlite3.connect(DB_FILE, timeout=5)
    c = conn.cursor()
    c.execute("UPDATE products SET name=?, category=?, purchase_price=?, sale_price=?, quantity=? WHERE serial=?",
              (name, category, purchase, sale, qty, serial))
    conn.commit()
    conn.close()

def delete_product_db(serial):
    conn = sqlite3.connect(DB_FILE, timeout=5)
    c = conn.cursor()
    c.execute("DELETE FROM products WHERE serial=?", (serial,))
    conn.commit()
    conn.close()

# ================= واجهة تسجيل الدخول =================
class LoginWindow:
    def __init__(self, root):
        self.root = root
        self.root.title("تسجيل الدخول - دبي ستور")
        self.root.geometry(f"{WIDTH}x{HEIGHT}")
        self.root.configure(fg_color=BG_COLOR)


        self.main_frame = ctk.CTkFrame(root, fg_color=CARD_BG, corner_radius=20, width=400, height=380)
        self.main_frame.place(relx=0.5, rely=0.5, anchor="center")

        ctk.CTkLabel(self.main_frame, text=SHOP_NAME, font=(FONT_NAME,24,"bold"), text_color="black").pack(pady=(20,10))
        self.username_entry = ctk.CTkEntry(self.main_frame, placeholder_text="اسم المستخدم", font=(FONT_NAME,14), height=45, corner_radius=10)
        self.username_entry.pack(pady=10, padx=20, fill="x")
        self.password_entry = ctk.CTkEntry(self.main_frame, placeholder_text="كلمة المرور", show="*", font=(FONT_NAME,14), height=45, corner_radius=10)
        self.password_entry.pack(pady=10, padx=20, fill="x")

        self.login_btn = ctk.CTkButton(self.main_frame, text="تسجيل الدخول", fg_color="#5f5f5f",
                                       hover_color="#5f5f5f", text_color="white", font=(FONT_NAME,14),
                                       height=45, corner_radius=10, command=self.login)
        self.login_btn.pack(pady=25, padx=20, fill="x")

        self.msg_label = ctk.CTkLabel(self.main_frame, text="", text_color="red", font=(FONT_NAME,14))
        self.msg_label.pack()

    from LoginWindow import DB_FILE
    def migrate_db():
        with sqlite3.connect(DB_FILE) as conn:
            cur = conn.cursor()
            # تأكد من عمود type في sales
            cur.execute("PRAGMA table_info(sales)")
            cols = [r[1] for r in cur.fetchall()]
            if "type" not in cols:
                cur.execute("ALTER TABLE sales ADD COLUMN type TEXT DEFAULT 'sale'")
            if "is_return" not in cols:
                cur.execute("ALTER TABLE sales ADD COLUMN is_return INTEGER DEFAULT 0")
            if "pdf_path" not in cols:
                cur.execute("ALTER TABLE sales ADD COLUMN pdf_path TEXT")
            conn.commit()
    def login(self):
        username = self.username_entry.get().strip()
        password = self.password_entry.get().strip()
        role = check_user(username,password)
        if role == "seller":
            self.root.destroy()
            seller_root = ctk.CTk()
            SellerUIWindow(seller_root, opening_cash=0.0)
            seller_root.mainloop()
        elif role == "admin":
            self.root.destroy()  # غلق نافذة Login
            AdminUIWindow()       # فتح واجهة الأدمن
        else:
            messagebox.showerror("خطأ", "الدور غير معروف")

    def ask_opening_cash(self):
        win = ctk.CTkInputDialog(text="💵 أدخل نقدية بداية الوردية:", title="فتح وردية جديدة")
        val = win.get_input()
        try:
            return float(val)
        except:
            messagebox.showwarning("تنبيه", "تم إلغاء فتح الوردية")
            return None

    def open_ui(self, role):
        self.root.destroy()  # اغلق نافذة تسجيل الدخول
        seller_root = ctk.CTk()
        SellerUIWindow(seller_root, opening_cash=0.0)
        seller_root.mainloop()

    def clean_serials_in_db():
        conn = sqlite3.connect(DB_FILE)
        c = conn.cursor()

        # حذف أي فراغات حول السيريال
        c.execute("UPDATE products SET serial = TRIM(serial)")
        c.execute("UPDATE sales_items SET product_serial = TRIM(product_serial)")

        # اجعل كل الحروف في نفس الحالة (Lowercase مثلاً)
        c.execute("UPDATE products SET serial = LOWER(serial)")
        c.execute("UPDATE sales_items SET product_serial = LOWER(product_serial)")

        conn.commit()
        conn.close()




# ================= واجهة الأدمن =================
class AdminUIWindow:
    def __init__(self):
        self.root = ctk.CTk()
        self.root.title("لوحة تحكم الأدمن - دبي ستور")
        self.root.geometry(f"{WIDTH}x{HEIGHT}")
        self.root.configure(fg_color="#5f5f5f")
        self.build_ui()
        self.root.mainloop()
        self.ensure_sales_columns()
       
    
    def ensure_sales_columns(self):
        try:
            conn = sqlite3.connect(DB_FILE)
            c = conn.cursor()
            c.execute("ALTER TABLE sales ADD COLUMN original_sale_id INTEGER")
            conn.commit()
            conn.close()
        except:
            pass  # موجود بالفعل → تجاهل
   
    def build_ui(self):
        # شريط علوي
        self.top_bar = ctk.CTkFrame(self.root, height=50, fg_color="#5f5f5f")
        self.top_bar.pack(side="top", fill="x")
        ctk.CTkLabel(self.top_bar, text=SHOP_NAME, font=(FONT_NAME,16,"bold"), text_color="white").pack(side="left", padx=16)
        ctk.CTkButton(self.top_bar, text="تسجيل خروج", fg_color="white", text_color="black", command=self.logout).pack(side="right", padx=16, pady=8)

        # شريط جانبي
        self.sidebar = ctk.CTkFrame(self.root, width=220, fg_color="#FFF2E0")
        self.sidebar.pack(side="left", fill="y")
        ctk.CTkButton(self.sidebar, text="➕ إضافة منتج", width=190, fg_color="#5f5f5f", command=self.show_add).pack(pady=8)
        ctk.CTkButton(self.sidebar, text="✏️ تعديل / حذف", width=190, fg_color="#5f5f5f", command=self.show_edit).pack(pady=8)
        ctk.CTkButton(self.sidebar, text="📊 تقارير", width=190, fg_color="#5f5f5f", command=self.show_reports).pack(pady=8)
        ctk.CTkButton(self.sidebar, text="📦 المخزن", width=190, fg_color="#5f5f5f", command=self.show_stock).pack(pady=8)
        ctk.CTkButton(self.sidebar, text="↩️ مرتجع", width=190, fg_color="#5f5f5f", command=self.show_returns).pack(pady=8)
        # زر التقرير الشهري
        ctk.CTkButton(
            self.sidebar,
            text="📊 تقرير شهري",
            width=190,
            fg_color="#5f5f5f",
            command=self.monthly_report  # اسم الدالة اللي هتعملها
        ).pack(pady=8)

        # المنطقة الرئيسية
        self.main_area = ctk.CTkFrame(self.root, fg_color=CARD_BG)
        self.main_area.pack(side="left", fill="both", expand=True, padx=12, pady=12)
        self.clear_main_area = lambda: [w.destroy() for w in self.main_area.winfo_children()]

        self.show_add()
    from LoginWindow import LoginWindow

    def logout(self):
        confirm = messagebox.askyesno("تأكيد", "هل تريد تسجيل الخروج؟")
        if confirm:
            self.root.destroy()  # غلق نافذة الأدمن

            # فتح نافذة تسجيل الدخول من جديد
            login_root = ctk.CTk()
            from LoginWindow import LoginWindow  # استيراد الكلاس
            LoginWindow(login_root)
            login_root.mainloop()

            


    # ----- إضافة منتج -----
    def show_add(self):
        self.clear_main_area()
        frame = ctk.CTkFrame(self.main_area, fg_color=CARD_BG)
        frame.pack(fill="both", expand=True)
        ctk.CTkLabel(frame, text="إضافة منتج جديد", font=(FONT_NAME, 26, "bold"), text_color=ACCENT_COLOR).pack(pady=8)

        form = ctk.CTkFrame(frame, fg_color="#FFFFFF")
        form.pack(padx=12, pady=8, fill="x")

        # الحقول الأساسية
        self.e_serial = ctk.CTkEntry(form, placeholder_text="السيريال")
        self.e_name = ctk.CTkEntry(form, placeholder_text="اسم المنتج")

        ctk.CTkLabel(form, text="الفئة:", font=(FONT_NAME, 14)).pack(pady=(10, 2))
        self.category_var = ctk.StringVar(value="موبايلات")
        self.e_cat = ctk.CTkComboBox(
            form,
            values=["موبايلات", "إكسسوارات", "صيانة"],
            variable=self.category_var,
            command=self.on_category_change
        )

        self.e_purchase = ctk.CTkEntry(form, placeholder_text="سعر الجملة")
        self.e_sale = ctk.CTkEntry(form, placeholder_text="سعر البيع")
        self.e_qty = ctk.CTkEntry(form, placeholder_text="الكمية")

        # ترتيب العرض
        self.e_serial.pack(fill="x", pady=4)
        self.e_name.pack(fill="x", pady=4)
        self.e_cat.pack(fill="x", pady=4)
        self.e_purchase.pack(fill="x", pady=4)
        self.e_sale.pack(fill="x", pady=4)
        self.e_qty.pack(fill="x", pady=4)

        # إطار الحقول الإضافية حسب الفئة
        self.extra_frame = ctk.CTkFrame(form, fg_color="transparent")
        self.extra_frame.pack(fill="x", pady=5)
        self.show_mobile_fields()  # الافتراضي "موبايلات"

        ctk.CTkButton(frame, text="💾 حفظ المنتج", fg_color="#5f5f5f", command=self.save_new_product).pack(pady=12)


    def on_category_change(self, choice):
        """تغيير الحقول حسب الفئة"""
        # مسح الحقول الإضافية القديمة
        for widget in self.extra_frame.winfo_children():
            widget.destroy()

        # نخفي الكل الأول
        self.e_purchase.pack_forget()
        self.e_sale.pack_forget()
        self.e_qty.pack_forget()

        # ثم نعرض المناسب حسب الاختيار
        if choice == "موبايلات":
            self.e_purchase.pack(fill="x", pady=4)
            self.e_sale.pack(fill="x", pady=4)
            self.e_qty.pack(fill="x", pady=4)
            self.show_mobile_fields()

        elif choice == "إكسسوارات":
            self.e_purchase.pack(fill="x", pady=4)
            self.e_sale.pack(fill="x", pady=4)
            self.e_qty.pack(fill="x", pady=4)
            # لا حاجة لحقول إضافية

        elif choice == "صيانة":
            # في حالة الصيانة: فقط السيريال والاسم وحقول الصيانة
            self.show_repair_fields()



    

    def show_mobile_fields(self):
        ctk.CTkLabel(self.extra_frame, text="مساحة التخزين:", font=(FONT_NAME, 13)).pack(pady=2)
        self.e_storage = ctk.CTkEntry(self.extra_frame, placeholder_text="مثال: 128GB")
        self.e_storage.pack(fill="x", pady=2)

        ctk.CTkLabel(self.extra_frame, text="سعة البطارية:", font=(FONT_NAME, 13)).pack(pady=2)
        self.e_battery = ctk.CTkEntry(self.extra_frame, placeholder_text="مثال: 5000mAh")
        self.e_battery.pack(fill="x", pady=2)


    def show_repair_fields(self):
        ctk.CTkLabel(self.extra_frame, text="سيريال الجهاز للصيانة:", font=(FONT_NAME, 13)).pack(pady=2)
        self.e_repair_serial = ctk.CTkEntry(self.extra_frame, placeholder_text="سيريال الجهاز")
        self.e_repair_serial.pack(fill="x", pady=2)

    def print_image_raw_gdi(self, image_path, printer_name):
        import win32print, win32ui
        from PIL import Image, ImageWin

        hprinter = win32print.OpenPrinter(printer_name)
        pdc = win32ui.CreateDC()
        pdc.CreatePrinterDC(printer_name)

        pdc.StartDoc(image_path)
        pdc.StartPage()

        img = Image.open(image_path)
        dib = ImageWin.Dib(img)

        # 🧭 مقاس الورقة من الطابعة
        printable_area = pdc.GetDeviceCaps(8), pdc.GetDeviceCaps(10)
        printer_size = pdc.GetDeviceCaps(110), pdc.GetDeviceCaps(111)

        # نملأ الورقة بالكامل بدون تصغير
        x1 = int((printer_size[0] - printable_area[0]) / 2)
        y1 = int((printer_size[1] - printable_area[1]) / 2)
        x2 = x1 + printable_area[0]
        y2 = y1 + printable_area[1]

        dib.draw(pdc.GetHandleOutput(), (x1, y1, x2, y2))
        pdc.EndPage()
        pdc.EndDoc()
        pdc.DeleteDC()
        win32print.ClosePrinter(hprinter)


    def print_barcode_label(self, serial, name, price, category, storage, battery, qty=1):
        import os, sys, win32print
        from barcode import Code128
        from barcode.writer import ImageWriter
        from PIL import Image, ImageDraw, ImageFont
        import arabic_reshaper
        from bidi.algorithm import get_display
        from tkinter import messagebox
        from io import BytesIO

        try:
            PRINTER_NAME = "Xprinter XP-235B"

            printers = [p[2] for p in win32print.EnumPrinters(2)]
            if PRINTER_NAME not in printers:
                messagebox.showwarning("تنبيه", f"لم يتم العثور على الطابعة ({PRINTER_NAME})")
                return

            DPI = 203
            MM_PER_INCH = 25.4
            width_mm, height_mm = 40, 30
            label_width = int(width_mm / MM_PER_INCH * DPI)
            label_height = int(height_mm / MM_PER_INCH * DPI)

            def resource_path(relative_path):
                try:
                    base_path = sys._MEIPASS
                except Exception:
                    base_path = os.path.abspath(".")
                return os.path.join(base_path, relative_path)

            font_path = resource_path("fonts/Amiri-Regular.ttf")
            if not os.path.exists(font_path):
                font_path = resource_path("arial.ttf")
            if not os.path.exists(font_path):
                raise FileNotFoundError("❌ ملف الخط غير موجود")

            def get_font(size): return ImageFont.truetype(font_path, size)
            def rtl(txt): return get_display(arabic_reshaper.reshape(str(txt)))

            for _ in range(qty):
                img = Image.new("RGB", (label_width, label_height), "white")
                draw = ImageDraw.Draw(img)

                # 🟩 مسافة علوية
                margin = 5
                top_margin = margin + 10

                # 🏪 اسم المتجر بالأعلى
                store_name = rtl("Dubai Store")
                font_store = get_font(28)
                w = draw.textlength(store_name, font=font_store)
                draw.text(((label_width - w) / 2, top_margin ), store_name, font=font_store, fill="black")
                top_margin += 45  # 🔻 نزول بعد اسم المحل

                # 🧾 الباركود
                buf = BytesIO()
                Code128(serial, writer=ImageWriter()).write(buf, {"font_size": 0, "text_distance": 0})
                buf.seek(0)
                barcode_img = Image.open(buf).convert("RGB")
                barcode_width = label_width - 38
                barcode_height = int(label_height * 0.15)
                barcode_img = barcode_img.resize((barcode_width, barcode_height))
                barcode_x = (label_width - barcode_width) // 2
                img.paste(barcode_img, (barcode_x, top_margin))
                top_margin += barcode_height   # 🔻 نزول بعد الباركود

                # 📦 اسم المنتج
                font_name = get_font(38)
                product_text = rtl(name)
                w = draw.textlength(product_text, font=font_name)
                draw.text(((label_width - w) / 2, top_margin), product_text, font=font_name, fill="black")
                top_margin += 32  # 🔻 نزول بعد الاسم

                # 💡 التفاصيل أو السعر حسب الفئة
                font_details = get_font(35)
                category_lower = str(category).strip().lower()
                top_margin += 10

                if category_lower in ["موبايلات", "موبايل", "mobile", "mobiles" , "صيانة"]:
                    # 🔢 رقم السيريال فقط للموبايلات
                    font_serial = get_font(28)
                    serial_text = str(serial)
                    w = draw.textlength(serial_text, font=font_serial)
                    draw.text(((label_width - w) / 2, top_margin), serial_text, font=font_serial, fill="black")
                    top_margin += 25  # 🔻 نزول بعد السيريال

                    # 🔋 تفاصيل البطارية والتخزين
                    details = []
                    if battery:
                        details.append(f"بطارية: {battery}")
                    if storage:
                        details.append(f"سعة: {storage}")
                    if details:
                        details_text = rtl(" | ".join(details))
                        w = draw.textlength(details_text, font=font_details)
                        draw.text(((label_width - w) / 2, top_margin + 10), details_text, font=font_details, fill="black")

                elif any(x in category_lower for x in ["اكسسو", "accesso", "إكسسوارات"]):
                    # 💰 السعر فقط مع الاكسسوارات (بدون سيريال)
                    price_text = rtl(f"{price} ج.م")
                    w = draw.textlength(price_text, font=font_details)
                    draw.text(((label_width - w) / 2, top_margin + 10), price_text, font=font_details, fill="black")


               
                # 🖼️ حفظ الصورة المؤقتة
                label_path = f"label_{serial}.png"
                img.save(label_path, dpi=(DPI, DPI))

                # ✅ الطباعة الفعلية بالحجم الكامل
                self.print_image_raw_gdi(label_path, PRINTER_NAME)

            print("✅ تم طباعة الباركود بالحجم الكامل وبالتنسيق الجديد بنجاح")
            print("DEBUG:", category, battery, storage)


        except Exception as e:
            import traceback
            messagebox.showerror("خطأ", f"حدث خطأ أثناء الطباعة:\n{e}\n\n{traceback.format_exc()}")




    
    def save_new_product(self):
        serial = self.e_serial.get().strip() if hasattr(self, "e_serial") else ""
        name = self.e_name.get().strip()
        cat = self.e_cat.get().strip() if hasattr(self, "e_cat") else ""
        
        # البيانات الإضافية حسب الفئة
        storage_entry = getattr(self, "e_storage", None)
        battery_entry = getattr(self, "e_battery", None)
        repair_entry = getattr(self, "e_repair_serial", None)

        # قراءة القيم بأمان
        try:
            storage_val = storage_entry.get().strip() if storage_entry else None
        except Exception:
            storage_val = None

        try:
            battery_val = battery_entry.get().strip() if battery_entry else None
        except Exception:
            battery_val = None

        try:
            repair_serial_val = repair_entry.get().strip() if repair_entry else None
        except Exception:
            repair_serial_val = None


        # تحقق من الحقول المطلوبة
        if not name:
            messagebox.showerror("خطأ","الاسم مطلوب")
            return
        if cat != "صيانة" and (not serial or not hasattr(self, "e_purchase") or not hasattr(self, "e_sale") or not hasattr(self, "e_qty")):
            messagebox.showerror("خطأ","السيريال والأسعار والكمية مطلوبة")
            return

        # القيم الرقمية فقط إذا مش صيانة
        if cat != "صيانة":
            try:
                purchase = float(self.e_purchase.get().strip())
                sale = float(self.e_sale.get().strip())
                qty = int(self.e_qty.get().strip())
            except:
                messagebox.showerror("خطأ","تأكد من إدخال القيم بشكل صحيح")
                return
        else:
            purchase = sale = qty = None
            if cat == "صيانة":
                repair_serial_val = "yes"
                


        try:
            add_product_db(serial, name + (" - صيانة" if cat=="صيانة" else ""), cat, purchase, sale, qty, storage_val, battery_val, repair_serial_val)
            messagebox.showinfo("تم","تمت إضافة المنتج بنجاح")
            self.print_barcode_label(
                serial,                                      # رقم السيريال
                name + (" - صيانة" if cat == "صيانة" else ""),  # الاسم (مع تمييز الصيانة)
                sale or 0,                                   # السعر
                cat,                                         # الفئة category
                storage_val,                                 # السعة storage
                battery_val,                                 # البطارية battery
                qty or 1                                     # الكمية
            )


            
            # 🧹 مسح الحقول بعد الإضافة
            for e in [getattr(self, f) for f in ["e_serial", "e_name", "e_cat", "e_purchase", "e_sale", "e_qty"] if hasattr(self, f)]:
                try:
                    e.delete(0, "end")  # لو Entry
                except AttributeError:
                    try:
                        e.set("")  # لو ComboBox
                    except Exception:
                        pass

            # ✅ إعادة القيمة الافتراضية للفئة
            self.e_cat.set("موبايلات")

        except sqlite3.IntegrityError:
            messagebox.showerror("خطأ","السيريال موجود بالفعل")




    # ----- تعديل / حذف -----
    def show_edit(self):
        self.clear_main_area()
        frame = ctk.CTkFrame(self.main_area, fg_color=CARD_BG)
        frame.pack(fill="both", expand=True)
        ctk.CTkLabel(frame, text="تعديل / حذف المنتجات", font=(FONT_NAME,16,"bold"), text_color=ACCENT_COLOR).pack(pady=8)

        cols = ("serial","name","category","purchase","sale","qty")
        self.tv = ttk.Treeview(frame, columns=cols, show="headings")
        for col,txt in zip(cols,("السيريال","الاسم","الفئة","سعر الجملة","سعر البيع","الكمية")):
            self.tv.heading(col, text=txt)
        self.tv.pack(fill="both", expand=True)

        btn_frame = ctk.CTkFrame(frame, fg_color=CARD_BG)
        btn_frame.pack(pady=8)
        ctk.CTkButton(btn_frame, text="فتح للتعديل", fg_color="#5f5f5f", command=self.open_edit_window).pack(side="left", padx=6)
        ctk.CTkButton(btn_frame, text="حذف", fg_color="#5f5f5f", command=self.delete_selected_product).pack(side="left", padx=6)
        ctk.CTkButton(btn_frame, text="تحديث", fg_color=ACCENT_COLOR, command=self.load_products).pack(side="left", padx=6)

        self.load_products()

    def load_products(self):
        for row in self.tv.get_children():
            self.tv.delete(row)
        for p in fetch_products():
            self.tv.insert("", "end", values=p)

    def open_edit_window(self):
        selected = self.tv.focus()
        if not selected:
            return
        values = self.tv.item(selected,"values")
        serial = values[0]

        win = ctk.CTkToplevel(self.root)
        win.title("تعديل المنتج")
        win.geometry("400x400")
        win.configure(fg_color=CARD_BG)

        e_name = ctk.CTkEntry(win)
        e_name.pack(pady=6)
        e_name.insert(0, values[1])
        e_cat = ctk.CTkEntry(win)
        e_cat.pack(pady=6)
        e_cat.insert(0, values[2])
        e_purchase = ctk.CTkEntry(win)
        e_purchase.pack(pady=6)
        e_purchase.insert(0, values[3])
        e_sale = ctk.CTkEntry(win)
        e_sale.pack(pady=6)
        e_sale.insert(0, values[4])
        e_qty = ctk.CTkEntry(win)
        e_qty.pack(pady=6)
        e_qty.insert(0, values[5])

        def save_update():
            try:
                update_product_db(serial,e_name.get(),e_cat.get(),float(e_purchase.get()),float(e_sale.get()),int(e_qty.get()))
                messagebox.showinfo("تم","تم التحديث")
                win.destroy()
                self.load_products()
            except Exception as e:
                messagebox.showerror("خطأ",str(e))

        ctk.CTkButton(win, text="حفظ التعديلات", fg_color=ACCENT_COLOR, command=save_update).pack(pady=12)

    def delete_selected_product(self):
        selected = self.tv.focus()
        if not selected:
            return
        serial = self.tv.item(selected,"values")[0]
        if messagebox.askyesno("تأكيد","هل تريد حذف المنتج؟"):
            delete_product_db(serial)
            self.load_products()

   

    def open_reports_window(self):
        # المسار لمجلد التقارير داخل مجلد البرنامج
        folder_path = os.path.join(os.getcwd(), "reports")  

        if os.path.exists(folder_path):
            os.startfile(folder_path)  # يفتح المجلد في مستعرض الملفات
        else:
            messagebox.showerror("خطأ", "مجلد التقارير غير موجود")

    # زر التقارير
        reports_button = ctk.CTkButton(
            self.root,
            text="📊 التقارير",
            fg_color="#5f5f5f",
            hover_color="#5f5f5f",
            font=("Tajawal", 18),
            width=250,
            height=50,
            command=self.open_reports_window
        )
        reports_button.pack(pady=20)
    def show_reports(self):
        """فتح مجلد التقارير مباشرة"""
        try:
            # المسار للمجلد الذي يحتوي على التقارير
            reports_dir = os.path.join(os.getcwd(), "reports")  # عدّل حسب مكان مجلد التقارير
            if not os.path.exists(reports_dir):
                messagebox.showwarning("مجلد غير موجود", f"مجلد {reports_dir} غير موجود!")
                return

            # فتح المجلد حسب نظام التشغيل
            if sys.platform.startswith('darwin'):  # macOS
                subprocess.call(['open', reports_dir])
            elif os.name == 'nt':  # Windows
                os.startfile(reports_dir)
            elif os.name == 'posix':  # Linux
                subprocess.call(['xdg-open', reports_dir])
        except Exception as e:
            messagebox.showerror("خطأ", f"تعذر فتح مجلد التقارير:\n{e}")
    # تجربة التشغيل المباشر
    # if __name__ == "__main__":
    #     AdminUIWindow()
    
      # ===================== إدارة المخزون (Admin only) =====================
    def show_stock(self):
        """نافذة عرض المخزون مع إمكانية تعديل الكميات (أدمن فقط)"""
        try:
            win = ctk.CTkToplevel(self.root)
            win.title("📦 إدارة المخزون")
            win.geometry("800x500")
            frame = ctk.CTkFrame(win, fg_color=CARD_BG)
            frame.pack(fill="both", expand=True, padx=10, pady=10)

            cols = ("serial", "name", "category", "purchase_price", "sale_price", "qty")
            tree = ttk.Treeview(frame, columns=cols, show="headings", height=18)
            self.stock_tree = tree  # علشان الدالة refresh_stock_tree تقدر توصلها

            
            for col, txt in zip(cols, ("السيريال","الاسم","الفئة","سعر الجملة","سعر البيع","الكمية")):
                tree.heading(col, text=txt)
                tree.column(col, width=120)
            tree.pack(fill="both", expand=True, side="left", padx=6, pady=6)

            # تحميل البيانات
        

                        # بعد إنشاء الـ tree
            conn = sqlite3.connect(DB_FILE)
            c = conn.cursor()
            c.execute("SELECT serial, name, category, purchase_price, sale_price, quantity FROM products")
            rows = c.fetchall()
            for row in rows:
                tree.insert("", "end", values=row)
            conn.close()



            # لوحة أدوات التعديل
            tools = ctk.CTkFrame(win, width=220, fg_color="#FFF2E0")
            tools.pack(fill="y", side="right", padx=6, pady=6)
            def on_edit():
                sel = tree.focus()
                if not sel:
                    messagebox.showwarning("تنبيه", "اختر منتج أولاً")
                    return
                vals = tree.item(sel, "values")
                serial = vals[0]
                # اطلب كمية جديدة
                try:
                    new_qty = simpledialog.askinteger("تعديل الكمية", f"أدخل الكمية الجديدة لـ {vals[1]}:", minvalue=0)
                    if new_qty is None:
                        return
                    conn = sqlite3.connect(DB_FILE)
                    c = conn.cursor()
                    c.execute("UPDATE products SET quantity=? WHERE serial=?", (new_qty, serial))
                    conn.commit()
                    conn.close()
                    tree.item(sel, values=(vals[0], vals[1], vals[2], vals[3], vals[4], new_qty))
                    messagebox.showinfo("تم", "تم تحديث الكمية بنجاح")
                except Exception as e:
                    messagebox.showerror("خطأ", str(e))
            def on_add():
                # نافذة بسيطة لإضافة منتج جديد
                add_win = ctk.CTkToplevel(win)
                add_win.title("إضافة منتج")
                add_win.geometry("360x380")
                f = ctk.CTkFrame(add_win, fg_color=CARD_BG)
                f.pack(fill="both", expand=True, padx=8, pady=8)
                e_serial = ctk.CTkEntry(f, placeholder_text="السيريال")
                e_name = ctk.CTkEntry(f, placeholder_text="اسم المنتج")
                e_cat = ctk.CTkEntry(f, placeholder_text="الفئة")
                e_purchase = ctk.CTkEntry(f, placeholder_text="سعر الجملة")
                e_sale = ctk.CTkEntry(f, placeholder_text="سعر البيع")
                e_qty = ctk.CTkEntry(f, placeholder_text="الكمية")
                for w in (e_serial,e_name,e_cat,e_purchase,e_sale,e_qty):
                    w.pack(fill="x", pady=6)
                def save_new():
                    try:
                        add_product_db(e_serial.get().strip(), e_name.get().strip(), e_cat.get().strip(),
                                        float(e_purchase.get()), float(e_sale.get()), int(e_qty.get()))
                        messagebox.showinfo("تم", "تمت إضافة المنتج")
                        add_win.destroy()
                        win.destroy()
                        self.show_stock()  # إعادة فتح لتحديث القائمة
                    except Exception as ee:
                        messagebox.showerror("خطأ", str(ee))
                ctk.CTkButton(f, text="حفظ", fg_color=ACCENT_COLOR, command=save_new).pack(pady=8)
                def on_delete():
                    sel = tree.focus()
                    if not sel:
                        messagebox.showwarning("تنبيه", "اختر منتج أولاً")
                        return
                    serial = tree.item(sel, "values")[0]
                    if messagebox.askyesno("تأكيد", "هل تريد حذف المنتج؟"):
                        delete_product_db(serial)
                        tree.delete(sel)
                        messagebox.showinfo("تم", "تم حذف المنتج")

                ctk.CTkButton(tools, text="✏️ تعديل الكمية", fg_color="#5f5f5f", command=on_edit).pack(fill="x", pady=6)
                ctk.CTkButton(tools, text="➕ إضافة منتج", fg_color=ACCENT_COLOR, command=on_add).pack(fill="x", pady=6)
                ctk.CTkButton(tools, text="🗑️ حذف منتج", fg_color="#5f5f5f", command=on_delete).pack(fill="x", pady=6)
        except Exception as e:
            messagebox.showerror("خطأ", f"تعذر فتح نافذة المخزون:\n{e}")
    def refresh_stock_tree(self):
        """إعادة تحميل بيانات المخزون في treeview إذا كانت النافذة مفتوحة"""
        try:
            if hasattr(self, 'stock_tree'):  # تأكد إن الـ tree موجود
                for i in self.stock_tree.get_children():
                    self.stock_tree.delete(i)
                conn = sqlite3.connect(DB_FILE)
                c = conn.cursor()
                c.execute("SELECT serial, name, category, purchase_price, sale_price, quantity FROM products")
                for row in c.fetchall():
                    self.stock_tree.insert("", "end", values=row)
                conn.close()
        except:
            pass

            
    # ===================== المرتجعات (Admin only) =====================
    def show_returns(self):
        """نافذة معالجة المرتجعات — كامل الفاتورة أو منتج معين"""
        try:
            win = ctk.CTkToplevel(self.root)
            win.title("↩️ مرتجعات")
            win.geometry("760x520")
            frame = ctk.CTkFrame(win, fg_color=CARD_BG)
            frame.pack(fill="both", expand=True, padx=10, pady=10)

            ctk.CTkLabel(frame, text="اختر الفاتورة من الشيفت الحالي:", font=(FONT_NAME,14,"bold"), text_color=ACCENT_COLOR).pack(pady=8)

            # جلب فواتير الشيفت المفتوح حاليا (is_open=1 في shifts) أو حسب وقت اليوم
            conn = sqlite3.connect(DB_FILE)
            c = conn.cursor()
            # احصل على id الشيفت المفتوح
            c.execute("SELECT id FROM shifts WHERE is_open=1 ORDER BY id DESC LIMIT 1")
            sh = c.fetchone()
            if not sh:
                conn.close()
                messagebox.showwarning("تنبيه", "لا يوجد شيفت مفتوح حالياً.")
                return
            current_shift_id = sh[0]

            # جلب الفواتير للشيفت الحالي
            c.execute("SELECT id, sale_time, total, is_return FROM sales WHERE shift_id=? ORDER BY id DESC", (current_shift_id,))
            sales = c.fetchall()
            conn.close()

            if not sales:
                messagebox.showinfo("بيانات", "لا توجد فواتير في الشيفت الحالي.")
                return

            # dropdown للفواتير
            sales_map = {f"#{r[0]} - {r[1]} - إجمالي: {r[2]:.2f}": r for r in sales}
            var_sale = tk.StringVar(value=list(sales_map.keys())[0])
            dropdown = ctk.CTkOptionMenu(frame, values=list(sales_map.keys()), variable=var_sale, width=520)
            dropdown.pack(pady=8)

            # زر لعرض محتويات الفاتورة المحددة
            def show_contents():
                sel_key = var_sale.get()
                sale_row = sales_map.get(sel_key)
                if not sale_row:
                    messagebox.showerror("خطأ", "لم يتم العثور على الفاتورة المحددة.")
                    return
                sale_id = sale_row[0]
                is_return = sale_row[3]
                if is_return == 1:
                    messagebox.showinfo("معلومة", "هذه الفاتورة موسومة بأنها مرتجعة بالفعل.")
                    return

                # جلب محتويات الفاتورة
                conn = sqlite3.connect(DB_FILE)
                c = conn.cursor()
                c.execute("""SELECT id, product_serial, product_name, quantity, unit_price, total_price
                            FROM sales_items WHERE sale_id=?""", (sale_id,))
                items = c.fetchall()
                conn.close()

                if not items:
                    messagebox.showinfo("بيانات", "لا توجد منتجات لهذه الفاتورة.")
                    return

                # نافذة عرض المنتجات داخل الفاتورة
                items_win = ctk.CTkToplevel(win)
                items_win.title(f"محتويات الفاتورة #{sale_id}")
                items_win.geometry("760x420")

                tree = ttk.Treeview(items_win, columns=("id","serial","name","qty","unit","total"), show="headings", height=12)
                for col, txt in zip(("id","serial","name","qty","unit","total"), ("رقم","السيريال","الاسم","الكمية","سعر الوحدة","الإجمالي")):
                    tree.heading(col, text=txt)
                    tree.column(col, width=120)
                tree.pack(fill="both", expand=True, padx=8, pady=8)

                for it in items:
                    tree.insert("", "end", values=it)

                # اختيار نوع المرتجع: كامل أو منتج معين
                choice_frame = ctk.CTkFrame(items_win)
                choice_frame.pack(pady=6)
                var_choice = tk.StringVar(value="partial")
                ctk.CTkRadioButton(choice_frame, text="مرتجع منتج معين", variable=var_choice, value="partial").grid(row=0, column=0, padx=6)
                ctk.CTkRadioButton(choice_frame, text="مرتجع كامل للفاتورة", variable=var_choice, value="full").grid(row=0, column=1, padx=6)

                # لو مرتجع جزئي: اختيار صف وادخال كمية
                qty_entry = ctk.CTkEntry(items_win, placeholder_text="كمية المرتجع (للجزئي)")
                qty_entry.pack(pady=6)

                def process():
                    mode = var_choice.get()
                    if mode == "full":
                        # تنفيذ مرتجع كامل
                        if not messagebox.askyesno("تأكيد", "هل تريد عمل مرتجع كامل لهذه الفاتورة؟"):
                            return
                        self._process_full_return(sale_id)
                        items_win.destroy()
                        messagebox.showinfo("تم", "تمت معالجة المرتجع الكامل بنجاح")
                    else:
                        sel = tree.focus()
                        if not sel:
                            messagebox.showwarning("تنبيه", "اختر المنتج الذي تريد إرجاعه من القائمة")
                            return
                        row = tree.item(sel, "values")
                        # row format: (id, product_serial, product_name, quantity, unit_price, total_price)
                        si_id = int(row[0])
                        serial = str(row[1])
                        name = str(row[2])
                        qty_orig = int(row[3])
                        unit_price = float(row[4])
                        try:
                            qty_to_return = int(qty_entry.get().strip())
                        except:
                            messagebox.showerror("خطأ", "ادخل كمية صحيحة للمرتجع")
                            return
                        if qty_to_return <= 0 or qty_to_return > qty_orig:
                            messagebox.showerror("خطأ", f"الكمية غير صالحة. الحد الأقصى: {qty_orig}")
                            return
                        # تنفيذ المرتجع الجزئي
                        self._process_partial_return(sale_id, si_id, serial, name, qty_to_return, unit_price)
                        items_win.destroy()
                        messagebox.showinfo("تم", "تمت معالجة المرتجع الجزئي بنجاح")

                ctk.CTkButton(items_win, text="تنفيذ المرتجع", fg_color=ACCENT_COLOR, command=process).pack(pady=8)

            ctk.CTkButton(frame, text="عرض محتويات الفاتورة", fg_color=ACCENT_COLOR, command=show_contents).pack(pady=8)

        except Exception as e:
            messagebox.showerror("خطأ", f"تعذر فتح نافذة المرتجعات:\n{e}")

    def _process_full_return(self, sale_id):
        """
        معالجة المرتجع الكامل: ننشئ فاتورة مرتجع جديدة تحوي كل العناصر الأصلية بكميات سالبة.
        لا نعدل الفاتورة الأصلية (نعلّمها is_return=1 فقط).
        """
        try:
            with sqlite3.connect(DB_FILE) as conn:
                cur = conn.cursor()
                # جلب سطور الفاتورة الأصلية
                cur.execute("""SELECT product_serial, product_name, quantity, unit_price 
                            FROM sales_items WHERE sale_id=?""", (sale_id,))
                rows = cur.fetchall()
                if not rows:
                    messagebox.showwarning("تنبيه", "لا توجد منتجات في الفاتورة الأصلية.")
                    return

                # جهّز قائمة return_items
                return_items = []
                for serial, name, qty, unit_price in rows:
                    # تأكد من صلاحية البيانات
                    serial = (serial or "").strip()
                    if not serial:
                        # لو مافيش سيريال: حاول البحث بالاسم بدلًا من السيريال (fallback)
                        cur.execute("SELECT serial FROM products WHERE name=? LIMIT 1", (name,))
                        s = cur.fetchone()
                        serial = s[0] if s else ""
                    return_items.append({"serial": serial, "name": name, "qty": int(qty), "unit_price": float(unit_price)})

                # احصل على shift_id من الفاتورة الأصلية
                cur.execute("SELECT shift_id FROM sales WHERE id=?", (sale_id,))
                row = cur.fetchone()
                shift_id = row[0] if row else None

                # أنشئ فاتورة مرتجع جديدة
                new_return_id = self.create_return_sale(original_sale_id=sale_id, return_items=return_items, shift_id=shift_id)

                # علّم الفاتورة الأصلية بأنها مرتجعة
                cur.execute("UPDATE sales SET is_return=1 WHERE id=?", (sale_id,))

                conn.commit()

                messagebox.showinfo("تم", f"تم إنشاء فاتورة مرتجع #{new_return_id} بنجاح")

        except Exception as e:
            messagebox.showerror("خطأ", f"فشل أثناء معالجة المرتجع الكامل:\n{e}")


    def _process_partial_return(self, sale_id, sales_item_id, serial, name, qty_to_return, unit_price):
        """
        معالجة مرتجع جزئي: ننشئ فاتورة مرتجع جديدة تحتوي سطر واحد (أو ندمج أسطر متعددة إذا مطلوب).
        qty_to_return يجب أن تكون موجبة.
        """
        try:
            serial = (serial or "").strip()
            with sqlite3.connect(DB_FILE) as conn:
                cur = conn.cursor()

                # إن لم يكن serial موجود، حاول إيجاده بالاسم
                if not serial:
                    cur.execute("SELECT serial FROM products WHERE name=? LIMIT 1", (name,))
                    r = cur.fetchone()
                    serial = r[0] if r else ""

                # تأكد من المنتج في المخزون
                cur.execute("SELECT quantity, sale_price FROM products WHERE serial=?", (serial,))
                pr = cur.fetchone()
                if not pr:
                    messagebox.showerror("خطأ", f"المنتج {name} (serial={serial}) غير موجود في المخزون.")
                    return

                # جهّز عنصر المرتجع
                unit_price = float(pr[1]) if pr[1] is not None else float(unit_price or 0.0)
                return_items = [{"serial": serial, "name": name, "qty": int(qty_to_return), "unit_price": unit_price}]

                # احصل shift_id من الفاتورة الأصلية
                cur.execute("SELECT shift_id FROM sales WHERE id=?", (sale_id,))
                r = cur.fetchone()
                shift_id = r[0] if r else None

                # أنشئ فاتورة مرتجع جديدة للسطر الجزئي
                new_return_id = self.create_return_sale(original_sale_id=sale_id, return_items=return_items, shift_id=shift_id)

                # علّم الفاتورة الأصلية بأنها مرتجعة (نضع 1 لأن صار فيها على الأقل جزئي)
                cur.execute("UPDATE sales SET is_return=1 WHERE id=?", (sale_id,))

                conn.commit()

                messagebox.showinfo("تم", f"تم إنشاء فاتورة مرتجع #{new_return_id} (جزئي) بنجاح")

        except Exception as e:
            messagebox.showerror("خطأ", f"فشل أثناء معالجة المرتجع الجزئي:\n{e}")
        
    def create_return_sale(self, original_sale_id, return_items, shift_id):
        """
        إنشاء فاتورة مرتجع جديدة في جدول sales و sales_items
        return_items = [{serial, name, qty, unit_price}, ...]
        الكمية تكون موجبة — وأنا هحوّلها سالبة تلقائياً
        """
        import datetime
        with sqlite3.connect(DB_FILE) as conn:
            cur = conn.cursor()

            # حساب إجمالي المرتجع (سالب)
            total_return = 0.0
            for item in return_items:
                total_return += item["qty"] * item["unit_price"]
            total_return = -abs(total_return)  # نخلي دايمة سالب

            # إنشاء فاتورة جديدة في جدول sales
            cur.execute("""
                INSERT INTO sales (shift_id, total, sale_time, is_return, original_sale_id)
                VALUES (?, ?, ?, 1, ?)
            """, (shift_id, total_return, datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"), original_sale_id))
            new_sale_id = cur.lastrowid

            # إضافة البنود في sales_items بكميات سالبة
            for item in return_items:
                qty = -abs(item["qty"])  # نخليها سالبة
                total_price = qty * item["unit_price"]
                cur.execute("""
                    INSERT INTO sales_items (sale_id, product_serial, product_name, quantity, unit_price, total_price)
                    VALUES (?, ?, ?, ?, ?, ?)
                """, (new_sale_id, item["serial"], item["name"], qty, item["unit_price"], total_price))

                # إرجاع الكمية إلى المخزون (+)
                cur.execute("UPDATE products SET quantity = quantity + ? WHERE serial=?",
                            (abs(item["qty"]), item["serial"]))

            conn.commit()
            return new_sale_id

    def monthly_report(self):
        """🗓️ توليد وطباعة تقرير شهري لجميع المبيعات والمرتجعات"""
        try:
            import os, sqlite3, calendar, subprocess, time
            from datetime import datetime
            from tkinter import messagebox
            from PIL import Image, ImageDraw, ImageFont
            import arabic_reshaper
            from bidi.algorithm import get_display
            import pandas as pd
            from reportlab.lib.units import mm
            from reportlab.pdfgen import canvas
            from reportlab.pdfbase import pdfmetrics
            from reportlab.pdfbase.ttfonts import TTFont
            import win32print

            DB_FILE = "pos_system.db"
            printer_name = win32print.GetDefaultPrinter()
            today = datetime.now()

            # 🧩 الاتصال بقاعدة البيانات
            conn = sqlite3.connect(DB_FILE)
            cur = conn.cursor()

            first_day = today.replace(day=1).strftime("%Y-%m-%d 00:00:00")
            last_day = today.replace(day=calendar.monthrange(today.year, today.month)[1]).strftime("%Y-%m-%d 23:59:59")

            # 🔹 المبيعات
            cur.execute("""
                SELECT si.product_name, SUM(si.quantity) as total_qty, si.unit_price, SUM(si.total_price) as total_price
                FROM sales_items si
                JOIN sales s ON si.sale_id = s.id
                WHERE s.sale_time BETWEEN ? AND ?
                GROUP BY si.product_name, si.unit_price
            """, (first_day, last_day))
            sales_data = cur.fetchall()

            if not sales_data:
                messagebox.showinfo("تنبيه", "لا توجد مبيعات لهذا الشهر.")
                conn.close()
                return

            # 🔹 المرتجعات
            cur.execute("""
                SELECT si.product_name, SUM(-si.quantity) as total_qty, si.unit_price, SUM(-si.total_price) as total_price
                FROM sales_items si
                JOIN sales s ON si.sale_id = s.id
                WHERE s.sale_time BETWEEN ? AND ? AND si.quantity < 0
                GROUP BY si.product_name, si.unit_price
            """, (first_day, last_day))
            returns_data = cur.fetchall()
            conn.close()

            # 🔹 تحويل البيانات لقواميس
            sales_list = [{"product_name": r[0], "quantity": r[1], "unit_price": r[2], "total_price": r[3]} for r in sales_data]
            returns_list = [{"product_name": r[0], "quantity": r[1], "unit_price": r[2], "total_price": r[3]} for r in returns_data]

            total_sales = sum(r["total_price"] for r in sales_list)
            total_returns = sum(r["total_price"] for r in returns_list)
            net_total = total_sales - total_returns
            total_items = sum(r["quantity"] for r in sales_list)

            # 📁 مجلد التقرير
            os.makedirs("reports/monthly", exist_ok=True)
            base_name = f"monthly_report_{today.strftime('%Y-%m')}"
            excel_path = os.path.join("reports/monthly", base_name + ".xlsx")
            pdf_path = os.path.join("reports/monthly", base_name + ".pdf")
            img_path = os.path.join("reports/monthly", base_name + ".png")

            # ===== 🖼️ إنشاء الصورة بارتفاع تلقائي =====
            line_h = 45
            header_height = 300
            items_height = len(sales_list) * line_h
            footer_height = 250
            img_height = header_height + items_height + footer_height

            # 🔸 حد أدنى للطول
            img_height = max(img_height, 700)

            img = Image.new("RGB", (600, img_height), "white")
            draw = ImageDraw.Draw(img)
            font_path = os.path.join(os.getcwd(), "fonts", "Amiri-Regular.ttf")

            def draw_rtl(text, y, size=26):
                reshaped = arabic_reshaper.reshape(str(text))
                bidi_txt = get_display(reshaped)
                f = ImageFont.truetype(font_path, size)
                draw.text((580, y), bidi_txt, font=f, fill="black", anchor="ra")

            y = 30

            # 🔹 رأس التقرير
            draw_rtl("🗓️ تقرير شهري - دبي ستور", y, size=32); y += line_h
            draw_rtl(f"الشهر: {today.strftime('%B %Y')}", y, size=26); y += line_h
            draw_rtl("--------------------------------", y, size=24); y += line_h
            draw_rtl("المنتج     الكمية     السعر     الإجمالي", y, size=22); y += line_h
            draw_rtl("--------------------------------", y, size=24); y += line_h

            # 🛍️ المنتجات
            for item in sales_list:
                text = f"{item['product_name']}   {item['quantity']}   {item['unit_price']:.2f}   {item['total_price']:.2f}"
                draw_rtl(text, y, size=22)
                y += line_h

            # 🔻 الإجماليات
            draw_rtl("--------------------------------", y, size=22); y += line_h
            draw_rtl(f"عدد المنتجات: {len(sales_list)}", y, size=22); y += line_h
            draw_rtl(f"إجمالي الكمية: {total_items}", y, size=22); y += line_h
            draw_rtl(f"إجمالي المبيعات: {total_sales:.2f} ج.م", y, size=24); y += line_h
            draw_rtl(f"إجمالي المرتجعات: {total_returns:.2f} ج.م", y, size=24); y += line_h
            draw_rtl(f"صافي الشهر: {net_total:.2f} ج.م", y, size=26); y += line_h
            draw_rtl("شكرًا لاختياركم دبي ستور ❤️", y, size=24); y += line_h

            img.save(img_path)
            print(f"✅ تم حفظ الصورة بنجاح في: {img_path}")

            # ===== 🖨️ الطباعة =====
            paint_path = r"C:\Windows\System32\mspaint.exe"
            subprocess.run([paint_path, "/pt", img_path, printer_name])

            # ===== 📊 حفظ Excel =====
            df_sales = pd.DataFrame(sales_list)
            df_returns = pd.DataFrame(returns_list)
            with pd.ExcelWriter(excel_path, engine="openpyxl") as writer:
                df_sales.to_excel(writer, sheet_name="Sales", index=False)
                df_returns.to_excel(writer, sheet_name="Returns", index=False)
                summary = pd.DataFrame([{
                    "Total Sales": total_sales,
                    "Total Returns": total_returns,
                    "Net Total": net_total,
                    "Total Items": total_items,
                    "Report Date": today.strftime("%Y-%m-%d %H:%M")
                }])
                summary.to_excel(writer, sheet_name="Summary", index=False)

            # ===== 🧾 PDF =====
            page_width = 80 * mm
            page_height = max(600, (len(sales_list) + 15) * 6 * mm)  # ← ارتفاع PDF تلقائي
            pdf = canvas.Canvas(pdf_path, pagesize=(page_width, page_height))

            try:
                pdfmetrics.registerFont(TTFont("ArabicAmiri", font_path))
                font_name = "ArabicAmiri"
            except:
                font_name = "Helvetica"

            y = page_height - 8 * mm
            line_h = 6 * mm

            def draw_rtl_pdf(text, yy, size=9):
                reshaped = arabic_reshaper.reshape(str(text))
                bidi_txt = get_display(reshaped)
                pdf.setFont(font_name, size)
                pdf.drawRightString(page_width - 4 * mm, yy, bidi_txt)

            draw_rtl_pdf("🗓️ تقرير شهري - دبي ستور", y); y -= line_h
            draw_rtl_pdf(f"الشهر: {today.strftime('%B %Y')}", y); y -= line_h
            draw_rtl_pdf("--------------------------------", y); y -= line_h

            for item in sales_list:
                draw_rtl_pdf(f"{item['product_name']}   {item['quantity']}   {item['unit_price']:.2f}   {item['total_price']:.2f}", y)
                y -= line_h

            draw_rtl_pdf("--------------------------------", y); y -= line_h
            draw_rtl_pdf(f"صافي الشهر: {net_total:.2f} ج.م", y); y -= line_h
            draw_rtl_pdf("شكرًا لاختياركم دبي ستور ❤️", y)
            pdf.save()

            messagebox.showinfo("تم", f"✅ تم طباعة التقرير الشهري وحفظ PDF وExcel:\n{excel_path}\n{pdf_path}")

        except Exception as e:
            import traceback
            messagebox.showerror("خطأ", f"حدث خطأ أثناء توليد التقرير الشهري:\n{e}\n\n{traceback.format_exc()}")



            


    # ================= إعدادات عامة =================
BG_COLOR = "#FBF7F2"
ACCENT_COLOR = "#FF8A47"
FONT = ("Tahoma", 13, "bold")
# ================= واجهة البائع =================
class SellerUIWindow:
    def __init__(self,root, opening_cash):
        self.root = root
        self.root.title("واجهة البائع - دبي ستور")
        self.root.geometry(f"{WIDTH}x{HEIGHT}")
        self.root.configure(fg_color=BG_COLOR)
         # ======= هنا نتحقق من الشيفت المفتوح أو نفتح شيفت جديد =======
        conn = sqlite3.connect(DB_FILE)
        c = conn.cursor()
        self.page_limit = 50     # عدد المنتجات في كل صفحة
        self.page_offset = 0     # البداية من أول صفحة


        # البحث عن شيفت مفتوح
        c.execute("SELECT id, opening_cash FROM shifts WHERE is_open = 1 ORDER BY start_time DESC LIMIT 1")
        open_shift = c.fetchone()
        
        if open_shift:
            self.current_shift_id = open_shift[0]
            self.opening_cash = open_shift[1]
            conn.close()
        else:
            # طلب فتح شيفت جديد
            opening_cash = simpledialog.askfloat("فتح وردية جديدة", "أدخل النقدية الحالية في الدرج:")
            if opening_cash is None:
                messagebox.showwarning("تنبيه", "يجب إدخال قيمة لفتح الشيفت.")
                conn.close()
                return  # لا تفتح الشيفت بدون نقدية
            c.execute(
                "INSERT INTO shifts (start_time, opening_cash, total_sales, is_open) VALUES (datetime('now'), ?, 0, 1)",
                (opening_cash,)
            )
            self.current_shift_id = c.lastrowid
            self.opening_cash = opening_cash
            conn.commit()
            conn.close()


        self.cart = {}  # {serial: {name, price, qty}}
        self.build_ui()
        self.root.mainloop()
        
    def clear_main_area(self):
        if hasattr(self, "main_area"):
            for widget in self.main_area.winfo_children():
                widget.destroy()

    def build_ui(self):
        global total_var

        # الإطار الرئيسي
        self.main_frame = ctk.CTkFrame(self.root, fg_color=BG_COLOR)
        self.main_frame.pack(fill="both", expand=True, padx=8, pady=8)

        # ======== يسار: المنتجات ========
        self.left_panel = ctk.CTkFrame(self.main_frame, fg_color=BG_COLOR)
        self.left_panel.pack(side="left", fill="both", expand=True, padx=6, pady=6)

        # ======== يمين: السلة والأوامر ========
        self.right_panel = ctk.CTkFrame(self.main_frame, width=350, fg_color="#FFF6ED")
        self.right_panel.pack(side="right", fill="y", padx=6, pady=6)

        # ===================== المنتجات =====================
        ctk.CTkLabel(self.left_panel, text="🛍️ المنتجات المتاحة", font=(FONT_NAME, 18, "bold")).pack(pady=8)

        # إدخال باركود السيريال
        barcode_frame = ctk.CTkFrame(self.left_panel, fg_color="#FFF6ED")
        barcode_frame.pack(fill="x", pady=6)
        ctk.CTkLabel(barcode_frame, text="📦 إدخال سيريال المنتج:", font=(FONT_NAME, 13)).pack(side="left", padx=5)
        self.barcode_entry = ctk.CTkEntry(barcode_frame, placeholder_text="امسح الباركود هنا", width=200)
        self.barcode_entry.pack(side="left", padx=5)
        self.barcode_entry.bind("<Return>", self.add_by_barcode)    

        # إطار المنتجات
        self.products_frame = ctk.CTkScrollableFrame(self.left_panel, fg_color="#FAFAFA")
        self.products_frame.pack(fill="both", expand=True, padx=6, pady=6)
        self.root.after(50, self.load_products_buttons)

        # ===================== السلة =====================
        ctk.CTkLabel(self.right_panel, text="🧾 سلة المشتريات", font=(FONT_NAME, 16, "bold")).pack(pady=8)
        self.total_var = tk.StringVar(value="الإجمالي: 0.00 جنيه")
        ctk.CTkLabel(self.right_panel, textvariable=self.total_var, font=(FONT_NAME, 14),
                    text_color=ACCENT_COLOR).pack(pady=5)

        self.prod_tree = ttk.Treeview(self.right_panel,
                                    columns=("name", "qty", "unit", "total"),
                                    show="headings", height=10)
        for col, txt in zip(("name", "qty", "unit", "total"), ("المنتج", "الكمية", "سعر الوحدة", "الإجمالي")):
            self.prod_tree.heading(col, text=txt)
            self.prod_tree.column(col, width=100)
        self.prod_tree.pack(fill="x", padx=6, pady=6)

        # ===================== أزرار اختيار الكمية =====================
        qty_frame = ctk.CTkFrame(self.right_panel, fg_color="#FFF6ED")
        qty_frame.pack(fill="x", pady=8)
        ctk.CTkLabel(qty_frame, text="🔢 اختر الكمية:", font=(FONT_NAME, 13)).pack(pady=3)

        # أزرار 1-9
        qty_buttons = ctk.CTkFrame(qty_frame, fg_color="#FFF6ED")
        qty_buttons.pack()
        for i in range(1, 10):
            ctk.CTkButton(qty_buttons, text=str(i), width=35, height=35, fg_color=ACCENT_COLOR,
                        command=lambda x=i: self.set_quantity(x)).grid(row=(i - 1) // 3, column=(i - 1) % 3, padx=3, pady=3)

        # إدخال كمية مخصصة
        custom_qty_frame = ctk.CTkFrame(qty_frame, fg_color="#FFF6ED")
        custom_qty_frame.pack(pady=5)
        ctk.CTkButton(custom_qty_frame, text="0", width=35, height=35, fg_color=ACCENT_COLOR,
                    command=lambda: self.set_quantity(0)).grid(row=0, column=0, padx=3)
        self.custom_qty_entry = ctk.CTkEntry(custom_qty_frame, width=50, height=35, justify="center")
        self.custom_qty_entry.grid(row=0, column=1, padx=3)
        ctk.CTkButton(custom_qty_frame, text="✔️", width=35, height=35, fg_color="#0ca811",
                    command=self.confirm_custom_qty).grid(row=0, column=2, padx=3)

        # ===================== أزرار العمليات =====================
        btns_frame = ctk.CTkFrame(self.right_panel, fg_color="#FFF6ED")
        btns_frame.pack(fill="x", pady=8)
        ctk.CTkButton(btns_frame, text="❌ حذف منتج", fg_color="#5f5f5f",
                    command=self.remove_selected_item).pack(pady=4)
        ctk.CTkButton(btns_frame, text="🧾 طباعة فاتورة", fg_color="#5f5f5f",
                    command=self.print_invoice).pack(pady=4)
        ctk.CTkButton(btns_frame, text="📜 عرض آخر الفواتير", fg_color="#5f5f5f",
                    command=self.show_invoices).pack(pady=4)
        ctk.CTkButton(btns_frame, text="📊 إنهاء الشيفت", fg_color="#5f5f5f",
                    command=self.end_shift).pack(pady=4)
        ctk.CTkButton(btns_frame, text="🚪 خروج", fg_color="#6C757D",
                    command=self.logout).pack(pady=4)

        # إضافة عمود is_open في shifts إذا لم يكن موجود
        conn = sqlite3.connect(DB_FILE)
        c = conn.cursor()
        c.execute("PRAGMA table_info(shifts)")
        cols = [col[1] for col in c.fetchall()]
        if "is_open" not in cols:
            c.execute("ALTER TABLE shifts ADD COLUMN is_open INTEGER DEFAULT 1")
            print("✅ تم إضافة عمود is_open إلى جدول shifts")
        conn.commit()
        conn.close()

    # ============================ إضافة المنتج بالباركود ============================
    def add_by_barcode(self, event):
        serial = self.barcode_entry.get().strip()
        if not serial:
            return
        try:
            conn = sqlite3.connect(DB_FILE)
            c = conn.cursor()
            c.execute("SELECT serial, name, sale_price, quantity FROM products WHERE serial=?", (serial,))
            product = c.fetchone()
            conn.close()
            if not product:
                messagebox.showwarning("غير موجود", f"السيريال {serial} غير موجود في قاعدة البيانات.")
                self.barcode_entry.delete(0, "end")
                return
            serial, name, price, available_qty = product
            if available_qty <= 0:
                messagebox.showwarning("نفاذ المخزون", f"المنتج {name} غير متاح حالياً.")
                self.barcode_entry.delete(0, "end")
                return
            self.add_to_cart(serial, name, price)
            self.barcode_entry.delete(0, "end")
        except Exception as e:
            messagebox.showerror("خطأ", f"حدث خطأ أثناء قراءة الباركود:\n{e}")

    # ============================ تأكيد الكمية المخصصة ============================
    def confirm_custom_qty(self):
        try:
            qty = int(self.custom_qty_entry.get())
            if qty <= 0:
                messagebox.showwarning("تنبيه", "الكمية يجب أن تكون أكبر من صفر.")
                return
            self.selected_qty = qty
            messagebox.showinfo("تم", f"تم تحديد الكمية: {qty}")
        except ValueError:
            messagebox.showerror("خطأ", "برجاء إدخال رقم صحيح.")

    # ============================ تحديد الكمية ============================
    def set_quantity(self, qty):
        self.selected_qty = qty
        messagebox.showinfo("تم اختيار الكمية", f"تم تحديد الكمية: {qty}")
        
    # ========================= تحميل المنتجات =========================
    def load_products_buttons(self):
        """تحميل قائمة المنتجات مع دعم التصنيفات والتنقل"""
        try:
            # إنشاء إطار التصنيفات لو مش موجود
            if not hasattr(self, "category_frame"):
                self.category_frame = ctk.CTkFrame(self.left_panel, fg_color="transparent")
                self.category_frame.pack(fill="x", pady=(0, 8))

                button_style = {
                    "fg_color": "#2b8cff",
                    "text_color": "white",
                    "font": (FONT_NAME, 14),
                    "corner_radius": 20,
                    "width": 100,
                    "height": 35
                }

                ctk.CTkButton(
                    self.category_frame, text="📱 موبايلات",
                    command=lambda: self.change_category("موبايلات"),
                    **button_style
                ).pack(side="left", padx=5)

                ctk.CTkButton(
                    self.category_frame, text="🎧 إكسسوارات",
                    command=lambda: self.change_category("إكسسوارات"),
                    **button_style
                ).pack(side="left", padx=5)

                ctk.CTkButton(
                    self.category_frame, text="🛠️ صيانة",
                    command=lambda: self.change_category("صيانة"),
                    **button_style
                ).pack(side="left", padx=5)

                self.current_category = "موبايلات"  # افتراضي

            # إعداد الصفحة
            if not hasattr(self, "current_page"):
                self.current_page = 0
            self.page_limit = 50
            offset = self.current_page * self.page_limit

            # الاتصال بقاعدة البيانات
            with sqlite3.connect(DB_FILE) as conn:
                c = conn.cursor()

                # حالة "الصيانة"
                if self.current_category == "صيانة":
                    for widget in self.products_frame.winfo_children():
                        widget.destroy()

                    repair_frame = ctk.CTkFrame(self.products_frame, fg_color="#FFF6ED", corner_radius=15)
                    repair_frame.pack(pady=30, padx=20, fill="x")

                    ctk.CTkLabel(
                        repair_frame,
                        text="🔧 فحص حالة الصيانة",
                        font=(FONT_NAME, 16, "bold"),
                        text_color="#222"
                    ).pack(pady=10)

                    serial_entry = ctk.CTkEntry(repair_frame, placeholder_text="أدخل سيريال الجهاز", width=220)
                    serial_entry.pack(pady=8)

                    def check_repair_status():
                        serial = serial_entry.get().strip()
                        if not serial:
                            messagebox.showwarning("تنبيه", "من فضلك أدخل سيريال الجهاز.")
                            return

                        c.execute("SELECT name, repair_serial FROM products WHERE serial=?", (serial,))
                        product = c.fetchone()
                        if not product:
                            messagebox.showwarning("غير موجود", f"السيريال {serial} غير موجود في قاعدة البيانات.")
                            return

                        name, repair_serial = product
                        if repair_serial and repair_serial.lower() in ["yes", "1", "true"]:
                            messagebox.showinfo("🔧 حالة الصيانة", f"الجهاز {name}\nمسجل أنه داخل الصيانة ✅")
                        else:
                            messagebox.showinfo("🔧 حالة الصيانة", f"الجهاز {name}\nغير مسجل ضمن الصيانة ❌")

                    ctk.CTkButton(
                        repair_frame,
                        text="🔍 تحقق",
                        fg_color="#2b8cff",
                        text_color="white",
                        command=check_repair_status
                    ).pack(pady=10)

                    return  # لا نعرض كروت المنتجات عند الصيانة

                # باقي التصنيفات (موبايلات - إكسسوارات)
                c.execute(
                    "SELECT serial, name, sale_price, quantity, storage, battery "
                    "FROM products WHERE category=? LIMIT ? OFFSET ?",
                    (self.current_category, self.page_limit, offset)
                )
                products = c.fetchall()

                # العدد الكلي للمنتجات
                c.execute("SELECT COUNT(*) FROM products WHERE category=?", (self.current_category,))
                total_products = c.fetchone()[0]

            # مسح المنتجات القديمة
            for widget in self.products_frame.winfo_children():
                widget.destroy()

            # إنشاء شبكة المنتجات
            columns = 3
            row, col = 0, 0

            for serial, name, sale_price, quantity, storage, battery in products:
                if self.current_category == "موبايلات":
                    text = f"{name}\n💰 {sale_price} ج.م\n🔋 {battery or '-'}\n💾 {storage or '-'}"
                elif self.current_category == "إكسسوارات":
                    text = f"{name}\n💰 {sale_price} ج.م"
                else:
                    text = f"{name}\nالسيريال: {serial}"

                btn = ctk.CTkButton(
                    self.products_frame,
                    text=text,
                    fg_color="#444",
                    text_color="white",
                    font=(FONT_NAME, 14),
                    height=110,
                    width=170,
                    corner_radius=10,
                    command=lambda s=serial, n=name, p=sale_price: self.add_to_cart(s, n, p)
                )


  
                btn.grid(row=row, column=col, padx=8, pady=8, sticky="nsew")

                col += 1
                if col >= columns:
                    col = 0
                    row += 1

            # أزرار التنقل
            nav_frame = ctk.CTkFrame(self.products_frame, fg_color="transparent")
            nav_frame.grid(row=row + 1, column=0, columnspan=columns, pady=10)

            prev_btn = ctk.CTkButton(
                nav_frame,
                text="⬅️ السابق",
                command=lambda: self.change_page(-1),
                state="normal" if self.current_page > 0 else "disabled"
            )
            prev_btn.grid(row=0, column=0, padx=10)

            next_btn = ctk.CTkButton(
                nav_frame,
                text="التالي ➡️",
                command=lambda: self.change_page(1),
                state="normal" if (offset + self.page_limit) < total_products else "disabled"
            )
            next_btn.grid(row=0, column=1, padx=10)

            # توزيع الأعمدة بالتساوي
            for i in range(3):
                self.products_frame.grid_columnconfigure(i, weight=1)

        except Exception as e:
            messagebox.showerror("خطأ", f"حدث خطأ أثناء تحميل المنتجات:\n{e}")


    # ========================= تغيير التصنيف =========================
    def change_category(self, category):
        self.current_category = category
        self.current_page = 0
        self.load_products_buttons()


    # ========================= تغيير الصفحة =========================
    def change_page(self, direction):
        self.current_page += direction
        if self.current_page < 0:
            self.current_page = 0
        self.load_products_buttons()


    def next_page(self):
        self.page_offset += self.page_limit
        self.load_products_buttons()


    def prev_page(self):
        if self.page_offset >= self.page_limit:
            self.page_offset -= self.page_limit
            self.load_products_buttons()


    # ============================ إضافة للسلّة ============================
    def add_to_cart(self, serial, name, price):
        qty = int(getattr(self, "selected_qty", 1) or 1)
        price = float(price or 0.0)
        total_price = qty * price

        try:
            conn = sqlite3.connect(DB_FILE)
            c = conn.cursor()
            c.execute("SELECT quantity FROM products WHERE serial = ?", (serial,))
            result = c.fetchone()
            if not result:
                messagebox.showerror("خطأ", "المنتج غير موجود في قاعدة البيانات.")
                conn.close()
                return
            available_qty = result[0]
            if available_qty < qty:
                messagebox.showwarning("تنبيه", f"الكمية المتاحة أقل من المطلوب ({available_qty} فقط).")
                conn.close()
                return
            if serial in self.cart:
                self.cart[serial]['qty'] += qty
            else:
                self.cart[serial] = {'name': name, 'price': price, 'qty': qty}
            new_qty_in_stock = available_qty - qty
            c.execute("UPDATE products SET quantity = ? WHERE serial = ?", (new_qty_in_stock, serial))
            conn.commit()
            conn.close()
            self.refresh_cart()
            self.load_products_buttons()
        except Exception as e:
            messagebox.showerror("خطأ", f"حدث خطأ أثناء الإضافة للسلة:\n{e}")

    # ============================ تحديث واجهة السلة ============================
    def refresh_cart(self):
        for row in self.prod_tree.get_children():
            self.prod_tree.delete(row)
        total = 0
        for item in self.cart.values():
            line_total = item['qty'] * item['price']
            self.prod_tree.insert("", "end", values=(item['name'], item['qty'], item['price'], line_total))
            total += line_total
        self.total_var.set(f"الإجمالي: {total:.2f} جنيه")

    # ============================ حذف المنتج من السلة ============================
    def remove_selected_item(self):
        selected_item = self.prod_tree.selection()
        if not selected_item:
            messagebox.showwarning("تنبيه", "من فضلك اختر منتجًا من السلة أولًا.")
            return
        item_values = self.prod_tree.item(selected_item[0], "values")
        product_name = item_values[0]
        for serial, value in list(self.cart.items()):
            if value["name"] == product_name:
                qty_to_return = value["qty"]
                try:
                    conn = sqlite3.connect(DB_FILE)
                    c = conn.cursor()
                    c.execute("SELECT quantity FROM products WHERE serial=?", (serial,))
                    result = c.fetchone()
                    if result:
                        current_qty = result[0]
                        new_qty = current_qty + qty_to_return
                        c.execute("UPDATE products SET quantity=? WHERE serial=?", (new_qty, serial))
                        conn.commit()
                    conn.close()
                except Exception as e:
                    messagebox.showerror("خطأ", f"حدث خطأ أثناء تحديث الكمية:\n{e}")
                del self.cart[serial]
                break
        self.refresh_cart()
        self.root.after(50, self.load_products_buttons)
        messagebox.showinfo("تم الحذف", f"تم حذف المنتج: {product_name} وتمت إعادة الكمية للمخزون ✅")
        
        # ======= طباعة الفاتورة =======
    # ===========================
    def print_invoice(self):
        
        import os, sqlite3, win32api, win32print
        from datetime import datetime
        from reportlab.pdfgen import canvas
        from reportlab.lib.units import mm
        from reportlab.pdfbase import pdfmetrics
        from reportlab.pdfbase.ttfonts import TTFont
        import arabic_reshaper
        from bidi.algorithm import get_display
        import textwrap
        import os, time, subprocess, win32print
        from datetime import datetime
        from PIL import Image, ImageDraw, ImageFont
        import arabic_reshaper
        from bidi.algorithm import get_display


        total = sum(it["qty"] * it["price"] for serial, it in self.cart.items())
        invoice_no = datetime.now().strftime("%Y%m%d%H%M%S")

        # 🧠 إعداد النص العربي RTL
        def rtl(text):
            reshaped = arabic_reshaper.reshape(str(text))
            return get_display(reshaped)

        # 🧾 تحميل الخط (تأكد أن الخط موجود داخل مجلد fonts)
        font_path = "fonts/Amiri-Regular.ttf"
        if not os.path.exists(font_path):
            from tkinter import messagebox
            messagebox.showerror("خطأ", "الخط Amiri-Regular.ttf غير موجود داخل مجلد fonts")
            return

        # 🖋️ إنشاء دالة لكتابة النص من اليمين
        def draw_rtl(draw, text, y, size=26, x=550):
            f = ImageFont.truetype(font_path, size)
            draw.text((x, y), rtl(text), font=f, fill="black", anchor="ra")

        # 📏 احسب الارتفاع المناسب بناءً على عدد العناصر
                # 📏 احسب الارتفاع المناسب بناءً على عدد العناصر
        line_h = 45
        header_height = 350
        item_height = len(self.cart) * line_h
        footer_height = 250  # زودناها شوية علشان ما تتقصش
        img_height = header_height + item_height + footer_height

        # ✅ تأكد أن الصورة كفاية للطباعة
        img_height = max(img_height, 800)

        # 🖼️ إنشاء الصورة بالحجم الديناميكي
        img = Image.new("RGB", (600, img_height), "white")
        draw = ImageDraw.Draw(img)


        y = 40

        # 🔹 رأس الفاتورة
        draw_rtl(draw, "دبي ستور", y, size=34); y += line_h
        draw_rtl(draw, "01222969090", y, size=28); y += line_h
        draw_rtl(draw, "بلبيس - أمام صرافة الأهلى - بجوار حلوانى قصر الوالى", y, size=22); y += line_h
        draw_rtl(draw, "--------------------------------", y, size=22); y += line_h
        draw_rtl(draw, f"التاريخ: {datetime.now().strftime('%Y-%m-%d %H:%M')}", y, size=24); y += line_h
        draw_rtl(draw, f"فاتورة رقم: {invoice_no}", y, size=24); y += line_h
        draw_rtl(draw, "--------------------------------", y, size=22); y += line_h
        draw_rtl(draw, "المنتج        الكمية        السعر", y, size=24); y += line_h
        draw_rtl(draw, "--------------------------------", y, size=22); y += line_h

        # 🛒 محتويات الفاتورة
        for serial, it in self.cart.items():
            name = str(it["name"])
            qty = str(it["qty"])
            price = f"{float(it['price']):.2f}"

            line_text = f"{name}   {qty}   {price}"
            draw_rtl(draw, line_text, y, size=24)
            y += line_h

        # 🔻 الفوتر
        draw_rtl(draw, "--------------------------------", y, size=22); y += line_h
        draw_rtl(draw, f"الإجمالي: {total:.2f} ج.م", y, size=28); y += line_h
        draw_rtl(draw, "شكرًا لاختياركم دبي ستور ❤", y, size=24); y += line_h


        # حفظ الصورة
        file_name = "invoice_print.png"
        img.save(file_name)

        # طباعة مباشرة من لوحة التحكم
        printer_name = win32print.GetDefaultPrinter()
        paint_path = r"C:\Windows\System32\mspaint.exe"
        subprocess.run([paint_path, "/pt", file_name, printer_name])

        # حذف الملف بعد الطباعة
        
        # os.remove(file_name)

        print("✅ تمت الطباعة المباشرة بنجاح.")

        # ======= تسجيل الفاتورة في قاعدة البيانات =======
        try:
            shift_id = getattr(self, "current_shift_id", None)
            if shift_id is None:
                messagebox.showwarning("تحذير", "لا يوجد شيفت مفتوح. لا يمكن تسجيل الفاتورة.")
                return

            with sqlite3.connect(DB_FILE) as conn:
                c_db = conn.cursor()
                c_db.execute(
                    "INSERT INTO sales (shift_id, sale_time, total) VALUES (?, datetime('now'), ?)",
                    (shift_id, total or 0.0)
                )

                sale_id = c_db.lastrowid

                for serial, item in self.cart.items():
                    # 🧩 تأمين القيم
                    qty = int(item.get("qty") or 1)
                    price = float(item.get("price") or 0.0)

                    total_price = qty * price

                    cur2 = conn.cursor()
                    cur2.execute("SELECT sale_price FROM products WHERE serial=?", (serial,))
                    r = cur2.fetchone()
                    unit_price = float(r[0]) if r and r[0] is not None else price

                    c_db.execute(
                        """INSERT INTO sales_items
                        (sale_id, product_serial, product_name, quantity, unit_price, total_price)
                        VALUES (?, ?, ?, ?, ?, ?)""",
                        (sale_id, serial, item.get("name", "غير معروف"), qty, unit_price, total_price)
                    )

                conn.commit()

        except Exception as e:
            import traceback
            messagebox.showerror("خطأ تسجيل الفاتورة في DB", f"{e}\n\n{traceback.format_exc()}")


        # ======= تفريغ السلة وتحديث الواجهة =======
        self.cart.clear()
        self.refresh_cart()
        self.root.after(50, self.load_products_buttons)

    # ===========================
    # ======= عرض الفواتير =======
    # ===========================
    def show_last_invoices(self):
        try:
            conn = sqlite3.connect(DB_FILE)
            c = conn.cursor()
            c.execute("SELECT id, date, total FROM sales ORDER BY id DESC")
            invoices = c.fetchall()
            conn.close()
        except Exception as e:
            messagebox.showerror("خطأ", f"تعذر تحميل الفواتير:\n{e}")
            return

        if not invoices:
            messagebox.showinfo("📭 لا يوجد بيانات", "لا توجد فواتير بعد.")
            return

        win = ctk.CTkToplevel(self.root)
        win.title("📜 آخر الفواتير")
        win.geometry("550x450")

        ctk.CTkLabel(win, text="📜 آخر الفواتير", font=(FONT_NAME, 18, "bold")).pack(pady=10)
        tree = ttk.Treeview(win, columns=("id", "date", "total"), show="headings", height=15)
        for col, txt in zip(("id", "date", "total"), ("رقم الفاتورة", "التاريخ", "الإجمالي")):
            tree.heading(col, text=txt)
            tree.column(col, width=160)
        tree.pack(fill="both", expand=True, padx=10, pady=10)

        for row in invoices:
            tree.insert("", "end", values=row)

        def on_double_click(event):
            selected = tree.selection()
            if not selected:
                return
            invoice_id = tree.item(selected[0], "values")[0]
            self.show_invoice_details(invoice_id)

        tree.bind("<Double-1>", on_double_click)


# ===========================
# ======= إنهاء الشيفت =======
# ===========================
    def end_shift(self):
        """🔚 إنهاء الشيفت وطباعة تقرير تفصيلي"""
        try:
            import os, sqlite3, subprocess, time
            import pandas as pd
            from datetime import datetime
            from tkinter import messagebox, simpledialog
            from PIL import Image, ImageDraw, ImageFont
            import arabic_reshaper
            from bidi.algorithm import get_display
            from reportlab.pdfgen import canvas
            from reportlab.lib.units import mm
            from reportlab.pdfbase import pdfmetrics
            from reportlab.pdfbase.ttfonts import TTFont

            DB_FILE = "pos_system.db"
            printer_name = win32print.GetDefaultPrinter()  # ⚙️ غيّرها حسب اسم الطابعة الحرارية

            # ----- جلب بيانات المبيعات الخاصة بالشيفت -----
            conn = sqlite3.connect(DB_FILE)
            cur = conn.cursor()
            cur.execute("""
                SELECT si.product_name, si.quantity, si.unit_price, si.total_price
                FROM sales_items si
                JOIN sales s ON si.sale_id = s.id
                WHERE s.shift_id = ?
            """, (self.current_shift_id,))
            data = cur.fetchall()

            if not data:
                messagebox.showinfo("تنبيه", "لا توجد مبيعات في هذا الشيفت.")
                conn.close()
                return

            # ----- تجميع المنتجات -----
            sales = {}
            for prod, qty, price, total in data:
                if prod in sales:
                    sales[prod]["quantity"] += qty
                    sales[prod]["total_price"] += total
                else:
                    sales[prod] = {"product_name": prod, "quantity": qty, "unit_price": price, "total_price": total}
            sales_list = list(sales.values())

            total_sales = sum(i["total_price"] for i in sales_list)

            # ----- النقدية الختامية -----
            closing_cash = simpledialog.askfloat("إنهاء الشيفت", "💰 أدخل النقدية الموجودة في الدرج الآن:")
            if closing_cash is None:
                messagebox.showinfo("تم الإلغاء", "لم يتم إنهاء الشيفت.")
                conn.close()
                return

            # ----- إنشاء مجلد التقرير -----
            os.makedirs("reports/shifts", exist_ok=True)
            base_name = f"shift_{self.current_shift_id}_{datetime.now().strftime('%Y-%m-%d_%H-%M')}"
            img_path = os.path.join("reports/shifts", base_name + ".png")
            excel_path = os.path.join("reports/shifts", base_name + ".xlsx")
            pdf_path = os.path.join("reports/shifts", base_name + ".pdf")

                        # ===== 1️⃣ إنشاء صورة الطباعة =====
            os.makedirs("reports/shifts", exist_ok=True)  # تأكيد إنشاء المجلد

            # 🧮 حساب الارتفاع بناءً على عدد المنتجات
            line_h = 45
            header_height = 300     # رأس التقرير
            item_height = len(sales_list) * line_h
            footer_height = 200     # المجموع والفوتر
            img_height = header_height + item_height + footer_height

            # تأكد أن الطول لا يقل عن 600
            img_height = max(img_height, 600)

            # 🖼️ إنشاء الصورة
            img = Image.new("RGB", (600, img_height), "white")
            draw = ImageDraw.Draw(img)
            font_path = os.path.join(os.getcwd(), "fonts", "Amiri-Regular.ttf")

            def draw_rtl(text, y, size=26):
                reshaped = arabic_reshaper.reshape(str(text))
                bidi_txt = get_display(reshaped)
                f = ImageFont.truetype(font_path, size)
                draw.text((580, y), bidi_txt, font=f, fill="black", anchor="ra")

            y = 30

            # 🔹 رأس التقرير
            draw_rtl("🧾 تقرير شيفت - دبي ستور", y, size=32); y += line_h
            draw_rtl(f"رقم الشيفت: {self.current_shift_id}", y, size=26); y += line_h
            draw_rtl(f"التاريخ: {datetime.now().strftime('%Y-%m-%d %H:%M')}", y, size=26); y += line_h
            draw_rtl("--------------------------------", y, size=24); y += line_h
            draw_rtl("المنتج   الكمية   السعر   الإجمالي", y, size=24); y += line_h
            draw_rtl("--------------------------------", y, size=24); y += line_h

            # 🧾 محتوى المبيعات
            for item in sales_list:
                line = f"{item['product_name']}   {item['quantity']}   {item['unit_price']:.2f}   {item['total_price']:.2f}"
                draw_rtl(line, y, size=22)
                y += line_h

            # 🔻 الفوتر
            draw_rtl("--------------------------------", y, size=24); y += line_h
            draw_rtl(f"إجمالي الشيفت: {total_sales:.2f} ج.م", y, size=26); y += line_h
            draw_rtl(f"النقدية النهائية: {closing_cash:.2f} ج.م", y, size=26); y += line_h
            draw_rtl("شكرًا لاختياركم دبي ستور ❤️", y, size=24); y += line_h

            # ✅ احفظ الصورة
            img.save(img_path)
            # ===== 2️⃣ الطباعة المباشرة =====
            paint_path = r"C:\Windows\System32\mspaint.exe"
            subprocess.run([paint_path, "/pt", img_path, printer_name])
            # os.remove(img_path)

            # ===== 3️⃣ حفظ Excel =====
            df = pd.DataFrame(sales_list)
            df["total_sales"] = total_sales
            df["closing_cash"] = closing_cash
            df["shift_id"] = self.current_shift_id
            df["date"] = datetime.now().strftime("%Y-%m-%d %H:%M")

            df.to_excel(excel_path, index=False, engine="openpyxl")

            # ===== 4️⃣ حفظ PDF =====
            page_width = 80 * mm
            page_height = 600
            pdf = canvas.Canvas(pdf_path, pagesize=(page_width, page_height))
            try:
                pdfmetrics.registerFont(TTFont("ArabicAmiri", font_path))
                font_name = "ArabicAmiri"
            except:
                font_name = "Helvetica"

            y = page_height - 8 * mm
            line_h = 6 * mm

            def draw_rtl_pdf(text, yy, size=9):
                reshaped = arabic_reshaper.reshape(str(text))
                bidi_txt = get_display(reshaped)
                pdf.setFont(font_name, size)
                pdf.drawRightString(page_width - 4 * mm, yy, bidi_txt)

            draw_rtl_pdf("🧾 تقرير شيفت - دبي ستور", y); y -= line_h
            draw_rtl_pdf(f"رقم الشيفت: {self.current_shift_id}", y); y -= line_h
            draw_rtl_pdf("--------------------------------", y); y -= line_h

            for item in sales_list:
                txt = f"{item['product_name']}   {item['quantity']}   {item['unit_price']:.2f}   {item['total_price']:.2f}"
                draw_rtl_pdf(txt, y)
                y -= line_h

            draw_rtl_pdf("--------------------------------", y); y -= line_h
            draw_rtl_pdf(f"إجمالي الشيفت: {total_sales:.2f} ج.م", y); y -= line_h
            draw_rtl_pdf(f"النقدية النهائية: {closing_cash:.2f} ج.م", y); y -= line_h
            draw_rtl_pdf("شكرًا لاختياركم دبي ستور ❤️", y)
            pdf.save()

            # # حذف الصورة المؤقتة بعد الطباعة
            # os.remove(img_path)

            # ===== 5️⃣ تحديث قاعدة البيانات =====
            cur.execute("""
                UPDATE shifts
                SET end_time = datetime('now'),
                    closing_cash = ?,
                    total_sales = ?,
                    is_open = 0
                WHERE id = ?
            """, (closing_cash, total_sales, self.current_shift_id))
            conn.commit()
            conn.close()

            messagebox.showinfo("✅ تم الإنهاء", f"تم إنهاء الشيفت وحفظ التقرير بنجاح.\n\nPDF: {pdf_path}\nExcel: {excel_path}")

            # ===== 6️⃣ تسجيل الخروج =====
            self.current_shift_id = None
            self.opening_cash = 0.0
            self.root.destroy()

            from LoginWindow import LoginWindow
            login_root = ctk.CTk()
            LoginWindow(login_root)
            login_root.mainloop()

        except Exception as e:
            import traceback
            messagebox.showerror("خطأ", f"حدث خطأ أثناء إنهاء الشيفت:\n{e}\n\n{traceback.format_exc()}")

            
      # ========== تفاصيل الفاتورة ==========
    def show_invoice_details(self, invoice_id):
        try:
            # ----- جلب بيانات الفاتورة -----
            conn = sqlite3.connect(DB_FILE)
            c = conn.cursor()
            c.execute(
                "SELECT product_name, quantity, unit_price, total_price FROM sales_items WHERE sale_id = ?",
                (invoice_id,)
            )
            items = c.fetchall()

            c.execute("SELECT sale_time, total FROM sales WHERE id = ?", (invoice_id,))
            sale_info = c.fetchone()
            conn.close()
        except Exception as e:
            messagebox.showerror("خطأ", f"فشل في تحميل تفاصيل الفاتورة:\n{e}")
            return

        # ----- إنشاء نافذة جديدة -----
        win = ctk.CTkToplevel(self.root)
        win.title(f"🧾 تفاصيل الفاتورة رقم {invoice_id}")
        win.geometry("600x400")
        win.grab_set()  # يمنع التعامل مع النوافذ الأخرى حتى تُغلق هذه

        # ----- رأس النافذة -----
        ctk.CTkLabel(win, text=f"🧾 الفاتورة رقم {invoice_id}", font=(FONT_NAME, 18, "bold")).pack(pady=10)
        ctk.CTkLabel(win, text=f"📅 التاريخ: {sale_info[0]}", font=(FONT_NAME, 14)).pack(pady=2)
        ctk.CTkLabel(win, text=f"💰 الإجمالي: {sale_info[1]:.2f} جنيه", font=(FONT_NAME, 14), text_color=ACCENT_COLOR).pack(pady=2)

        # ----- جدول عرض المنتجات -----
        tree = ttk.Treeview(win, columns=("name", "qty", "unit", "total"), show="headings", height=12)
        for col, txt in zip(("name", "qty", "unit", "total"), ("المنتج", "الكمية", "سعر الوحدة", "الإجمالي")):
            tree.heading(col, text=txt)
            tree.column(col, width=130)
        tree.pack(fill="both", expand=True, padx=10, pady=10)

        for row in items:
            tree.insert("", "end", values=row)

        # ----- زر لإغلاق النافذة -----
        close_btn = ctk.CTkButton(win, text="إغلاق", command=win.destroy)
        close_btn.pack(pady=10)

    def logout(self):   
        confirm = messagebox.askyesno("تأكيد", "هل تريد تسجيل الخروج؟")
        if confirm:
            self.root.destroy()
            root = ctk.CTk()
            LoginWindow(root)
            root.mainloop()
            # ينهي البرنامج بالكامل



    def set_quantity(self, qty):
        self.selected_qty = qty
        self.total_var.set(f"الإجمالي: {self.calculate_cart_total():.2f} جنيه (كمية محددة: {qty})")

    def calculate_cart_total(self):
        total = sum(item['qty'] * item['price'] for item in self.cart.values())
        return total

    
        # ========== عرض آخر الفواتير ==========
    def show_invoices(self):
        win = ctk.CTkToplevel(self.root)
        win.title("📜 آخر الفواتير")
        win.geometry("600x400")

        tree = ttk.Treeview(win, columns=("id", "total", "time"), show="headings")
        tree.heading("id", text="رقم الفاتورة")
        tree.heading("total", text="الإجمالي")
        tree.heading("time", text="التاريخ")
        tree.pack(fill="both", expand=True, padx=10, pady=10)

        conn = sqlite3.connect(DB_FILE)
        c = conn.cursor()
        c.execute("SELECT id, total, sale_time FROM sales ORDER BY id DESC")
        rows = c.fetchall()
        conn.close()

        for r in rows:
            tree.insert("", "end", values=r)

        def on_select(event):
            selected = tree.focus()
            if selected:
                values = tree.item(selected, 'values')
                self.show_invoice_details(values[0])

        tree.bind("<Double-1>", on_select)




    def open_shift(self, opening_cash):
        """
        إنشاء شيفت جديد وتسجيل النقدية الابتدائية
        """
        try:
            conn = sqlite3.connect(DB_FILE)
            c = conn.cursor()

            # التحقق من الأعمدة الحالية
            c.execute("PRAGMA table_info(shifts)")
            cols = [col[1] for col in c.fetchall()]

            # إضافة العمود is_open إذا لم يكن موجودًا
            if "is_open" not in cols:
                c.execute("ALTER TABLE shifts ADD COLUMN is_open INTEGER DEFAULT 1")
                print("✅ تم إضافة العمود is_open بنجاح")

            # إنشاء شيفت جديد
            c.execute(
                "INSERT INTO shifts (start_time, opening_cash, is_open) VALUES (datetime('now'), ?, 1)",
                (opening_cash,)
            )
            shift_id = c.lastrowid  # الحصول على معرف الشيفت الجديد

            conn.commit()
            conn.close()
            return shift_id
        except Exception as e:
            messagebox.showerror("خطأ", f"فشل بدء الشيفت:\n{e}")
            return None



        
    
def login_success(self):
    seller_root = ctk.CTk()
    opening_cash = 0.0  # أو قيمتها الفعلية من قاعدة البيانات
    SellerUIWindow(seller_root, opening_cash)
    seller_root.mainloop()
    self.root.destroy()  # تغلق نافذة تسجيل الدخول

# ================= تشغيل =================
def main():
    init_db()
    root = ctk.CTk()
    app = LoginWindow(root)  # داخل LoginWindow بعد تسجيل الدخول الناجح، تفتح SellerUIWindow
    root.mainloop()

if __name__ == "__main__":
    main()
