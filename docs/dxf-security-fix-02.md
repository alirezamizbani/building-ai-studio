# DXF-SECURITY-FIX-02 — 2026-11-23

## DXF-SECURITY-CI-03 — آماده انتشار برای بررسی

اصلاح موجود بازبینی و برای Draft PR مستقل به main آماده شد. workflow موجود DXF File Job اکنون همان 45 مورد مرتبط را روی ubuntu-24.04 و windows-2022 اجرا می‌کند، گزارش JUnit می‌دهد و هر Skip غیرمرتبط با سیستم‌عامل را شکست محسوب می‌کند؛ symlink نباید به‌علت نبود مجوز در CI نادیده بماند. نتیجه CI و بازبینی مستقل روی سر دقیق PR ثبت می‌شود؛ وضعیت تاریخی مرحله02 زیر جایگزین CI نیست. هیچ Merge مجاز نیست.

Draft PR: https://github.com/alirezamizbani/building-ai-studio/pull/40

اولین CI در Windows به‌دلیل تبدیل LF به CRLF در checkout شکست خورد؛ در 3602256 فقط env همان step برای core.autocrlf=false تعیین شد. fixtureها و assertions تغییر نکردند. اجرای 45185406806 روی همین سر: Windows45/zero skips و Linux40/5 Windows-only skips، Ruff و CLI واقعی هر دو موفق.

CI عمومی planner تمام603 تست قابل اجرا را موفق گذراند، ولی گزارش‌ساز قدیمی به پنج Skip Windows-only در Linux اعتراض کرد. سازگاری محدود گزارش‌ساز فقط نام دقیق همین پنج تست، classname دقیق و دلیل دقیق را روی non-Windows می‌پذیرد، تعداد Skip را صادقانه گزارش می‌کند و هر failure/error یا Skip دیگر را رد می‌کند. شش تست مستقلِ خود gate موفق‌اند. کنترل محصول/هندسه تغییر نکرده و شرط تست قابل‌اجرا تضعیف نشده است. CI سر نهایی و نتیجه بازبینی در PR ثبت می‌شوند.

بازبینی مستقل reader و workflow در 3602256: PASS، شامل probe مستقل mapping قابل‌نوشتنِ موجود که guard آن را رد کرد. این ارزیابی مربوط به مهاجم عادی محلی، نه Administrator/kernel یا تغییر پیش از آغاز snapshot است.

## گزارش تاریخی مرحله02

وضعیت نهایی: BLOCKED برای پذیرش کامل دو سیستم‌عامل؛ آزمون‌های در دسترس Windows موفق‌اند.
مالک 02: gateway/dxf_file_job.py؛ تست امنیتی و گزارش، بدون تغییر قرارداد یا موتور.
شاخه مستقل fix/dxf-security-fix-02 از main d3dec60599a558304c089347352204d129c878fd در work/dxf-security-fix-02. تغییرات محلی و هنوز commit نشده‌اند. main و شاخه‌های PR37/39 تغییر نکردند؛ Push/Merge انجام نشد.

## علت اثبات‌شده

probe.json مقدارهای واقعی lstat و fstat را ثبت می‌کند. برای فایل سالم main، st_ctime_ns مسیر 1795438599792470100 و handle برابر 1795438599813245400 بود؛ device/inode/mode/size/mtime/birthtime/reparse_tag برابر بودند. main فایل سالم را با Input changed before reading رد کرد. برای قابل مشاهده شدن اختلاف ایجاد/ویرایش، در probe بین ایجاد و بازنویسی فایل موقت 20ms فاصله صریح گذاشته شد.

نسخه اصلی PR37 (0d6d394)، نه خروجی ناموفق Qwen، دوباره بررسی شد: همان فایل بین lstat و os.open بازنویسی شد، اندازه ثابت ماند و mtime برگردانده شد. PR37 واقعاً بایت‌های تغییرکرده را پذیرفت (ACCEPTED_CHANGED). در اصلاح جدید همان حمله با Input changed before reading رد شد و بایت‌های اصلی تغییر نکردند.

## اصلاح و مرز امنیت

از مقایسه هویت/اندازه/mtime/birthtime میان دو API و ctime درون هر API در PR37 استفاده مجدد شد؛ ولی این کار به‌تنهایی اصلاح محسوب نشد. Windows پیش از اولین lstat، با CreateFileW یک handle با GENERIC_READ و فقط FILE_SHARE_READ می‌گیرد و تا پایان بررسی نگه می‌دارد. FILE_SHARE_WRITE و FILE_SHARE_DELETE داده نمی‌شوند؛ نویسنده موجود باعث رد درخواست و تلاش جدید برای نوشتن/تعویض باعث sharing violation می‌شود. بازکردن با OPEN_REPARSE_POINT است، هویت handle محافظ با lstat هم تطبیق داده می‌شود. هیچ fallback بدون حفاظت نداریم. بستن handle در finally انجام می‌شود. از ctypes و msvcrt استاندارد استفاده شده؛ وابستگی جدیدی نیست.

هویت فایل، اندازه، mtime، ctime درون API، birthtime، reparse tag، کنترل مسیر/پوشه و مقایسه دو خواندن Windows حفظ شده‌اند. رفتار Linux همان بررسی کامل ctime قبلی را نگه می‌دارد. خطای نوشتن هم‌زمان به رد کنترل‌شده تبدیل می‌شود. خواننده هم‌زمان مجاز است. این کنترل snapshot بعد از گرفتن handle را محافظت می‌کند؛ تضمین تاریخچه فایل پیش از شروع درخواست یا مقابله با دسترسی kernel/Administrator ادعا نمی‌شود. فایل دارای نویسنده باز عمداً پذیرفته نمی‌شود؛ پس از بسته‌شدن نویسنده قابل خواندن است.

مرجع semantics اشتراک Windows: https://learn.microsoft.com/en-us/windows/win32/api/fileapi/nf-fileapi-createfilew

## آزمون واقعی

فرمان با محیط موجود Python 3.12، PYTHONPATH=src:

    python -m pytest tests/test_dxf_file_job.py tests/test_dxf_input.py tests/test_dxf_web_app.py -q -p no:cacheprovider

نتیجه نهایی Windows: 41 passed, 4 skipped in 7.19s؛ exit 0.
فایل سالم/manifest، فایل ویرایش‌شده پیش از درخواست، بازنویسی هنگام خواندن، بازنویسی بین snapshot/open با و بدون برگرداندن mtime، تعویض فایل با اندازه/mtime یکسان یا متفاوت، نویسنده ازقبلباز، نویسنده در فرایند مستقل، خواننده هم‌زمان، آزادسازی handle و junction پوشه بررسی شدند. Windows نوشتن/تعویض را قبل از وقوع مسدود می‌کند؛ assertions تست‌ها صریحاً حفظ بایت‌های اصلی و نبود خروجی را بررسی می‌کنند. روی POSIX assertions وقوع دست‌کاری و سپس رد آن حفظ شده‌اند. 4 skip مربوط به دو جفت تست symlink فایل/پوشه بدون مجوز Windows است؛ junction موفق بود.
Ruff دو فایل و Schema (2 catalogs / 17 models) و git diff --check موفق.

در اولین اجرای کپی تازه، تبدیل خودکار LF به CRLF باعث شکست fixtureهای بایت‌محور شد. فقط در همین clone جدید بایت‌های دقیق Git بازیابی شدند؛ fixture محصول اصلاح نشده و hash آن‌ها با HEAD برابر است. نتایج نهایی بعد از این بازیابی‌اند.

Linux: NOT_TESTED. wsl.exe --list --quiet با حساب عادی به‌جای توزیع موجود راهنمای نصب نشان داد؛ docker/podman پیدا نشد. نصب یا Push برای اجرای CI مجاز این مأموریت نیست و انجام نشد. شبیه‌سازی sys.platform جای اجرای Linux نشد. تست symlink بدون Skip و تست‌های Linux پیش از پذیرش نهایی لازم‌اند.

## فایل‌های تغییر

- gateway/dxf_file_job.py
- tests/test_dxf_file_job.py
- docs/dxf-security-fix-02.md
- docs/MASTER_ROADMAP.md
- docs/PROJECT_STATE.md

شواهد مستقل: outputs/DXF-SECURITY-FIX-02/probe.py، probe.json، windows.log و windows.xml.
هیچ اصلاح Qwen کپی نشد. هیچ Studio/AutoCAD/DWG یا فایل شخصی تغییر نکرد. هنوز برای ادغام PR39 اقدام نشود.
