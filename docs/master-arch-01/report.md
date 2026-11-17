# MASTER-ARCH-01 — محدودۀ نخستین تحویل

Status: **IN_REVIEW**؛ پذیرش دستی صاحب محصول هنوز انجام نشده است. مأموریت جدید/ادغام مجاز نیست. مرجع برنامه فقط [MASTER_ROADMAP](../MASTER_ROADMAP.md) است؛ این فایل شواهد و محدودیت‌های همین تحویل است.

## مبنا و اجرا

پایهٔ مستقل: main `d3dec60599a558304c089347352204d129c878fd`؛ #31/#32 قبلاً ادغام شده‌اند. Foundation و پذیرش‌های main از جمله [Linux598](https://github.com/alirezamizbani/building-ai-studio/actions/runs/43921366545)، [Windows66](https://github.com/alirezamizbani/building-ai-studio/actions/runs/43921361875) و [Studio](https://github.com/alirezamizbani/building-ai-studio/actions/runs/43921371434) بررسی شدند. این شواهد به main مربوط‌اند، نه به قابلیت جدید این PR.

**Phase0 قبل از پیاده‌سازی:** فرمان‌های درخواست‌شده `uv sync --locked --extra plan` و اجرای `gateway.dxf_web_app --plan-studio` واقعاً اجرا شدند. Chromium156.0.8078.79، سه نمای واقعی، ۲۳ دانلود، بازخوانی مستقل DXF، نسخه/Diff و UNKNOWN/INFEASIBLE واقعی موفق بودند؛ ۲۲ آزمون API پایه موفق بود. محدودیت اصلی: تحلیل فایل زمین به Brief موتور متصل نبود.

## کوچک‌ترین اتصال و مالکیت

| مالک | تغییر محدود |
|---|---|
| 04 | استخراج دقیق یک LWPOLYLINE مستطیلی بسته، مختصات lexical/Decimal، واحد و هش؛ بدون ترمیم |
| 05 | آداپتور جلسهٔ نسخه‌دار به **همان PlanBrief**؛ هویت‌های پایدار، پاسخ‌های صریح؛ مدل موازی نیست |
| 02 | نشست/تأیید/بازخوانی Brief و API امن روی Gateway موجود؛ Job/Worker و محدودسازی موجود |
| 03 | Drag & Drop، تأیید زمین، پرسش‌های مرحله‌ای، مرور قیود، همان نماهای مدل/دانلودهای واقعی |
| 08 | Solver، هندسه و صادرکنندهٔ اصلی **بدون تغییر** |
| 10 | تطبیق مستقل فایل اصلی/تبدیل/Brief با مرز مدل پیش از انتشار؛ بازخوانی CAD قبلی حفظ شده |

قراردادهای عمومی01 نسخه1.0.0، importهای قبلی، ده تعریف README، وابستگی‌ها و lock بدون تغییر هستند. مدل05 منبع نقشه/گزارش است؛ Frontend هندسهٔ پلان را بازسازی نمی‌کند. منبع DXF با مختصات جابه‌جاشده و واحد میلی‌متر به همان ابعاد واقعی مدل محلی منتقل می‌شود. آزمون HTTP با زمین11×8 نیز مانع پنهان‌ماندن Fixture ثابت10×8 است.

## REUSE-FIRST و انتخاب‌ها

کد موجود بررسی/اجرا شد: OR-Tools9.14.6206 (Apache-2.0)، Shapely2.1.2 (BSD-3-Clause؛ GEOS دارای شرایط LGPL)، ezdxf1.4.5 (MIT)، parse/job/model/export/readback موجود. **REUSE + THIN ADAPTER** کافی بود؛ هیچ بسته/وزن مدل/دادهٔ ثالث جدید وارد نشد. مجوزهای کد/وابستگی/داده از [مقایسهٔ قبلیِ اجراشده](../plan-mvp/engines.md) جدا نگه داشته شدند.

FloorPlan6/Architectural Concept Design و نتایج HYWE قبلاً واقعاً ارزیابی شده‌اند؛ HYWE اتصال موفق اما هندسهٔ نامناسب دارد؛ [ADR003](../decisions/003-bounded-plan-engine.md) و [ADR004](../decisions/004-hywe-research-boundary.md). FloorPlan6/PDF با AGPL وارد محصول نشدند. openPlan3D/Text2Floorplan این مرحله اجرا نشده‌اند (**NOT_TESTED/STUDY_ONLY**)، چون گلوگاه اتصال ورودی/تأیید/مدل با ابزار موجود رفع شد. Viewer/Editor/BIM با Solver یک مسئولیت نیستند؛ انتخاب موتور وسیع‌تر یا مجوز راهبردی نهایی نشده است.

## پذیرش و صداقت وضعیت

مسیر واقعی: فایل نمونه → واحد/مرز تأییدشده → پنج پاسخ صریح → مرور شش قید فضا → بررسی لازم مساحت → حل‌گر محدود → مدل05 → کنترل10 → سه SVG و دانلود DXF/JSON. بررسی اولیه فقط شرط لازم مساحت است و تا حل **UNKNOWN** می‌ماند؛ موفقیت حل فقط **FEASIBLE_IN_TESTED_SCOPE** است. چندطبقه/واحد/برنامهٔ دیگر UNSUPPORTED؛ دادهٔ ناقص NEEDS_INPUT. UNKNOWN و INFEASIBLE از موتور بدون ساخت هندسه حفظ می‌شوند.

کیفیت معماری **NEEDS_DESIGN_REVIEW**؛ شمال/نورگیری/مبلمان/مقررات **UNVERIFIED**. نسخه/Diff/Undo خودکار Backend موجود؛ Undo تعاملی **DEFERRED**. سیستم پرسش‌محور محدود است، چت AI/مغز عمومی ادعا نمی‌شود.

آزمون‌های محلی: **637 passed / zero skips**، Ruff و دو Schema catalog/17model موفق. مرورگر Chrome واقعی: سه گزینه، دانلودها، کنترل مستقل DXF/منشأ، reload، بازخورد، رد فایل جدید با حفظ خروجی قبلی. آزمون جدید تغییر قید بعد از تأیید، تولید را تا تأیید مجدد مسدود می‌کند. شواهد نهایی Actions در PR و قسمت تکمیلی همین گزارش ثبت می‌شوند.

## تیم و بازبینی مستقل

Generic Subagent با نقش صریح واقعاً اجرا شد، نه native Custom Profile:

- Architecture Researcher + Building Requirements: بررسی reuse و پیاده‌سازی محدود04 با۲۰ آزمون.
- توسعهٔ آداپتور05/02: نیازهای صریح/نسخه و تست‌ها.
- Independent Reviewer: مستقل از تولیدکننده، نقص اتکای هش بدون فایل اصلی و خطاهای ورودی را یافت؛ با خواندن دوبارهٔ فایل اصلی و تست‌های منفی رفع شدند.
- Human Experience Reviewer: چهار تصویر را واقعاً مشاهده کرد؛ dirty-state قیود و برچسب نتیجهٔ قبلی گزارش و اصلاح شدند. مرورگر در اختیار والد اجرا شد؛ بازبین ادعای مرورگر مستقل نکرد.

Codex اصلی هماهنگ‌کننده/راهبر است؛ تبادل گزارش‌ها از والد انجام شد. فعال‌سازی nativeTOML/همگام‌سازی خودکار **NOT_TESTED**. فیلدهای تحویل شامل mission/role/source/inputs/findings/artifacts/evidence/risks/decisions/nextowner/status بودند. هیچ ایجنت همیشه‌فعال محصول ساخته نشد.

## تداخل PRها و مأموریت‌های قبلی

#33 (پیشنهاد Brief/site/parking/BIM)، #34 (دو نقش توسعه) و #35 (northstar/nine roles) خوانده شدند؛ بدون Merge/Close/جایگزینی یا کپی کامل باقی ماندند. این PR فقط جریان محدود محصول را پیاده می‌کند؛ پیشنهاد معماری/نقش‌ها همچنان نیازمند بازبینی خودشان‌اند. #25 و سایر سرشاخه‌ها تغییر نکردند. تعریف‌های انسانی نقش‌ها با ماژول‌های محصول یکی نیستند. مأموریت‌های QUALITY-FIRST موجود/پیشنهادی لغو یا DONE نشدند؛ کیفیت مستقل جزئی از همین پذیرش و توسعهٔ گستردهٔ کیفیت به بازخورد بعدی وابسته است.

## منابع، محدودیت و توقف

Actions جدید دو Runner استاندارد Linux/Windows، هر Job حداکثر۷ دقیقه، لغو اجرای superseded و Artifact۷روزه دارد؛ CI عمومی/پلان و پذیرش‌های قدیمی حفظ شدند. موتور: یک Worker، سقف۵ثانیه/خانواده،45CPU/60wall/4GiB با مکانیسم OS قبلی؛ مقادیر واقعاً سنجیده در job.json/process_usage و server-resources.json ثبت می‌شوند. Windows سقف فایل POSIX ندارد؛ اندازهٔ خروجی پس از اجرا کنترل می‌شود. مرورگر بهبود سرعت/هزینه یا لپ‌تاپ شخصی آزموده‌نشده ادعا نمی‌شود.

محدودیت هندسه: UTF8 textDXF، فقط یک LWPOLYLINE بستهٔ چهارگوش هم‌راستا، بدون ارتفاع/چرخش/قوس؛ INSUNITS0/4/5/6، تغییر واحد فقط برای0، عدد حداکثر15رقم و قدرمطلق1e9؛ اندازه4–20m روی0.1m. خروجی محلی متر؛ بازگرداندن خودکار DXF به موقعیت فایل اصلی یا AutoCADLive وجود ندارد. ذخیره موقت/هشت نشست/هشت Job؛ تاریخچه24snapshot. شکل‌های عمومی، عقب‌نشینی، جهت و قوانین خارج دامنه‌اند.

[بستهٔ آزمون دستی](manual-test.md): دستورWindows، دادهٔ نمونه، خروجی، خطاها و بازخورد. نسخهٔ قابل آزمون را تحویل بده، برای بازخورد متوقف شو؛ ادغام یا ساختمان چندطبقه/پارکینگ/BIM/Revit/یادگیری هنوز مجاز نیست.


## نخستین اجرای CI و اصلاح پذیرش مرورگر

در commit `908e05c`، [پذیرش جدید Linux/Windows](https://github.com/alirezamizbani/building-ai-studio/actions/runs/44076173579) و سایر CIها اجرا شدند. تست مرورگر قبلی در [44076173382](https://github.com/alirezamizbani/building-ai-studio/actions/runs/44076173382) روی selector مبهم `#legacy-mode summary` شکست خورد؛ Artifact دانلود و stderr بررسی شد. علت دو summary تو‌در‌تو بود، نه شکست Solver. selector به فرزند مستقیم محدود و پذیرش کامل قبلی دوباره اجرا شد؛ نتیجهٔ نهایی در PR ثبت می‌شود. اجرای شکست‌خورده پنهان یا جایگزین شاهد همان کامیت نمی‌شود.


## ثبت پذیرش CI پس از اصلاح

در commit `2a32cbfde7e2ef92d29af61c6c06a74088587733`، [Foundation](https://github.com/alirezamizbani/building-ai-studio/actions/runs/44076480635)، [تمام637 آزمون/صفرSkip و پذیرش MVP](https://github.com/alirezamizbani/building-ai-studio/actions/runs/44076480845)، [Studio قدیمی/Chrome](https://github.com/alirezamizbani/building-ai-studio/actions/runs/44076480379)، [Windows بومی66/Chrome](https://github.com/alirezamizbani/building-ai-studio/actions/runs/44076480600)، [Site-to-Plan واقعی Linux و Windows،39 آزمون هرکدام](https://github.com/alirezamizbani/building-ai-studio/actions/runs/44076480697) و پذیرش DXF قبلی موفق شدند. روی شاخهٔ جدید است، نه main. دروازهٔ مستقل پس از دانلود سه DXF در هر OS موفق است؛ کیفیت حرفه‌ای تأیید نشده است.

Artifact Windows اجرای نخست نیز دانلود، SHA256ZIP تأیید و هر سه مدل/DXF/تبدیل مستقل دوباره بررسی شد: worker elapsed2.031s، Job accounting CPUuser1.25s/system0.4375s و peak job commit121618432bytes؛ activeprocesses0. این اندازه‌ها به همان اجرا مربوط‌اند؛ تضمین همیشگی یا مصرف لپ‌تاپ نیستند. Linux process_usage و outer server usage در مکانیزم فعلی null هستند؛ عدد ساختگی جایگزین نمی‌شود. CRLF checkout ویندوز بایت/هش فایل را نسبت به LF لینوکس تغییر می‌دهد؛ هر Artifact هش همان فایل اصلی خود را دارد و مدل با همان داده بررسی شده است.

نقص بازِ اسنادی: #35 منبع/شناسهٔ برخی مأموریت‌های نامشخص **QUALITY-FIRST را NEEDS_DECISION/PARTIAL** ثبت کرده و قبلاً یک‌بار از صاحب محصول خواسته است؛ این ورودی هنوز موجود نیست. این تحویل ادعای تطبیق کامل آن شناسه‌های ناشناخته ندارد، سؤال را تکرار نکرده و هیچ‌کدام را حذف یا DONE نکرده است. کنترل مستقل این محصول جای آن تصمیم تاریخی را نمی‌گیرد. تعارض احتمالی AGENTS/roadmap/state بین #34/#35 و اینPR فقط پس از تأیید همان PRها با ادغام معنایی حل شود؛ کمترین راهکار، حفظ یک کاتالوگ نقش/یک نقشه راه و لینک‌دادن گزارش‌های فعال‌سازی است، نه کپی دو مجموعه.

پس از این ثبت، آزمون مرورگر یک assertion دیگر برای تغییر پاسخ ورودی بعد از نتیجهٔ معتبر دارد: نتیجهٔ قبلی باید قدیمی علامت‌گذاری و تأیید Brief باطل شود. شواهد کامیت تحویلِ نهایی در checks/Artifacts همان [PR36](https://github.com/alirezamizbani/building-ai-studio/pull/36) قرار می‌گیرد. Product acceptance محدود، **IN_REVIEW برای بازخورد دستی**؛ مأموریت کلی DONE نیست.
