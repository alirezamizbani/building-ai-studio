# FINAL-STABILIZATION-04 — نسخه ترکیبی برای پذیرش

شاخه integration/final-stabilization-04 از سر PR39 (01c6d0f)، merge امنیت PR40 (a32bf3f)، و cherry-pick همان اصلاح رابط 5fe8a7c. فقط تعارض تاریخی docs/MASTER_ROADMAP.md با حفظ هر دو بخش حل شد؛ موتور، قرارداد و adapter بازنویسی نشدند. main و شاخه‌های اصلی هنوز تغییر نکرده‌اند.

تست مرتبط محلی Windows:78 passed،4 symlink permission skips،21.06s؛ این چهار مورد برای پذیرش CI Windows باید بدون Skip اجرا شوند. Ruff/Schema/diff check جدا بررسی می‌شوند. تست مرورگر موجود با بررسی پیام واقعی فارسیِ مساحت60 در برابر54.74، غیرفعال‌بودن CAD در شکست، تأیید صریح reset و تولید دوباره نمونه10×8 تکمیل شد. ابزار IAB روی دیالوگ confirm گیر کرد؛ reset محلی با IAB موفق اعلام نشد و پذیرش آن منتظر مرورگر واقعی CI است.

AutoCAD واقعی از API رسمی همین نسخه ترکیبی روی127.0.0.1:8769: نمونه translated-mm.dxf → تأیید مرز/Brief → خواب min/target14 → مدل معتبر14.08m² → CADjob a5528b071d8143067b0321c787bea7d1 → DWG جدید → save/reopen/readback PASS. 21 entity،15 XData،delta0m،tolerance1e-8m/m². فایل در outputs/FINAL-STABILIZATION-04/cad/a5528b071d8143067b0321c787bea7d1/plan.dwg، خارج مخزن؛ verification.json و readback.json کنار آن. هش15DWG قبلی برابر ماند. CAD در hosted CI موجود نیست: اجرای واقعی COM/DWG آنجا NOT_TESTED؛ تست قرارداد و verifier جانشین ادعای AutoCAD واقعی نیست.

تأیید دستی قبلی کاربر درباره بازبودن و سالم‌بودن محیط ترسیم AutoCAD ثبت تاریخی است و جای تست این نسخه نیست. بستن کامل Codex و آزمون توسط کاربر همچنان NOT_TESTED؛ سرور مستقل فرایند Python است، ولی این مشاهده جای آن آزمون دستی را نمی‌گیرد. فرمان رسمی پس از فعال‌بودن AutoCAD با همان حساب عادی:

    .\.venv\Scripts\python.exe -m gateway.dxf_web_app --plan-studio --autocad --port8765

CI نسخه ترکیبی و سپس PR39 باید روی آخرین SHA بررسی شوند. فقط پس از موفقیت، ادغام مجاز مرحله‌ای PR40 سپسPR39 انجام می‌شود. PR37 ادغام نشود. PR36/38 و PR37 خودکار بسته یا حذف نشوند. نتیجه نهایی و SHAها در PRها ثبت خواهد شد؛ این سند checkpoint پیش از ادغام است.
