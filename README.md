# Building AI Studio

هدف نهایی، یک میزکار مهندسی با **Drag & Drop، یک چت و Coordinator مرکزی و Software Dock برای Revit 2024، AutoCAD، ETABS و SAFE** است: کنترل واقعی برنامه‌ها با تأیید کاربر، مدل مشترک ساختمان، موتورهای قابل تعویض، ارزیابی مستقل و Diff/Undo. توسعه کم‌هزینه با استفادهٔ حداکثری از ابزارهای آماده و GitHub Actions دسته‌ای پیش می‌رود. این‌ها الزامات هدف‌اند؛ [چشم‌انداز و گیت‌های پذیرش رسمی](docs/MASTER_ROADMAP.md#چشمانداز-نهایی-محصول--الزام-هدف-نه-قابلیت-موجود) وضعیت و مرز اثبات را مشخص می‌کند.

## نصب و آزمون

Python 3.12 و uv باید در دسترس باشند. فرمان‌ها را از ریشهٔ پروژه اجرا کنید.

~~~sh
uv sync --locked
uv run python -c "import building_ai; print(building_ai.__version__)"
uv run ruff check .
uv run pytest -q
~~~

## محدودهٔ پروژه

main در `fa6217a` (با ادغام محدود موتور #29 و معماری #30) شامل قراردادهای 1.0.0، بنیاد SI/هویت، پذیرش و تحلیل محدود DXF، رابط محلی و کنترل‌های نامزد اندازه‌گذاری/ستون است؛ خط پایهٔ CI آن ۵۳۸ آزمون است. این به‌معنای تکمیل ده بخش نیست. موتور محدود پلان، مدل نسخه‌دار و خروجی‌های MVP-PLAN-01 اکنون در main هستند؛ اجرای اختصاصی main شامل ۵۷۶ آزمون بدون Skip است. کیفیت معماری همچنان NEEDS_DESIGN_REVIEW و داده‌های نامعلوم UNVERIFIED است. اتصال Studio با #31 در main 64d43b5 پذیرفته شده است؛ پذیرش main شامل ۵۹۷ آزمون بدون Skip است. [وضعیت ادغام Windows و شواهد جاری](docs/studio-merge.md).

برای شروع نشست: [وضعیت پروژه](docs/PROJECT_STATE.md) → [نقشهٔ راه رسمی](docs/MASTER_ROADMAP.md) → [درخت واقعی و هدف](docs/SYSTEM_ARCHITECTURE.md) → [مرزهای معماری](docs/architecture-boundaries.md). شواهد و PRها در این اسناد لینک شده‌اند. هدف، یک Studio با یک چت و Coordinator مشترک است؛ اتصال واقعی Revit/ETABS/SAFE هنوز اثبات نشده است.

1. قراردادها، داده‌ها و رابط‌های مشترک را تعریف می‌کنند.
2. زیرساخت ابری، درگاه و گردش‌کارهای اجرا را فراهم می‌کند.
3. رابط کاربری، مسیر تعامل کاربر با محصول است.
4. تحلیل نقشه، اطلاعات ورودی نقشه را استخراج و تفسیر می‌کند.
5. مدل ساختمان، اطلاعات ساختمان را بازنمایی می‌کند.
6. مولتی‌ایجنت، هماهنگی ایجنت‌ها و اتصال به ارائه‌دهندگان AI را مدیریت می‌کند.
7. یادگیری، بازخورد و داده‌های یادگیری را مدیریت می‌کند.
8. تولید نقشه، خروجی طراحی و قالب‌های تحویل را تولید می‌کند.
9. تحلیل سازه، محاسبات قطعی مهندسی را انجام می‌دهد.
10. راستی‌آزمایی، نتایج و شواهد را مستقل ارزیابی می‌کند.

## First concept-plan product (MVP-PLAN-01)

A bounded, deterministic path from an explicit rectangular test Brief to a canonical
building model, independently checked SVG/DXF plans and a lightweight HTML preview:

```bash
uv sync --locked --extra plan
uv run --extra plan building-ai-plan --brief fixtures/plan_mvp/brief.json --output plan-artifacts/product
```

Open `plan-artifacts/product/index.html` after generation. Use a new output directory
for a rerun. Area/width/opening requirements are explicit in the Brief; this does not
assert building-code compliance or professional architectural quality.
See [product scope, independent acceptance and reproduction](docs/plan-mvp/README.md)
and [executed engine comparison / license boundaries](docs/plan-mvp/engines.md).

## Studio محلی پلان — PRODUCT-INTEGRATION-01

```bash
uv sync --locked --extra plan
uv run --extra plan python -m gateway.dxf_web_app --plan-studio --port 8765
```

در main پذیرفته‌شدهٔ #31، `http://127.0.0.1:8765/plan/` فرم واقعی، Job، سه SVG و دانلود مدل/DXF/گزارش را دارد. [دامنه، محدودیت امنیت/منابع، شواهد و DEFERREDهای نسخه‌بندی](docs/plan-studio.md). بدون این flag، رابط DXF قبلی حفظ است. Undo تعاملی غیرفعال است؛ نمایش نسخه/Diff نمونه از Backend می‌آید. شواهد پایهٔ #31 مربوط به Linux/POSIX است. [پذیرش بومی Windows در PR وابستهٔ #32](docs/plan-windows.md) با Job Objects و Runner واقعی به‌صورت مستقل ثبت می‌شود؛ نصب روی لپ‌تاپ شخصی، بستهٔ EXE و کنترل نرم‌افزارها ادعا نمی‌شود.

### باز کردن مستقیم DWG در Studio آزمایشی (STUDIO-DWG-SIMPLE-01)

در Windows x64 از ریشه همین checkout، یک بار خوانندهٔ رایگان محلی را نصب کنید:

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\scripts\install-dwg-reader.ps1
```

این فرمان فقط نسخهٔ پین‌شدهٔ LibreDWG را در `.local-tools/` نصب می‌کند؛ فایل AutoCAD یا تنظیمات ویندوز را تغییر نمی‌دهد. پس از اجرای مجدد Studio، خود فایل DWG یا DXF را باز کنید؛ تبدیل دستی لازم نیست. نقشه در مرکز نمایش داده می‌شود. در صورت وجود یک مستطیل هم‌راستا با محور و مقیاس قابل تشخیص، مرز را تأیید و محل ورودی را انتخاب کنید. اگر فایل قابل انتقال نباشد، طراحی روی آن فعال نمی‌شود. گزارش‌ها و تنظیمات پیشرفته با دکمهٔ «تنظیمات پیشرفته» در دسترس‌اند. خواندن هندسهٔ فایل AutoCAD و حل محدود پلان جای تأیید معماری/مقررات نیست.

### گزارش محلی خطاهای موتور (اختیاری)

برای حفظ علت شکست Job پس از بسته‌شدن Studio، یک پوشهٔ محلی خصوصی تعیین کنید:

```powershell
uv run --extra plan python -m gateway.dxf_web_app --plan-studio --port 8765 --diagnostics-dir .local-tools/diagnostics
```

فایل `plan-errors.log` و حداکثر دو نسخهٔ چرخشی (هرکدام حدود ۱ MiB) شناسهٔ Job، traceback و حداکثر ۶۴ KiB از انتهای stderr موتور ناموفق را ثبت می‌کنند. نقشهٔ ورودی، Brief، stdout و این گزارش از طریق API منتشر نمی‌شوند. stderr ممکن است اطلاعات حساس تشخیصی داشته باشد؛ پیش از اشتراک‌گذاری بررسی کنید. بدون گزینهٔ فوق، traceback شکست در خروجی محلی ترمینال ثبت می‌شود و فایل تشخیصی دائمی ساخته نمی‌شود.
