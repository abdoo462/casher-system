import os
import sys
import subprocess

# ===================== إعداد المتغيرات =====================
# اسم الملف الرئيسي للتطبيق
MAIN_SCRIPT = "LoginWindow.py"

# اسم الأيقونة
ICON_FILE = "app_icon.ico"

# مجلدات الموارد التي تريد إضافتها داخل EXE
ADD_FOLDERS = ["db", "fonts", "reports", "invoices"]

# مجلد الوجهة للملف النهائي
DIST_FOLDER = "dist"

# ===================== دالة مسار الموارد =====================
def resource_path(relative_path):
    """تحويل المسار ليتوافق مع PyInstaller"""
    try:
        base_path = sys._MEIPASS
    except Exception:
        base_path = os.path.abspath(".")
    return os.path.join(base_path, relative_path)

# ===================== بناء الأمر =====================
def build_command():
    cmd = [
        "pyinstaller",
        "--noconsole",   # إخفاء نافذة الكونسول
        "--onefile",     # ملف EXE واحد
        f"--icon={ICON_FILE}",  # الأيقونة
    ]

    # إضافة كل مجلدات الموارد
    for folder in ADD_FOLDERS:
        if os.path.exists(folder):
            # صيغة PyInstaller: "source;destination"
            cmd.append(f"--add-data={folder}{os.pathsep}{folder}")

    cmd.append(MAIN_SCRIPT)
    return cmd

# ===================== تنفيذ البناء =====================
def main():
    # تنظيف أي ملفات PyInstaller قديمة
    for folder in ["build", DIST_FOLDER, MAIN_SCRIPT.replace(".py", ".spec")]:
        if os.path.exists(folder):
            if os.path.isdir(folder):
                import shutil
                shutil.rmtree(folder)
            else:
                os.remove(folder)

    cmd = build_command()
    print("🔹 أمر PyInstaller المستخدم:")
    print(" ".join(cmd))
    print("\n🔹 جاري بناء EXE ...")
    
    result = subprocess.run([sys.executable, "-m", "PyInstaller"] + cmd[1:])

    
    if result.returncode == 0:
        print(f"\n✅ تم إنشاء EXE بنجاح داخل المجلد '{DIST_FOLDER}'")
    else:
        print("\n❌ حدث خطأ أثناء البناء")

if __name__ == "__main__":
    main()
