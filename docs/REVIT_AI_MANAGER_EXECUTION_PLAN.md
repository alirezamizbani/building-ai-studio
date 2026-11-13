# Revit AI Manager — برنامه اجرایی هفت‌فازی

**تاریخ تصمیم:** 2026-11-13. **محصول:** Building AI Studio، دسکتاپ/وب با **یک Unified AI Chat، یک Coordinator عمومی** و اتصال به موتورهای مهندسی آماده. **نسخه هدف آغازین:** Autodesk Revit 2024 روی Windows. **وضعیت:** برنامه و معیار پذیرش، نه گزارش اجرای موفق. مرجع: [MASTER_ROADMAP](MASTER_ROADMAP.md)، [PRODUCT VISION](PRODUCT_VISION_INTEGRATION_FIRST.md).

> این هفت فاز زیرمأموریت‌های Revit AI Manager در دل همان بخش‌های ده‌گانه‌اند؛ شناسه‌ها و دفتر تاریخی بدون تغییر می‌مانند. قبل از نوشتن کد: Reuse → Configure → Thin Adapter → Custom Build. هیچ Revit/API/AI متصل بدون evidence اعلام نمی‌شود. PR #25، PR #26 و main بدون ادغام خودکار حفظ شوند.

| فاز | مالکیت ده‌بخشی | هدف، اولویت استفاده از ابزار آماده | معیار پذیرش |
|---|---|---|---|
| R1 — Evidence-backed Revit 2024 read-only | 01/02/06/08/10 | بررسی Windows/Revit 2024، ارزیابی Horizun MCP در برابر Demolinator/pyRevit و یک اتصال محلی فقط‌خواندنی؛ **بدون تغییر پروژه و بدون AI پولی** | سند فعال و چند عنصر واقعی از Revit خوانده شود و نام، نسخه، ElementId/UniqueId، Level/Grid و شواهد ثبت شود؛ اگر محیط واقعی نبود `BLOCKED` نه PASS |
| R2 — One chat to one connected Revit | 03/06/08 | متصل‌کردن Adapter منتخب به Coordinator/Unified AI Chat موجود با کمترین کدنویسی و نمایش Tool Invocation؛ حفظ یک conversation_id | همان چت یک سؤال عمومی و یک درخواست خواندن Revit را پاسخ دهد، سند و عنصر انتخابی را به شاهد واقعی وصل کند؛ نبود اتصال صادقانه اعلام شود |
| R3 — Drawing interpretation and canonical building model | 04/05/10 | خواندن CAD Link/Import یا RVT، طبقات/محورها/دیوار/بازشو/ستون و نگاشت به مدل مرجع با منشأ و واحد | DXF/DWG import شده از BIM Native تشخیص داده شود؛ عنصر قابل‌ردیابی، uncertainty و شواهد در مدل مرجع قرار گیرد |
| R4 — AI proposal → approved Revit BIM write | 05/06/08/10 | مدل و گزینه پیشنهادی، Preview/Diff، تأیید صریح، فرمان typed به API/ابزار آماده، read-back، Undo؛ هیچ اجرای کد آزاد مدل | یک ستون/دیوار یا پارامتر کم‌خطر در فایل آزمایشی واقعی پس از تأیید ایجاد/تغییر، در Revit مشاهده و مستقل بازخوانی و rollback شود |
| R5 — Structural analysis integration | 05/06/09/10 | Solver آزموده‌شده و اتصال مجاز ETABS/SAFE با Adapter کوچک؛ واحد/بار/مقاطع/نتایج نسخه‌دار | یک Benchmark سازه با نتیجه مستقل و نگاشت بازگشت به Revit، بدون ادعای تأیید ایمنی خودکار |
| R6 — Architecture, facade, framing, MEP and other app hubs | 03/04/05/06/08/09 | Revit Dynamo/افزونه‌های آماده، نما، شاسی‌کشی، MEP و AutoCAD با Capability Matrix و هماهنگی چت مشترک | سناریوهای واقعی چندرشته‌ای با ابزارهای نصب‌شده و قابل کنترل، با ثبت محدودیت هر نرم‌افزار |
| R7 — Independent QA & user acceptance | 03/07/10 | آزمایش‌های واقعی روی پروژه‌های مجاز، شواهد before/after، بازیابی، اصلاح عیوب غیرمسدودکننده | QA مستقل، بازبینی مسئول فنی، سنجش قابلیت اطمینان و تأیید تجربه کاربر |

## اصول فنی و ایمنی فاز R1

- **محیط معتبر:** فقط Windows دارای Revit 2024 نصب‌شده و در حال اجرا با RVT نمونه مجاز. Codespaces/GitHub Actions برای lint/docs مناسب است اما نمی‌تواند جای آزمایش Revit زنده را بگیرد.
- **پروژه‌های آماده پیشنهادی:** [Horizun Revit MCP](https://github.com/HorizunGroup/horizun-revit-mcp) (پشتیبانی 2024 و Installer اعلام‌شده) و [Demolinator Revit MCP](https://github.com/Demolinator/revit-mcp-server) (مبتنی بر pyRevit و پشتیبانی 2024 اعلام‌شده). ارزیابی README، LICENSE، release/commit دقیق، امضا، SHA256، وابستگی، پورت‌ها، سطح اختیار و مسیر حذف نصب لازم است.
- **Read-only واقعی:** صرف وجود 46 ابزار read-only در فهرست Horizun به معنای ایمن‌بودن همه Toolset نیست. فقط allowlist محدود برای status، document metadata، Levels، Grids و چند Element. ابزارهای write/delete/export/save/sync/import، اجرای Python دلخواه و actionهای جامع را فعال یا صدا نزن. حتی انتخاب و تغییر View را خارج از scope فاز ۱ بگذار تا read-only واقعی حفظ شود.
- **محافظت اطلاعات:** ارتباط روی localhost/IPC محدود؛ بدون سرویس ابری یا کلید پولی؛ فایل RVT و اسرار نباید به Repo یا ابزار خارجی ارسال شوند. هیچ نصب، تغییر Registry، فعال‌سازی Add-in یا اجرای EXE دانلودی بدون تأیید صریح کاربر، بررسی امضا/هش و امکان بازگشت.
- **خروجی R1:** نام Revit build و Document (بدون افشای مسیر خصوصی)، نام/نسخه tool منتخب، نتیجه `PASS_REAL_REVIT / BLOCKED / PARTIAL`، لاگ sanitized Tool Call/Response و تشخیص محدودیت‌ها و توصیه R2. اگر وصل نشد حقیقت را گزارش کن و فاز بعدی را شروع نکن.
- **مرز فاز:** R1 ساخت UI، Agent Runtime جدید، توليد ستون/تیر، اتصال ETABS/SAFE، نصب مدل بزرگ یا Merge PR ندارد. فاز R2 اتصال چت مشترک را اضافه می‌کند.

**Gate:** فقط بعد از شواهد خواندن واقعی و تأیید مجوز و امنیت، ساخت R2 شروع شود؛ R1 موفق به معنی درست‌بودن طراحی سازه یا توان ساخت نقشه نیست.
