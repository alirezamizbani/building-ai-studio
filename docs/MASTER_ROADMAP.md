# نقشهٔ جامع Building AI Studio

مرجع رسمی و یگانهٔ دامنه، برنامه و وضعیت مأموریت‌ها. وضعیت main در PRODUCT-INTEGRATION-01 (2026-11-16): `fa6217a`؛ #30 و موتور محدود #29 ادغام شده‌اند، دو کاتالوگ Schema برای ۱۷ مدل، Ruff و **۵۳۸ آزمون پایه + ۳۸ Skip اختیاری آشکار** در Foundation؛ [پذیرش اختصاصی main: ۵۷۶ موفق، صفر Skip](https://github.com/alirezamizbani/building-ai-studio/actions/runs/43898898041). خط پایهٔ ۴۰۰ آزمون در `44d1e76` [سابقهٔ تاریخی](https://github.com/alirezamizbani/building-ai-studio/actions/runs/43310459035) است. کد PRهای باز هنوز main نیست. [نمایهٔ وضعیت](PROJECT_STATE.md) · [درخت موجود/هدف](SYSTEM_ARCHITECTURE.md) · [ممیزی شواهد](architecture/ARCH-TREE-01.md).

## دامنه و جهت وابستگی

محصول هدف، جریان بارگذاری نقشهٔ واقعی تا مشاهده، تحلیل، پیشنهاد چند طرح، تولید فایل قابل استفاده و راستی‌آزمایی مستقل با بازبینی مهندس مسئول است. ده بخش زیر در معماری Modular Monolith حفظ می‌شوند. بخش ۰۱ قرارداد مشترک را فراهم می‌کند. بخش ۰۲ فایل و اجرای Job را مدیریت می‌کند، بخش ۰۴ دادهٔ نقشه را استخراج می‌کند و بخش ۰۵ مدل مرجع را نگه می‌دارد. UI بخش ۰۳ از رابط‌های منتشرشده استفاده می‌کند. هستهٔ بخش ۰۶ از حوزهٔ ساختمان مستقل است و بخش ۱۰ شواهد را مستقل از تولیدکننده ارزیابی می‌کند. توسعهٔ موازی پس از مشخص‌شدن قرارداد و وابستگی مجاز است. [مرزهای معماری](architecture-boundaries.md)

## چشم‌انداز نهایی محصول — الزام هدف، نه قابلیت موجود

**Building AI Studio یک میزکار مهندسی واحد با Drag & Drop، یک چت اصلی و Coordinator مرکزی و Software Dock برای Revit 2024، AutoCAD، ETABS و SAFE است.** هدف، بازکردن/فعال‌کردن و کنترل واقعی نرم‌افزار نصب‌شده با اجازهٔ کاربر، مشاهدهٔ نتیجه در همان نرم‌افزار و بازخوانی مستقل است؛ محصول به Viewer، DXF یا لانچرِ لینک‌ها محدود نمی‌شود. دکمهٔ هر برنامه فقط ابزار و زمینهٔ فعال را تغییر می‌دهد؛ گفتگو، هویت پروژه، مدل مرجع، مجوز و تاریخچهٔ تغییر مشترک می‌مانند. هستهٔ عمومی Coordinator مستقل از ساختمان است؛ موتورهای تخصصی و ارائه‌دهنده‌ها قابل تعویض‌اند.

- **میزکار و داده:** ورود Drag & Drop چندفایلِ واقعاً پشتیبانی‌شده با کنترل نوع/نسخه/واحد/هش؛ مدل مرجع 05 منبع حقیقت، شناسهٔ پایدار و Design Version/ChangeSet، Diff و Undo است؛ تصویر SVG جای مدل نیست.
- **کنترل مجاز و قابل مشاهده:** `درخواست → چت مشترک → Coordinator → ابزار تخصصی → آداپتور مجاز → نرم‌افزار واقعی → Read-back/شواهد → همان چت`. نصب، باز/فعال‌کردن و دسترسی به سند باید مجوز مناسب داشته باشد؛ نوشتن، ذخیره/Sync، ارسال داده به سرویس خارجی یا اجرای هزینه‌دار نیازمند تأیید مشخص کاربر در همان دامنه است. تغییر با `Preview → Approve → Write → Read-back → Undo/rollback` ارزیابی می‌شود؛ حدود واقعی برگشت هر ابزار باید اعلام و آزموده شود.
- **صداقت قابلیت:** Dock وضعیت نصب/اتصال، فقط‌خواندنی، نیاز به اجازه یا پشتیبانی‌نشده را نشان می‌دهد؛ در نبود اتصال واقعی `UNAVAILABLE/UNSUPPORTED`، نه موفقیت ساختگی. Mock، دکمه، خروجی portable یا CI سبز به‌تنهایی اثبات کنترل Revit/AutoCAD/ETABS/SAFE نیست. مرورگر خالص به Bridge محلیِ مجاز برای کنترل برنامهٔ Windows نیاز دارد. نسخهٔ هدف Revit **2024** است؛ نسخه‌های سه نرم‌افزار دیگر باید در مأموریت اتصال تعیین شوند.
- **جداسازی اعتماد:** AI تصمیم/پیشنهاد می‌دهد، ابزار آزموده‌شده محاسبه می‌کند، 10 مستقل ارزیابی و مهندس مسئول بازبینی می‌کند. موفقیت نرم‌افزاری تأیید مقررات یا کیفیت حرفه‌ای نیست. یک گفتگوی مشترک میان دست‌کم دو ابزار، تبادل هویت/واحد/نسخه و یک تغییر مجاز قابل مشاهده و بازخوانی‌شده، معیار پذیرش آیندهٔ اتصال است؛ هر برنامه نیز گیت مستقل دارد.
- **اقتصاد توسعه:** کم‌هزینه و اتصال‌محور؛ `Reuse → Configure → Thin Adapter → Custom Build برای شکاف اثبات‌شده`. ابزار آمادهٔ معتبر، رایگان/متن‌باز در اولویت است، با بررسی نسخه، مجوز و وابستگی، هزینه، امنیت و آزمون واقعی؛ متن‌بازبودن مجوزِ نادیده‌گرفتن AGPL یا فرض وجود AI کامل رایگان نیست. API پولی/LLM اجباری نیست؛ استفادهٔ هزینه‌دار فقط با بودجه و تأیید. GitHub Actions برای آزمون و Job دسته‌ایِ محدود و Artifact است، نه سرور دائمی چت یا پل کنترل Windows.

**مرز وضعیت:** این بند تثبیت الزامات [پیشنهاد #26 در e371d2a1](https://github.com/alirezamizbani/building-ai-studio/blob/e371d2a11753bbfb89303bc75648783c8c098273/docs/PRODUCT_VISION_INTEGRATION_FIRST.md) در همین مرجع رسمی است؛ سند چشم‌انداز موازی ساخته نشده است. main فقط قابلیت‌های محدود ثبت‌شده را دارد؛ Dock/چت عمومی/کنترل برنامه‌ها هدف `PLANNED/BLOCKED` هستند. مدل/موتور محدود #29 اکنون در main fa6217a است؛ اتصال Studio در PR مستقلِ PRODUCT-INTEGRATION-01 باقی است. [نگاشت مسئولیت و لایه‌ها](SYSTEM_ARCHITECTURE.md) · [تصمیم Coordinator](decisions/005-shared-coordinator.md).

## 01. Foundation & Contracts

- **هدف و خروجی:** قرارداد نسخه‌دار، قابل نصب و قابل آزمون برای همهٔ بخش‌ها.
- **زیرمأموریت‌ها و وضعیت:** 01.1 تا 01.10 ادغام شده‌اند. هویت، UTC، Decimal و SI، هندسهٔ پایه، پروژه، عناصر، روابط، Job، ایجنت، Artifact و شواهد به‌همراه دو کاتالوگ نسخهٔ 1.0.0 در `main` موجودند.
- **وابستگی:** پایهٔ بخش‌های 02 تا 10.
- **پذیرش:** نصب از lock، آزمون قرارداد و JSON، تولید قطعی Schema، Ruff و CI سبز روی main.
- **باقی‌مانده:** مهاجرت نسخه‌های بعدی P01-1 و اجرای قیود تخصصی در بخش‌های مالک. [قرارداد انتشار Foundation](foundation-release-contract.md)

## 02. Gateway & Infrastructure

- **هدف و خروجی:** دریافت و نگهداری مجاز فایل واقعی، اجرای Job با سهمیه و ارائهٔ Artifact قابل دانلود.
- **زیرمأموریت‌ها و وضعیت:** 02.1 اجرای مصنوعی و 02.2 پذیرش Fixture ثابت DXF ادغام شده‌اند. 02.3 پذیرش DXF محلی را تحویل داده است. P02-1 و P02-2 برنامه‌ریزی شده‌اند.
- **وابستگی:** 01.7 و 01.8 برای Job و منشأ، و رابط ورودی برای 03 و 04.
- **پذیرش:** دریافت نمونهٔ واقعی مجاز و رد فایل نامعتبر یا دسترسی نامجاز، ثبت اندازه و هش، اجرای Job و دانلود خروجی با شاهد قابل بررسی.
- **باقی‌مانده:** بارگذاری دلخواه، احراز هویت، جداسازی پروژه، ذخیرهٔ پایدار، سهمیه و مدیریت خطا. [Cloud Smoke](cloud-smoke.md) · [پذیرش آزمایشی DXF](dxf-input.md)

## 03. Studio UI

- **هدف و خروجی:** فضای کار وب برای بارگذاری، مشاهدهٔ DXF/DWG واقعی، گفت‌وگو دربارهٔ نقشه و دانلود خروجی.
- **زیرمأموریت‌ها و وضعیت:** P03-1 رابط فایل و نمایش، P03-2 گفت‌وگو و بازبینی. 03.1 و 03.2 رابط محلی و نمایش شواهد در main هستند؛ Studio و دستیار پیشنهادی 03.3 در PR باز #25 و در انتظار پذیرش کاربرند. بارگذاری ابری/چت عمومی پذیرفته نشده است.
- **وابستگی:** 01 برای قرارداد، 02 برای فایل و Job، 04 برای نمایش و داده، 10 برای وضعیت راستی‌آزمایی.
- **پذیرش:** اجرای سرتاسری روی نمونهٔ مجاز از بارگذاری تا نمایش، پرسش مستند و دانلود، همراه با آزمون دسترسی و خطا.
- **باقی‌مانده:** میزکار کامل، چت مرکزی، بازخورد و اتصال مدل/پلان؛ رابط محلی و نمایش محدود شواهد موجود است.

## 04. Drawing Intelligence

- **هدف و خروجی:** خواندن DXF/DWG واقعی و استخراج ابعاد، مساحت، دهانه‌ها و هندسه؛ تشخیص معنایی دیوار، در، ستون، تیر، آسانسور و فضا؛ ثبت ناسازگاری معماری و سازه و پاسخ مستند به پرسش مهندس.
- **زیرمأموریت‌ها و وضعیت:** 04.1 تا 04.8 تحلیل محدود LINE/Polyline، متن/بلوک، تبدیل، اندازه‌گذاری و کنترل نامزد ستون را در main تحویل داده‌اند؛ این‌ها تشخیص معنایی عمومی یا تأیید سازه نیستند. P04-1 تا P04-4 خواندن، اندازه‌گیری، معنا و پاسخ را پوشش می‌دهند. کنترل Fixture بخش 02 فقط نوع بیرونی و هش را بررسی می‌کند.
- **وابستگی:** 01.3، 01.5 و مسیر دریافت 02؛ همکاری با مدل 05 و کنترل مستقل 10 برای تعارض و پاسخ.
- **پذیرش:** نمونه‌های واقعی مجاز با اندازه‌ها و عناصر مرجع، مقایسه در تلرانس مصوب، شناسایی تعارض نمونه و پاسخ با ارجاع به منبع.
- **باقی‌مانده:** خواننده و سازگاری DWG، توپولوژی، استخراج و تشخیص، ثبت عدم‌قطعیت.

## 05. Canonical Building Model

- **هدف و خروجی:** مدل مرجع ساختمان با شناسهٔ پایدار، روابط، دستگاه مختصات و منشأ قابل ردیابی.
- **زیرمأموریت‌ها و وضعیت:** P05-1 مدل و گراف، P05-2 چرخهٔ عمر، تبدیل دستگاه و یکپارچگی. قرارداد عناصر و هندسه در 01 موجود است؛ مدل محدود Project/Site/Floor/Space/Boundary/Adjacency/Access با IDs و ChangeSet/Diff/Undo از #29 در main fa6217a موجود است؛ این تحویل، تکمیل عمومی P05-1/2 نیست.
- **وابستگی:** 01 برای داده و 04 برای استخراج؛ منبع داده برای 08، 09 و 10.
- **پذیرش:** حفظ شناسه در ویرایش، ردیابی عنصر تا فایل و نسخهٔ ورودی، آزمون ارجاع یتیم، دستگاه مختصات و رفت‌وبرگشت داده.
- **باقی‌مانده:** گراف، توپولوژی، نسخه‌بندی موجودیت، مرز زمین نامنظم و ارجاع‌های واقعی.

## 06. Agent Runtime

- **هدف و خروجی:** Coordinator، نقش‌های توسعه‌پذیر و هستهٔ عمومی مستقل از ساختمان، با مدل‌های محلی و سرویس‌های AI قابل تعویض.
- **زیرمأموریت‌ها و وضعیت:** P06-1 زمان‌اجرا و P06-2 آداپتورها و نقش‌های تخصصی. 01.7 فقط قرارداد Job و ایجنت را دارد.
- **وابستگی:** 01.7 تا 01.9، اجرای Job در 02 و دادهٔ بخش‌های 04 و 05 برای نقش‌های مهندسی.
- **پذیرش:** اجرای هماهنگ کار چندمرحله‌ای با محدودیت واقعی بودجه و retry، تعویض ارائه‌دهنده و آزمون هسته با وظیفه‌ای خارج از ساختمان.
- **باقی‌مانده:** زمان‌بندی، ذخیرهٔ وضعیت، اجرای سقف مصرف، ارائه‌دهندهٔ محلی و اتصال سرویس مجاز.

## 07. Learning & Evaluation

- **هدف و خروجی:** ثبت بازخورد، آزمایش و مسیر یادگیری کنترل‌شده و قابل بازتولید.
- **زیرمأموریت‌ها و وضعیت:** P07-1 ثبت داده و آزمایش، P07-2 ارزیابی و انتشار کنترل‌شده. اجرای قابل پذیرش در `main` ثبت نشده است.
- **وابستگی:** منشأ در 01.8، تجربهٔ وب 03، رخداد اجرای 06 و ارزیابی مستقل 10.
- **پذیرش:** اجرای دوبارهٔ آزمایش با نسخهٔ داده و خط پایهٔ مشخص، ثبت نتیجه و تصمیم تأیید یا رد تغییر، و امکان بازگشت.
- **باقی‌مانده:** چرخهٔ بازخورد، سیاست داده، مجموعهٔ ارزیابی و ثبت تصمیم انتشار.

## 08. Design Factory

- **هدف و خروجی:** چند طرح جایگزین معماری و سازه و فایل‌های واقعی DXF، DWG و BIM در IFC، با مسیر RVT از افزونهٔ Revit.
- **زیرمأموریت‌ها و وضعیت:** P08-1 طراحی گزینه‌ها و P08-2 صادرات برنامه‌ریزی شده‌اند. P08-3 به دسترسی مجاز Revit موکول است. موتور محدود MVP-PLAN-01 از #29 در main fa6217a برای Brief صریح یک‌طبقهٔ ۱۰×۸ متر، سه گزینه و SVG/DXF معتبر موجود است؛ پذیرش هندسی آن DONE و کیفیت معماری NEEDS_DESIGN_REVIEW است. HYWE تحقیق اختیاری است و پیش‌نیاز موتور محصول نیست.
- **وابستگی:** 05 برای مدل، 06 برای هماهنگی، 09 برای گزینه‌های سازه و 10 برای کنترل مستقل.
- **پذیرش:** تولید و مقایسهٔ گزینه‌ها، بازخوانی DXF/DWG و IFC در ابزار سازگار و سنجش هندسه و دادهٔ BIM؛ برای RVT، ساخت و بازکردن فایل واقعی با افزونه در Revit مجاز.
- **باقی‌مانده:** موتور تولید، آداپتورهای خروجی و افزونهٔ RVT.

## 09. Structural Engineering

- **هدف و خروجی:** تحلیل و طراحی سازه با حل‌گر معتبر، گزارش محاسبات، پشتیبانی مقررات ایران و کاربری‌های گوناگون از جمله صنعتی و بیمارستانی؛ اتصال ETABS در صورت دسترسی مجاز.
- **زیرمأموریت‌ها و وضعیت:** P09-1 حل‌گر و طراحی، P09-2 مقررات و کاربری‌ها، P09-3 اتصال مشروط ETABS. اجرای سازه‌ای در `main` ثبت نشده است.
- **وابستگی:** واحدها و مراجع مقرراتی 01، مدل 05 و کنترل مستقل 10.
- **پذیرش:** مقایسه با نمونهٔ معیار و گزارش بازتولیدپذیر، ثبت ویرایش مقررات، آزمون کاربری‌ها و مقایسهٔ تبادل ETABS در محیط مجاز.
- **باقی‌مانده:** مدل تحلیلی، بارگذاری، طراحی، دادهٔ خاک حسب نیاز، پیاده‌سازی مقررات و اتصال مجاز.

## 10. Independent Verification

- **هدف و خروجی:** کنترل مستقل هندسه، سازگاری معماری و سازه و نتایج محاسباتی، همراه با شواهد نسخه‌دار، مستندات محاسبات و بازبینی مهندس مسئول.
- **زیرمأموریت‌ها و وضعیت:** P10-1 کنترل مستقل و P10-2 پروندهٔ بازبینی. 01.9 ساختار نتیجه و شاهد را دارد. کنترل‌های نامزد نقشه در 04 روی main هستند؛ کنترل مستقل پلان/بازخوانی DXF از #29 در main است، نه تکمیل همهٔ کنترل‌های مهندسی.
- **وابستگی:** 01.8 و 01.9، دادهٔ 04 و 05 و خروجی 08 و 09.
- **پذیرش:** اجرای کنترل با نمونهٔ قبول و رد معلوم، تطبیق شواهد واقعی، بازتولید از نسخه و ورودی، و ثبت تصمیم مهندس مستقل از وضعیت Job.
- **باقی‌مانده:** اجرای کنترل، احراز منشأ، معیارهای تخصصی و گردش بازبینی.

## دفتر دائمی مأموریت‌ها

`PLANNED` یعنی در برنامه، `IN_PROGRESS` یعنی اجرای جاری با شاهد، `IN_REVIEW` یعنی تحویل در بازبینی، `DONE` یعنی خروجی در main با شواهد پذیرش، `BLOCKED` یعنی مانع ثبت‌شده و `DEFERRED` یعنی تعویق مستند. ردیف‌های P شناسه‌های برنامه‌ریزی قابلیت‌اند و ترتیب یا شمارهٔ مأموریت اجرایی را تثبیت نمی‌کنند. خط تیره یعنی شاهد اجرایی در مخزن پیدا نشده است. Artifactهای CI با نگهداری یک روزه ممکن است منقضی شوند؛ لینک اجرای Workflow به‌عنوان شاهد تاریخی ثبت شده است.

| ID | بخش | مأموریت | وضعیت | وابستگی | PR | CI | خروجی قابل مشاهده | کار باقی‌مانده |
|---|---|---|---|---|---|---|---|---|
| 01.1 | 01 | بستهٔ مستقل و مرزهای معماری | `DONE` | — | [کامیت پایه](https://github.com/alirezamizbani/building-ai-studio/commit/4ab90624373bc1cbf8a4bb107f2a148ba4344e64) | [main](https://github.com/alirezamizbani/building-ai-studio/actions/runs/43284014091) | بستهٔ Python 3.12، تنظیم uv، اسناد معماری و آزمون smoke | — |
| 01.2 | 01 | هویت، نسخه و UTC | `DONE` | 01.1 | [#1](https://github.com/alirezamizbani/building-ai-studio/pull/1) | [main](https://github.com/alirezamizbani/building-ai-studio/actions/runs/43286366419) | UUID4/UUID5، نسخهٔ سازگار و زمان UTC | چرخهٔ عمر در 05 و سیاست مهاجرت در P01-1 |
| 01.3 | 01 | واحد، دستگاه محلی و تلرانس | `DONE` | 01.2 | [#2](https://github.com/alirezamizbani/building-ai-studio/pull/2) | [main](https://github.com/alirezamizbani/building-ai-studio/actions/runs/43288512980) | تبدیل Decimal، Z-up و مقایسهٔ اسکالر، نقطه و زاویه | تبدیل دستگاه و CRS در P05-2 |
| 01.4 | 01 | قرارداد پروژه و زمین | `DONE` | 01.3 | [#3](https://github.com/alirezamizbani/building-ai-studio/pull/3) | [main](https://github.com/alirezamizbani/building-ai-studio/actions/runs/43289672680) | SiteSpec، ProjectSpec و DesignCodeReference | مساحت زمین نامنظم، خاک و موقعیت در P05-2 و P09-2 |
| 01.5 | 01 | قراردادهای هندسی | `DONE` | 01.3، 01.4 | [#4](https://github.com/alirezamizbani/building-ai-studio/pull/4) | [main](https://github.com/alirezamizbani/building-ai-studio/actions/runs/43291391439) | شش مدل هندسی و JSON با Decimal | توپولوژی کامل در P04-2 و P10-1 |
| 01.6 | 01 | عناصر و روابط | `DONE` | 01.2، 01.5 | [#5](https://github.com/alirezamizbani/building-ai-studio/pull/5) | [main](https://github.com/alirezamizbani/building-ai-studio/actions/runs/43292531202) | ElementRecord و RelationRecord | گراف و وجود ارجاع‌ها در P05-1 |
| 01.7 | 01 | قرارداد Job و ایجنت | `DONE` | 01.2، 01.6 | [#6](https://github.com/alirezamizbani/building-ai-studio/pull/6) | [main](https://github.com/alirezamizbani/building-ai-studio/actions/runs/43295385817) | JobRecord، AgentTask و AgentResult | اجرای وضعیت، بودجه و retry در P06-1 |
| 01.8 | 01 | Artifact و منشأ فایل | `DONE` | 01.2، 01.7 | [#7](https://github.com/alirezamizbani/building-ai-studio/pull/7) | [main](https://github.com/alirezamizbani/building-ai-studio/actions/runs/43299858634) | ArtifactManifest و تطبیق اندازه و SHA-256 | ذخیره‌سازی و کنترل اصالت در P02-2 و P10-1 |
| 01.9 | 01 | شواهد و نتیجهٔ راستی‌آزمایی | `DONE` | 01.8 | [#8](https://github.com/alirezamizbani/building-ai-studio/pull/8) | [main](https://github.com/alirezamizbani/building-ai-studio/actions/runs/43301039386) | EvidenceReference و VerificationResult | اجرای کنترل و بازبینی در P10-1 و P10-2 |
| 01.10 | 01 | انتشار قراردادها و JSON Schema | `DONE` | 01.1 تا 01.9 | [#9](https://github.com/alirezamizbani/building-ai-studio/pull/9) | [main](https://github.com/alirezamizbani/building-ai-studio/actions/runs/43302849614) | دو کاتالوگ نسخهٔ 1.0.0 برای ۱۷ مدل و کنترل در CI | سازگاری نسخه‌های بعدی در P01-1 |
| 02.1 | 02 | Cloud Smoke و گزارش دانلودشدنی | `DONE` | 01.10 | [#10](https://github.com/alirezamizbani/building-ai-studio/pull/10) | [main](https://github.com/alirezamizbani/building-ai-studio/actions/runs/43305131833)، [اجرای دستی](https://github.com/alirezamizbani/building-ai-studio/actions/runs/43305140676) | گزارش مصنوعی و Manifest، دانلود و تطبیق هش؛ [Artifact روی main](https://github.com/alirezamizbani/building-ai-studio/actions/runs/43305140676/artifacts/13984315360) | پردازش پایدار فایل واقعی در P02-1 و P02-2 |
| 02.2 | 02 | پذیرش Fixture ثابت DXF | `DONE` | 02.1، 01.8 | [#11](https://github.com/alirezamizbani/building-ai-studio/pull/11) | [main](https://github.com/alirezamizbani/building-ai-studio/actions/runs/43310459035)، [DXF Input روی PR](https://github.com/alirezamizbani/building-ai-studio/actions/runs/43305659425) | سقف ۲٬۰۰۰٬۰۰۰ بایت، کنترل مسیر و هش، دو JSON؛ [Artifact روی PR](https://github.com/alirezamizbani/building-ai-studio/actions/runs/43305659425/artifacts/13982833021) | ورودی واقعی DXF/DWG در P02-1 و تحلیل در 04 |
| 02.3 | 02 | پذیرش و تحلیل DXF انتخابی از CLI محلی | `DONE` | 02.2، 04.1، ArtifactManifest | [PR](https://github.com/alirezamizbani/building-ai-studio/pull/15) | [main، ۴۲۶ آزمون](https://github.com/alirezamizbani/building-ai-studio/actions/runs/43328485479)، [DXF File Job](https://github.com/alirezamizbani/building-ai-studio/actions/runs/43325591915) | [سه JSON با منشأ و هش](dxf-file-job.md)؛ [Artifact](https://github.com/alirezamizbani/building-ai-studio/actions/runs/43325591915/artifacts/13992407274) | بارگذاری و DWG در P02-1 و بخش 03 |
| 03.1 | 03 | پنجرهٔ محلی تحلیل DXF | `DONE` | 02.3، 04.1 | [PR](https://github.com/alirezamizbani/building-ai-studio/pull/16) | [Foundation CI روی main](https://github.com/alirezamizbani/building-ai-studio/actions/runs/43333414040) | [رابط محلی، پیش‌نمایش XY و سه دانلود JSON](web-dxf-mvp.md)؛ [Chrome](https://github.com/alirezamizbani/building-ai-studio/actions/runs/43333233801) | بارگذاری ابری، احراز هویت، ذخیرهٔ پایدار، نمایش کامل DXF/DWG و گفت‌وگوی AI در کارهای بعدی |
| 03.2 | 03 | نمایش محلی بررسی اندازه‌گذاری | `DONE` | 03.1، 04.7 | [PR #23](https://github.com/alirezamizbani/building-ai-studio/pull/23) | [main، ۵۲۹ آزمون](https://github.com/alirezamizbani/building-ai-studio/actions/runs/43408733814)، [Chrome](https://github.com/alirezamizbani/building-ai-studio/actions/runs/43406972761)، [Foundation و Chrome](https://github.com/alirezamizbani/building-ai-studio/pull/23/checks) | [پیش‌نمایش شواهد و سه دانلود](web-dxf-review.md) | استودیوی کامل و گفت‌وگو در P03-1 و P03-2 |
| 04.1 | 04 | تحلیل هندسهٔ LINE از Fixture ثابت DXF | `DONE` | 01.3، 01.8، 02.2 و ورودی ثابت با SHA-256 | [#14](https://github.com/alirezamizbani/building-ai-studio/pull/14) | [main، ۴۱۲ آزمون](https://github.com/alirezamizbani/building-ai-studio/actions/runs/43325127068)، [تحلیل روی PR](https://github.com/alirezamizbani/building-ai-studio/actions/runs/43323887471) | گزارش XYZ، طول خام، Layer و Bounding Box با Manifest؛ [Artifact](https://github.com/alirezamizbani/building-ai-studio/actions/runs/43323887471/artifacts/13991691870) | خواندن گسترده‌تر DXF/DWG در P04-1 |
| 04.2 | 04 | تحلیل Polyline و اندازه‌گیری مرز ساده | `DONE` | 04.1، 03.1 | [PR](https://github.com/alirezamizbani/building-ai-studio/pull/17) | [Foundation روی main، ۴۵۰ آزمون](https://github.com/alirezamizbani/building-ai-studio/actions/runs/43337202655)، [Chrome](https://github.com/alirezamizbani/building-ai-studio/actions/runs/43335421559) | [محیط، مساحت و SVG](dxf-polylines.md) | واحدگذاری واقعی، قوس، DWG و تحلیل معنایی و سازه در کارهای بعدی |
| 04.3 | 04 | طرح فنی فهم چندرشته‌ای | `DONE` | 04.2، 01.8، 01.9 | [PR](https://github.com/alirezamizbani/building-ai-studio/pull/18) | [Foundation CI](https://github.com/alirezamizbani/building-ai-studio/actions/runs/43397099985) | [معماری و پوشش رشته‌ای](drawing-intelligence/architecture.md) | استخراج در 04، مدل و روابط در 05، Adapterهای تخصصی و تحلیل سازه در 09، بررسی مستقل در 10؛ بهینه‌سازی گزینه‌ها در 08 |
| 04.4 | 04 | استخراج خام متن، بلوک و نماد CAD | `DONE` | 04.3، 02.3، 01.8 | [PR](https://github.com/alirezamizbani/building-ai-studio/pull/19) | [main، ۴۸۰ آزمون](https://github.com/alirezamizbani/building-ai-studio/actions/runs/43400237556)، [شواهد CI](https://github.com/alirezamizbani/building-ai-studio/actions/runs/43397833554) | [شواهد و Manifest](drawing-intelligence/raw-evidence.md) | تشخیص معنایی، شبکه، DWG و کنترل مهندسی در مأموریت‌های بعدی |
| 04.5 | 04 | تبدیل نقطهٔ مرجع CAD در Layout | `DONE` | 04.4، 02.3، 01.8 | [PR #20](https://github.com/alirezamizbani/building-ai-studio/pull/20) | [main، ۴۹۰ آزمون](https://github.com/alirezamizbani/building-ai-studio/actions/runs/43402524305)، [DXF Evidence](https://github.com/alirezamizbani/building-ai-studio/actions/runs/43401110375) | [گزارش موقعیت و زنجیرهٔ تبدیل](drawing-intelligence/transforms.md) | MINSERT، XREF، Viewport، منحنی‌ها، شبکه‌ها، تفسیر معماری، سازه، مکانیک و برق و کنترل مهندسی |
| 04.6 | 04 | استخراج اندازه‌گذاری و ثبت موارد نیازمند بررسی | `DONE` | 04.5، 02.3، 01.8 | [PR #21](https://github.com/alirezamizbani/building-ai-studio/pull/21) | [main، ۵۰۰ آزمون](https://github.com/alirezamizbani/building-ai-studio/actions/runs/43404684503)، [بررسی‌های PR](https://github.com/alirezamizbani/building-ai-studio/pull/21/checks)، [DXF Dimensions](https://github.com/alirezamizbani/building-ai-studio/actions/runs/43403048171) | [گزارش مستقل DIMENSION و دو Manifest](drawing-intelligence/dimensions.md) | واحدگذاری، هندسهٔ بلوک، قوس و مقایسهٔ مستقل |
| 04.7 | 04 | مقایسهٔ نامزد LINE با اندازه‌گذاری Aligned | `DONE` | 04.1، 04.6، 02.3، 01.8 | [PR #22](https://github.com/alirezamizbani/building-ai-studio/pull/22) | [main، ۵۱۸ آزمون](https://github.com/alirezamizbani/building-ai-studio/actions/runs/43406167768)، [Foundation و Crosscheck](https://github.com/alirezamizbani/building-ai-studio/pull/22/checks) | [شواهد و Manifest](drawing-intelligence/dimension-line-crosscheck.md) | پیوند مستقل با عضو واقعی در P04-DIM |
| 04.8 | 04 | تطبیق محدوده‌های معرفی‌شده به‌عنوان ستون | `DONE` | 04.2، 02.3 | [PR #24](https://github.com/alirezamizbani/building-ai-studio/pull/24) | [Foundation و DXF Column Crosscheck](https://github.com/alirezamizbani/building-ai-studio/pull/24/checks) | [گزارش تطبیق معماری و سازه](drawing-intelligence/column-crosscheck.md) | کنترل تیر، دیوار، بازشو، آسانسور و بررسی مستقل |
| 03.3 / MVP-01 | 03 / 02 | استودیوی مقایسه و دستیار محلی | `IN_REVIEW` | 03.2، 04.8؛ پذیرش کاربر حل‌نشده | [#25](https://github.com/alirezamizbani/building-ai-studio/pull/25) | [Windows/Chrome](https://github.com/alirezamizbani/building-ai-studio/actions/runs/43419377618) | کد فقط در شاخه؛ پاسخ قطعی ابزارمحور، نه AI عمومی | رفع/بازبینی کاربردپذیری و ادغام فقط با تأیید |
| SPIKE-HYWE-01 | 08 / 02 / 10 | اتصال headless Python و HYWE | `IN_REVIEW` | 01؛ .NET10 و upstream ثابت | [#27](https://github.com/alirezamizbani/building-ai-studio/pull/27) | [bridge PASS](https://github.com/alirezamizbani/building-ai-studio/actions/runs/43838337916) | اتصال PASS؛ هندسه LIMITED؛ تحقیق شاخه‌ای | بازبینی مستقل، نه وابستگی اجباری تولید |
| SPIKE-HYWE-02 | 08 / 10 | مقایسه و اصلاح هندسهٔ واقعی HYWE | `IN_REVIEW` | #27؛ پایهٔ PR همان شاخه است | [#28](https://github.com/alirezamizbani/building-ai-studio/pull/28) | [geometry evidence](https://github.com/alirezamizbani/building-ai-studio/actions/runs/43843969904) | UNSUITABLE به‌عنوان موتور مستقل در قیود آزمون؛ repair REJECTED | نگهداری دانش و شواهد؛ اتصال موفق جای هندسهٔ معتبر نیست |
| MVP-PLAN-01 | 05 / 08 / 10 / 02 | Brief تا مدل، سه پلان واقعی و Diff/Undo | `DONE` | قرارداد 01؛ Brief صریح؛ شواهد HYWE، بدون وابستگی به آن | [#29](https://github.com/alirezamizbani/building-ai-studio/pull/29) | [MVP_PASS پس از آشتی](https://github.com/alirezamizbani/building-ai-studio/actions/runs/43878770617) | در شاخه: MVP_PASS، سه گزینه PASS، Undo PASS؛ ۵۷۶ آزمون با extra و صفر Skip؛ UNKNOWN واقعی و Artifact بازخوانی‌شده | بازبینی/ادغام مجاز پیش از اتصال به Studio؛ نه تأیید مقررات |
| PRODUCT-REVIEW-01 | 10 / 08 | بازبینی فضایی مستقل سه پلان PR #29 | `DONE` | خروجی واقعی MVP در 1b2e5d7؛ بدون تغییر موتور | [#29](https://github.com/alirezamizbani/building-ai-studio/pull/29) | [گزارش در Actions](https://github.com/alirezamizbani/building-ai-studio/actions/runs/43887150063) | [گزارش تصویری](product-review/README.md)؛ هر سه NEEDS_DESIGN_REVIEW؛ شمال/پنجره/مبلمان UNVERIFIED | بازبینی معمار و تکمیل داده؛ نه ادغام یا توسعهٔ تازه |
| STUDIO-MERGE-01 | 02 / 03 / 01 / 10 | ادغام کنترل‌شده Studio و Windows | `IN_PROGRESS` | #31 ادغام و main آن پذیرفته شد؛ #32 بازسازی روی همان main | [#32، پایهٔ main](https://github.com/alirezamizbani/building-ai-studio/pull/32) | [گیت اول روی main](https://github.com/alirezamizbani/building-ai-studio/actions/runs/43919681753) | [ثبت نقطهٔ کنترل و روش حفظ تغییرات](studio-merge.md)؛ نتیجه نهایی ادغام/CI در رکورد زندهٔ #32 | فقط ادغام مشروط #32، پذیرش main نهایی و توقف؛ هیچ قابلیت جدید |
| PRODUCT-WINDOWS-01 | 02 / 01 / 10؛ استفاده از 03 / 05 / 08 | محدودسازی بومی Windows و پذیرش Studio | `IN_REVIEW` | شاخهٔ #31 در a7047b7؛ بدون ادغام | [#32، پایهٔ #31](https://github.com/alirezamizbani/building-ai-studio/pull/32) | [Windows PASS](https://github.com/alirezamizbani/building-ai-studio/actions/runs/43917454698)؛ [Linux ۵۹۸ بدون Skip](https://github.com/alirezamizbani/building-ai-studio/actions/runs/43917454677) | [گزارش و دانلود](plan-windows.md)؛ ۶۶ آزمون Windows، Job Objects/Chrome/سه پلان/DXF و تطبیق مدل با Linux | بازبینی PR وابسته؛ لپ‌تاپ NOT_TESTED، Undo تعاملی DEFERRED |
| PRODUCT-INTEGRATION-01 | 02 / 03؛ استفاده از 05 / 08 / 10 | اتصال Studio محلی | `DONE` | main 64d43b5؛ ادغام مجاز #31 | [#31](https://github.com/alirezamizbani/building-ai-studio/pull/31) | [main ۵۹۷ بدون Skip](https://github.com/alirezamizbani/building-ai-studio/actions/runs/43919681753)؛ [Studio main](https://github.com/alirezamizbani/building-ai-studio/actions/runs/43919686562) | فرم/Job/سه SVG/DXF/نسخه-Diff واقعی؛ Artifact main دانلود و بازخوانی شد | Undo تعاملی DEFERRED؛ کیفیت NEEDS_DESIGN_REVIEW |
| ARCH-TREE-01 | سراسری 01–10 | درخت واقعی/هدف و حافظهٔ اجرایی | `DONE` | main 3416e184؛ بررسی PRهای 12 و 25–29 | [#30](https://github.com/alirezamizbani/building-ai-studio/pull/30) | [main Foundation PASS](https://github.com/alirezamizbani/building-ai-studio/actions/runs/43874328827) | [ممیزی و شواهد](architecture/ARCH-TREE-01.md)، [درخت](SYSTEM_ARCHITECTURE.md)، [نمایه](PROJECT_STATE.md)، ADRها؛ [بازبینی نهایی و بازیابی مستقل ۷/۷](architecture/ARCH-TREE-01-FINAL-REVIEW.md) | ادغام Squash با تأیید کاربر در bd1b2b2؛ توقف مأموریت معماری |
| P04-DIM | 04 / 10 | مقایسهٔ مستقل اندازه‌گذاری با هندسهٔ عضو واقعی | `PLANNED` | 04.6، P04-2، P04-3، P10-1 | — | — | — | پیوند مستند به عضو، واحد و تلرانس معتبر، بازاندازه‌گیری مستقل |
| P01-1 | 01 | مهاجرت و سازگاری نسخه‌های بعدی | `DEFERRED` | نسخهٔ بعدی قرارداد و نیاز مصرف‌کننده | — | — | — | با تغییر نسخه، سیاست مهاجرت و آزمون سازگاری تعیین شود |
| P02-1 | 02 | پذیرش فایل واقعی DXF/DWG | `PLANNED` | 01.8، 02.2 | — | — | — | ورودی بارگذاری‌شده، سیاست نوع، اندازه، مسیر و نمونهٔ واقعی مجاز |
| P02-2 | 02 | دسترسی، ذخیره‌سازی و اجرای Job | `PLANNED` | 01.7، 01.8، P02-1 | — | — | — | جداسازی دسترسی پروژه، نگهداری، خطا، سهمیه و چرخهٔ Artifact |
| P03-1 | 03 | بارگذاری، نمایش و دانلود در وب | `PLANNED` | P02-1، P02-2، P04-1 | — | — | — | جریان وب با فایل واقعی و نمایش ورودی و خروجی |
| P03-2 | 03 | گفت‌وگو، شواهد و بازبینی در وب | `PLANNED` | P03-1، P04-4، P10-2 | — | — | — | پرسش و پاسخ مستند، نمایش اختلاف و نتیجهٔ بازبینی |
| P04-1 | 04 | خواندن و آماده‌سازی نمایش DXF/DWG واقعی | `PLANNED` | 04.1، P02-1 | — | — | — | خوانندهٔ DXF و مسیر سازگار و مجاز برای DWG |
| P04-2 | 04 | استخراج هندسه و اندازه‌گیری | `PLANNED` | P04-1، 01.3، 01.5 | — | — | — | ابعاد، مساحت، دهانه‌ها، واحدها و آزمون توپولوژی |
| P04-3 | 04 | تشخیص معنایی عناصر و فضاها | `PLANNED` | P04-2، 01.6 | — | — | — | دیوار، در، ستون، تیر، آسانسور و فضا همراه با منشأ و عدم‌قطعیت |
| P04-4 | 04 | ناسازگاری و پاسخ مستند مهندس | `PLANNED` | P04-2، P04-3، P05-1، P10-1 | — | — | — | نمونه‌های تعارض معماری و سازه و پاسخ با ارجاع به نقشه و شاهد |
| P05-1 | 05 | مدل مرجع و روابط قابل ردیابی | `PLANNED` | 01.4 تا 01.6، 01.8، P04-2 | — | — | — | گراف معتبر، ثبات شناسه و ارجاع عنصر به منبع |
| P05-2 | 05 | چرخهٔ عمر، دستگاه‌ها و یکپارچگی مدل | `PLANNED` | P05-1، 01.3 | — | — | — | نسخه‌ها، تبدیل دستگاه و CRS صریح، ارجاع‌ها و مرز زمین نامنظم |
| P06-1 | 06 | هستهٔ عمومی چندایجنتی و Coordinator | `PLANNED` | 01.7 تا 01.9، P02-2 | — | — | — | نقش پویا، کنترل سقف، وضعیت، retry و آزمون در حوزهٔ غیرساختمانی |
| P06-2 | 06 | ارائه‌دهنده‌های قابل تعویض و نقش‌های مهندسی | `PLANNED` | P06-1 | — | — | — | تعویض مدل محلی و سرویس AI مجاز و جداسازی نقش‌های ساختمان |
| P07-1 | 07 | بازخورد، داده و آزمایش قابل بازتولید | `PLANNED` | 01.8، 01.9، P03-2، P06-1 | — | — | — | ثبت بازخورد، نسخهٔ داده و خروجی آزمایش با منشأ |
| P07-2 | 07 | یادگیری کنترل‌شده و انتشار تغییر | `PLANNED` | P07-1، P10-1 | — | — | — | خط پایه، ارزیابی مستقل، تأیید انتشار و بازگشت |
| P08-1 | 08 | طرح‌های جایگزین معماری و سازه | `PLANNED` | P05-1، P06-1، P09-1 | — | — | — | چند گزینهٔ متمایز، قیود و دلیل مقایسهٔ قابل مشاهده |
| P08-2 | 08 | خروجی واقعی DXF/DWG/IFC | `PLANNED` | P08-1، P05-1 | — | — | — | بازخوانی فایل‌ها، آزمون هندسه و دادهٔ BIM؛ تأیید ابزار مجاز DWG |
| P08-3 | 08 | خروجی واقعی RVT از افزونهٔ Revit | `DEFERRED` | P08-2، دسترسی و مجوز Revit | — | — | — | نمونهٔ افزونه و بازکردن پروژهٔ تولیدشده در Revit مجاز |
| P09-1 | 09 | مدل تحلیلی، حل‌گر و طراحی سازه | `PLANNED` | 01.3، P05-1 | — | — | — | نمونهٔ معیار، گزارش محاسبات و مقایسهٔ مستقل نتایج |
| P09-2 | 09 | مقررات ایران و کاربری‌ها | `PLANNED` | P09-1، 01.4 | — | — | — | مراجع نسخه‌دار، آزمون صنعتی و بیمارستانی، و دادهٔ خاک در صورت نیاز |
| P09-3 | 09 | اتصال ETABS | `DEFERRED` | P09-1، دسترسی و مجوز ETABS | — | — | — | ورود و خروج مدل در محیط مجاز و تطبیق نتیجه با نمونهٔ معیار |
| P10-1 | 10 | کنترل مستقل و شواهد قابل بازتولید | `PLANNED` | 01.8، 01.9، P05-1 | — | — | — | کنترل توپولوژی، داده و محاسبه با ورودی، نسخه و شاهد |
| MFEB-AUDIT-01 | 10 / 07 / 02 | ممیزی مستقل نسخه‌های موجود، آزمون دودی و شواهد اجرایی | `IN_REVIEW` | P10-1، PR #61/#64 | [#65](https://github.com/alirezamizbani/building-ai-studio/pull/65) | [CI دقیق شاخه](https://github.com/alirezamizbani/building-ai-studio/pull/65/checks) | ارزیاب مستقل، اجرا و ردیابی نسخه‌های قفل‌شده، Artifact خام | H25 و دفتر اجرای رسمی در Git پیدا نشد؛ پذیرش Windows/DWG واقعی، ۱۵۰ خانواده و بنچمارک علمی باز است |
| P10-2 | 10 | بازبینی مهندس مسئول | `PLANNED` | P10-1، P03-1 | — | — | — | پروندهٔ بازبینی، مستندات محاسباتی و ثبت تصمیم مهندس |
| P-GOV-1 | سراسری | Mission Gate، کنترل ماشینی مأموریت و قالب PR | `PLANNED` | نقشهٔ جامع و تصمیم مجزا دربارهٔ سیاست ادغام | [پیشنهاد #12](https://github.com/alirezamizbani/building-ai-studio/pull/12) | — | — | بازبینی امنیت گیت، تعریف معیارهای کنترل و افزودن قالب PR در مأموریت مستقل |

## اولویت بعدی و وابستگی‌های آینده

شرط **پذیرش محدود و ادغام #29** اکنون محقق شده است؛ رابط کوچک مدل/موتور پلان به Studio در PRODUCT-INTEGRATION-01 برای بازبینی مستقل ساخته می‌شود؛ ابتدا وضعیت پذیرش UI در #25 و پایهٔ مجاز آن بررسی شود. این اولویت مجوز شروع مأموریت بعدی یا ساخت قابلیت در ARCH-TREE-01 نیست؛ شناسه و پذیرش مأموریت بعدی باید جداگانه تعیین شود. MVP محدود برای کار قطعی به Runtime عمومی 06 یا سازه 09 نیاز ندارد؛ P08-1 وسیع‌تر همچنان وابستگی‌های خود را دارد.

- مغز معماری و پیشنهادهای AI: P06-1/2 + مدل پذیرفته‌شدهٔ 05 + قواعد صریح 08 + کنترل مستقل P10-1؛ هسته عمومی مستقل از ساختمان و یک Coordinator مشترک باقی است.
- حافظهٔ یادگیری: P07-1/2 پس از منشأ/نسخهٔ داده، بازخورد و خط پایهٔ ارزیابی مستقل؛ PROJECT_STATE حافظهٔ دانش توسعه است، نه موتور یادگیری محصول.
- تحلیل سایت: ادامهٔ P05-2 با CRS/مرز واقعی، منشأ داده/مقررات و قیود صریح؛ موقعیت/اقلیم/ضوابط مجهول استنباط نشوند.
- IFC/BIM و نرم‌افزارها: P08-2/3 پس از مدل و بازخوانی مستقل؛ Revit 2024/AutoCAD به محیط Windows/API/مجوز و تبادل واقعی نیاز دارند. برنامهٔ پیشنهادی #26 اثبات اتصال نیست.
- سازه، ETABS/SAFE و تأسیسات: P09-1/2/3 و دامنهٔ چندرشته‌ای 04، مدل تحلیلی/حل‌گر/نمونهٔ معیار و P10-1 پیش‌نیازند؛ مجوز و محیط قابل آزمون برای نرم‌افزار مقصد لازم است. نه خروجی پلان و نه نرم‌افزار portable جای تأیید این‌ها نیست.

پوشش آیندهٔ ۹ رشته، ۱۹ زیرسامانه و ۵۷ کنترل برنامه‌ریزی‌شده در [ماتریس رشته‌ها](drawing-intelligence/discipline-matrix.md)، [کنترل‌ها](drawing-intelligence/engineering-checks.md) و کاتالوگ `src/building_ai/drawing/discipline_catalog.json` حفظ شده است؛ وجود کاتالوگ به‌معنای اجرای این کنترل‌ها نیست.

## اختلاف‌های ثبت‌شده و نحوهٔ نگهداری

README، شمار آزمون مقدمه، خلاصهٔ 03/04، وضعیت ادغام 04.8، انتشار Schema و نام‌گذاری 01.6 در این مأموریت با شواهد main اصلاح شدند. سابقهٔ اعداد و شناسه‌ها حفظ است. [جدول بدهی/تعارض](architecture/ARCH-TREE-01.md) مسیر، PR، head و شواهد هر یافته را ثبت می‌کند.

PR #12 سیاست قفل قدیمی و اسناد هم‌پوشان پیشنهاد می‌کند؛ در main فعال نیست. PR #26 پیش‌نویس چشم‌انداز است. PRهای #25، #27، #28 و #29 تغییرات موازی نقشهٔ راه دارند؛ متن آن‌ها هنگام ادغام مجاز باید در همین دفتر آشتی داده شود، نه اینکه یکی تمام دفتر را جایگزین کند. IN_REVIEW به‌معنای DONE نیست، حتی اگر CI سبز باشد. [راهنمای تعیین تکلیف](architecture/ARCH-TREE-01.md#open-pr-reconciliation-proposal-no-merge-performed).

برای هر مأموریت شناسه، وضعیت، وابستگی، PR، CI و خروجی ثبت شود. تغییر ترتیب وابستگی و عقب‌افتادگی را روشن می‌کند؛ حذف دامنه نیازمند تصمیم مستند است. اسناد وضعیت/معماری/ADR مکمل این مرجع‌اند، نه نقشه‌های راه رقیب.

## شاهد و دامنهٔ نخستین اجرای MVP-PLAN-01

در نخستین اجرا، پیش از آشتی حاضر، main در کامیت `3416e184ae78a61c2fd5cc4a89161998b9dd6943` و [آخرین Foundation CI با ۵۳۸ آزمون موفق](https://github.com/alirezamizbani/building-ai-studio/actions/runs/43412346044) تأیید شد. PRهای ۱۲، ۲۵، ۲۶ (Draft)، ۲۷ و ۲۸ باز و ادغام‌نشده‌اند؛ آخرین Foundation آن‌ها سبز بود. معرفی ۴۰۰ آزمون در آن زمان تاریخی بود و اکنون اصلاح شده است. در آن مرحله هیچ PR قبلی ادغام نشد و شاخهٔ `mvp/plan-01` از main ساخته شد؛ بعدتر #30 طبق تأیید کاربر در bd1b2b2 ادغام شد و اکنون همین تغییرات در #29 حفظ شده‌اند.

[شاهد اتصال HYWE در #27](https://github.com/alirezamizbani/building-ai-studio/pull/27) و [ارزیابی هندسهٔ نامناسب برای موتور مستقل در #28](https://github.com/alirezamizbani/building-ai-studio/pull/28) مبنای فنی این انتخاب‌اند، نه قابلیت ادغام‌شده در main. FloorPlan6 و Architectural Concept Design واقعاً در محیط جداگانه اجرا شدند؛ CP-SAT + Shapely و ezdxf موجود برای محصول محدود انتخاب شد. کد یا وابستگی AGPL به بستهٔ محصول وارد نشده است.

تحویل محدود شامل مدل اجرایی 05 با قراردادهای موجود و شناسه‌های پایدار، مولد 08، بررسی مستقل 10، سه خانوادهٔ چیدمان و تغییر نسخه‌دار/Diff/Undo است. قراردادهای عمومی و دو کاتالوگ Schema برای ۱۷ مدل بدون تغییر باقی مانده‌اند. پذیرش پایه، سه گزینه و Undo جدا ثبت می‌شوند و INFEASIBLE/UNKNOWN از هم تفکیک می‌شوند. موفقیت هندسی به‌معنای تأیید مقررات یا کیفیت حرفه‌ای معماری نیست. [Brief و حدود پذیرش، فرمان‌ها، مقایسهٔ موتورها و شواهد](plan-mvp/README.md).

دامنهٔ آیندهٔ محصول، از جمله مغز معماری/استدلال و هماهنگی 06، حافظه و یادگیری 07، تحلیل سایت و مدل مرجع کامل 04/05، BIM/IFC و اتصال Revit/ETABS در 08/09 محفوظ است؛ در این مأموریت ساخته نشده و P05-1/P08-1/P08-2 یا هیچ بخش کامل دیگری DONE نشده است. این MVP جایگزین نقشهٔ ده‌بخشی نیست.

### آشتی PR #29 با main پس از #30

در همین مأموریت MVP-PLAN-01، main در `bd1b2b2b1f4e2ffad463381197673abdc9f33614` به شاخهٔ `mvp/plan-01` وارد شد. README با نگهداری چشم‌انداز/Software Dock/حافظه و راهنمای CLI ترکیب شد؛ تعارض انتهای این دفتر با نگهداری متن معماری و شواهد MVP حل شد. شماره‌های تاریخی و آیندهٔ ده‌بخشی محفوظ‌اند؛ موتور و مدل هنوز در PR باز #29 هستند. پذیرش مجدد، UNKNOWN و شرط موفقیت در [گزارش آشتی](plan-mvp/reconciliation.md) ثبت می‌شود. هیچ PR دیگری تغییر نکرد و این اقدام مجوز ادغام نیست.

## وضعیت PRODUCT-INTEGRATION-01

موتور #29 با تأیید کاربر در fa6217a وارد main شد و Workflow پلان دقیقاً روی همین کامیت به‌صورت دستی اجرا و Artifact آن بازخوانی شد؛ DONE موتور فقط برای دامنهٔ مفهومی محدود است. NEEDS_DESIGN_REVIEW و UNVERIFIEDهای PRODUCT-REVIEW-01 محفوظ‌اند. اتصال Studio در شاخه/PR مستقل و پس از موفقیت A آغاز شد؛ گام بعدی فقط بازبینی انسانی این اتصال است، نه ساخت مغز AI یا تغییر حل‌گر. تاریخچهٔ متن/شواهد پیشین دفتر باقی است؛ [نمایهٔ زنده‌پذیر](PROJECT_STATE.md) و [گزارش مأموریت](plan-studio.md) وضعیت فعلی را دقیق تفکیک می‌کنند.

## نقطهٔ کنترل STUDIO-MERGE-01

مأموریت جاری صریحاً ادغام ترتیبی #31 و #32 را مجاز کرده است؛ دستورهای توقف
مأموریت‌های قبلی مجوز این مأموریت را لغو نمی‌کنند. #31 در64d43b5 ادغام و
پذیرش اختصاصی main با۵۹۷ آزمون/صفر Skip و مرورگر واقعی موفق شد. #32 با حفظ
دقیق درخت قبلی، فقط به‌عنوان delta اختصاصی Windows روی این main بازسازی می‌شود.
وضعیت IN_PROGRESS/#32 IN_REVIEW در این سند مربوط به زمان ثبت پیش از گیت نهایی
است؛ [رکورد زندهٔ #32](https://github.com/alirezamizbani/building-ai-studio/pull/32)
مرجع SHA ادغام و اجرای نهایی است. پس از موفقیت گیت‌ها فقط ادغام مجاز و کنترل
main انجام شود؛ کیفیت معماری تأیید نشده و Undo تعاملی DEFERRED باقی است.


## STUDIO-INLINE-DXF-01 — 2026-11-29 — IN_REVIEW
مالک 03، وابسته به API موجود 02/04. فرم واقعی DXF، پیش‌نمایش، گزارش و بررسی اندازه‌گذاری در `/plan/` با استفادهٔ مجدد از `/analyze` و `/crosscheck`؛ Drag & Drop یک DXF. گیت: Chrome upload معتبر، رد فایل خراب و عدم رگرسیون تولید پلان. CI و آزمون محلی هنوز تأیید نشده‌اند؛ DWG و انتقال خودکار به Brief خارج از دامنه. شاخه `fix/studio-inline-dxf-upload`؛ main دست‌نخورده.


## STUDIO-WORKBENCH-01 — 2026-11-29 — IN_REVIEW
مالک 03 و اصلاح محدود مسیر صفحه در 02، پایهٔ PR50. محیط مرکزی نمایش DXF و پلان منتخب، پنل فایل، قیود و شواهد، زوم/جابجایی نمای DXF، نمایش صریح قابلیت‌های غیرفعال و حفظ API موجود. گیت: Chrome upload/zoom/selection و تولید/دانلود سابق، API URL query regression؛ CI و پذیرش محلی در انتظار. بدون چت فعال، اتصال CAD، تغییر مغز یا ذخیره پروژه.


## STUDIO-UNIVERSAL-INPUT-01 — 2026-11-29 — IN_REVIEW
Owners 02/03/04; reuses 05 Brief and 08/10 planner. Single upload dispatch, source hash, explicit format catalog, bounded DXF/JSON/CSV/TXT/DOCX/SVG extraction; unsupported adapters explicitly reported; validated JSON Brief or limited rectangle candidate can be confirmed into the existing planner form. No full semantic reconstruction, new coordinator, persistent provenance graph, CAD/BIM binaries or OCR. CI pending; based on tested PR51; no merge.


## STUDIO-UX-V2-01 — 2026-11-29 — IN_REVIEW
Owner 03, based on green PR52. Separate actual file/plan views from collapsed evidence; explicit understanding/coverage and design source; bounded DXF layer selection, text/table/Brief presentation. [UX contract](architecture/UX-ARCHITECTURE-V2.md). Browser acceptance added; current CI and real user CAD pending. Persistent project, broader CAD rendering and semantic brain integration remain open. No merge.


## BRAIN-STUDIO-INTEGRATION-01 — IN_REVIEW
Bounded strategy→solver→verifier→UI slice, reuses PR49 quality review and portal repair. Explicit new topology ordering, independent geometry and DXF, measured pairwise differences, visible strategy and metrics. See [research and limits](architecture/BRAIN-STUDIO-INTEGRATION-01.md). CI and human acceptance pending; full MFEB/learning remains open.


## STUDIO-SITE-BOUND-DESIGN-01 — IN_REVIEW
Explicit server-bound source rectangle (single closed LWPOLYLINE among other entities), hash/origin/units, locked dimensions, no silent manual fallback, +Y north and −Y south. Bounded 4–20m grid; normalized local metres only; full CAD rendering, irregular sites and ML remain pending. CI and actual user drawing pending. Prior comparison readback recomputes quality metrics.


## STUDIO-INTERACTIVE-ARCHITECT-01 — IN_REVIEW
Local Ollama qwen3:8b via fixed loopback, bounded conversational requirements and allowlisted validated Brief proposals; explicit confirmation, stale proposal rejection and immutable bound site. No external API, arbitrary commands, full Coordinator, vision or trained layout model. Mocked contract tests only for model response; actual local Qwen acceptance pending.

## STUDIO-DWG-SIMPLE-01 — IN_REVIEW
- مالکان 02/04 (ورودی و آداپتور محلی)، 03 (Studio)، استفاده از 05/08/10 بدون تغییر معماری. پایهٔ صریح کاربر: [PR #63](https://github.com/alirezamizbani/building-ai-studio/pull/63)، `f3bc6eb3b809662d44befe929fa8534309c2f43d`.
- مسیر DWG→LibreDWG 0.15→DXF ASCII→تحلیل واقعی→شاهد خام DXF→تأیید کاربر→SiteBinding موجود. هش DWG و هش DXF جدا ثبت می‌شوند؛ شاهد مستقل باینری DWG نیست. خروجیِ مختصاتِ فایل ورودی بر هندسهٔ خوانده‌شده تکیه دارد. محدودیت‌های ۲MB، مرز هم‌محور، واحد معلوم و شبکه و حل موجود حفظ شده‌اند.
- راه‌اندازی یک‌باره با `scripts/install-dwg-reader.ps1` (فایل رسمی x64، SHA256 پین‌شده، نصب محلی بدون دسترسی مدیر یا تغییر AutoCAD). LibreDWG ابزار مستقل GPL-3.0-or-later است؛ هیچ کد یا باینری آن داخل مخزن کپی نشده و سرویس بیرونی/هزینه ندارد. اجرا محدود به فایل ارسالی و مسیر موقت، بدون shell، با زمان و محدودیت Job ویندوز؛ این حفاظت معادل sandbox امنیتی کامل نیست.
- نمای پیش‌فرض ساده: فایل، گفت‌وگو، نقشه، تأیید زمین، ورودی و تولید پلان؛ همهٔ کنترل‌ها/شواهد در نمای پیشرفته باقی می‌مانند. وضعیت ناموفق فایل یا طرح همچنان آشکار و مسیر مستقل از فایل صریح است. شمال نمایش +Y قراردادی است، نه ادعای شمال جغرافیایی.
- پذیرش: تست‌های واقعی DXF، تست قرارداد منشأ DWG، اجرای DWG باینری ساخته‌شده با ابزار در Windows، مرورگر ساده + مسیر‌های قبلی، کنترل هش، شواهد تصویری و خروجی واقعی طرح. [گردش کار آزمون بومی](https://github.com/alirezamizbani/building-ai-studio/actions/workflows/plan-windows.yml)؛ وضعیت بومی تا اجرای CI و پذیرش لپ‌تاپ NOT_TESTED.
- شواهد محلی 2026-12-17: `uv sync --locked` و `uv sync --locked --extra plan` موفق؛ Ruff و دو کاتالوگ ۱۷ مدل موفق؛ Foundation بدون extra: 559 PASS / 115 SKIP (نبود extra و native DWG)، پذیرش همهٔ تست‌ها با extra پیش از افزودن تست HTTP جدید: 673 PASS / 1 SKIP (native DWG). پس از افزودن تست HTTP واقعی با رمزگشای تزریقی: فایل تست DWG، 4 PASS / 1 SKIP، شامل اتصال به حل‌گر واقعی و بازخوانی خروجی source-XY. `node --check` و `git diff --check` موفق. مرورگر محلی اجرا نشد (باینری Chromium در محیط موجود نبود) و تبدیل باینری واقعی Windows هنوز شاهد CI لازم دارد.

- اصلاحات ثبت‌شده: [PR #64](https://github.com/alirezamizbani/building-ai-studio/pull/64)؛ [CI اولیه](https://github.com/alirezamizbani/building-ai-studio/actions/runs/50120198642) و پذیرش نهایی وابسته به سرشاخهٔ جاری PR است.

- چون اجرای گردش کار جدید روی شاخه آزمایشی در فهرست CI ظاهر نشد، آزمون باینری DWG و نمای ساده در گردش کارهای موجود Windows و Studio قرار گرفتند؛ اجرای تکراری حذف شد.

- CI روی e64cf0d: مسیر قبلی Studio و 47 آزمون API موفق ([شاهد](https://github.com/alirezamizbani/building-ai-studio/actions/runs/50120674379))؛ آزمون ساده در انتظار visibility خط افقی بدون ارتفاع متوقف شد. اکنون visibility خود SVG، طول/رنگ/ضخامت چهار ضلع و حجم قاب آزموده می‌شود. گیت MVP به دلیل یک Skip بومی متوقف شد ([شاهد](https://github.com/alirezamizbani/building-ai-studio/actions/runs/50120674340))؛ native acceptance به فرمان مستقل Windows منتقل شد تا شرط صفر Skip دست نخورَد. آزمون DWG محلی بعد از تغییر: 4 PASS / 0 SKIP. گزارش 674 PASS / 1 SKIP پیش از انتقال native معتبر است؛ پذیرش CI سرشاخه هنوز لازم است.

- روی a739342: 674 PASS / 0 SKIP محلی، [MVP](https://github.com/alirezamizbani/building-ai-studio/actions/runs/50121533453) و [Studio Linux شامل نمای ساده](https://github.com/alirezamizbani/building-ai-studio/actions/runs/50121533522) PASS. [Windows](https://github.com/alirezamizbani/building-ai-studio/actions/runs/50121533361): WINDOWS_E2E_PASS (9 بومی، 44 API، 42 مدل، صفر Skip)، نصب LibreDWG 0.15 و NATIVE_DWG_RECTANGLE_PASS واقعی؛ مرورگر DWG به دلیل خطای cache در خواندن مجدد پاسخ DevTools ناموفق. آزمون اکنون گزارش دریافت‌شده توسط رابط واقعی را مشاهده می‌کند و SHA فایل ارسالی را مستقل می‌سنجد. بازبینی تصویر DXF نمای ساده نشان داد نقشه در ارتفاع لپ‌تاپ پایین شروع می‌شد؛ نوار کنترل فشرده و معیار موقعیت/ارتفاع نقشه اضافه شد. شواهد سرشاخه جدید باید جداگانه بررسی شوند.

- پذیرش سرشاخه قبل از پیگیری کاربر، ce3011e: [Windows شامل DWG باینری و نمای ساده](https://github.com/alirezamizbani/building-ai-studio/actions/runs/50122671279)، [Studio Linux](https://github.com/alirezamizbani/building-ai-studio/actions/runs/50122671431)؛ در لپ‌تاپ کاربر DWG نمایش داده شد اما کد INSUNITS=1 و عدم انتقال زمین گزارش شد.
- اصلاح تکمیلی همان مأموریت: تفکیک شناسایی هندسه از انتخاب واحد؛ واحدهای m/cm/mm/in/ft، اصلاح صریح واحد روی همان بایت‌ها و ثبت declared_insunits / insunits / unit_basis در شاهد، اعتبارسنجی مستقل LWPOLYLINE یا دقیقاً چهار LINE بسته و هم‌لایه، عدم حدس یا گردکردن ابعاد. خروجی source-XY در واحد مؤثر با XY اصلی صادر می‌شود؛ UI نسبت به اصلاح واحد شفاف است و در نمای ساده مرز تأییدشده روی پلان دیده می‌شود. هیچ مسیر جایگزین مستقل خودکار وجود ندارد. محدودیت فعلی: مستطیل هم‌راستا، ابعاد دقیق روی شبکه ۰٫۱ متر؛ پلان تک‌طبقه ۴–۲۰ متر، برنامه‌ریزی ۴–۲۰۰ متر؛ کیفیت معماری/مقررات و فایل واقعی کاربر هنوز تأیید نشده.
- شواهد محلی اصلاح تکمیلی: همگام‌سازی وابستگی‌های قفل‌شده extra plan، Ruff، Schema (۲ کاتالوگ/۱۷ مدل)، node --check و git diff --check موفق؛ آزمون تخصصی ۱۸ PASS، رگرسیون کامل ۶۸۳ PASS / صفر Skip، شامل HTTP و حل‌گر واقعی و DXF بازخوانی‌شده با کد واحد نادرست و چهار خط. آزمون مرورگر محلی به علت نبود باینری Chromium پشت wrapper نصب‌شده شروع نشد؛ native DWG و Browser CI برای همین سرشاخه در انتظار هستند. فایل Drawing1.dwg واقعی کاربر دریافت نشده است.

- CI روی aadac125: [Studio Linux](https://github.com/alirezamizbani/building-ai-studio/actions/runs/50129730370) ۴۷ API PASS؛ مسیر مرورگر در assertion پیام عدم استفاده طراحی مستقل از فایل متوقف شد. هشدار صریح پیشین بازگردانده شد و select واحد برای عرض موبایل محدود شد. پذیرش سرشاخه جدید دوباره لازم است.



## STUDIO-METRIC-PARCEL-01 — IN_REVIEW — 2026-12-19
Owner 02 / 03 / 08 / 10. Base main `b595a16e`, [PR #66](https://github.com/alirezamizbani/building-ai-studio/pull/66), branch [fix/studio-metric-parcel-20261219](https://github.com/alirezamizbani/building-ai-studio/tree/fix/studio-metric-parcel-20261219). Acceptance: source-bound metric grid (1m/10cm/1cm), unchanged scale under zoom, conservative proposed rectangular envelope wholly inside one straight closed irregular polyline or exact closed LINE cycle, explicit confirmation and source-XY overlay after real solver/publication. Preserve full source outline, retain advanced tools in advanced view; no silent detached plan. Independent raw ASCII containment and native export API regression. Browser acceptance via [branch CI](https://github.com/alirezamizbani/building-ai-studio/actions?query=branch%3Afix%2Fstudio-metric-parcel-20261219). Full irregular polygon-native solving, setbacks/code verification, actual user's Drawing2.dwg, Windows laptop acceptance and H25 remain unverified. Interior envelope is **not** the buildable site or whole parcel; multi-storey capacity study blocked for this scope.


## STUDIO-LAPTOP-UX-FIX-01 — IN_REVIEW
بخش‌های مالک 02/03/05/10. پایه main `191f536`؛ ممیزی واقعی لپ‌تاپ STUDIO-LAPTOP-UX-AUDIT-01 گزارش ۹ نقص (۲ P1، ۵ P2، ۲ P3) را ارائه کرد. بدون انتشار فایل/تصاویر خصوصی، اصلاح UX-1/2: گرید متریک با ضخامت پیکسلی و گام قابل‌رسم/هشدار بزرگ‌نمایی؛ UX-3/8: تشخیص قیود قبل از ارسال و خطای HTTP مستقل از قطعی؛ UX-4: وضعیت واقعی archive؛ UX-5: Pan/Zoom در viewport پلان؛ UX-6/7: فرم واکنش‌گرا و انتخاب یکپارچه فایل؛ UX-9: شناسهٔ پایدار پروژه و چارچوب منبع به‌جای شناسه نمونه و لینک شواهد اتصال. شناسه boundary_artifact_id عمداً برای RECTANGLE تهی می‌ماند (قرارداد 1.0.0). آزمون‌های synthetic و actual browser روی [شاخه اصلاح](https://github.com/alirezamizbani/building-ai-studio/tree/fix/studio-laptop-ux-audit-01)؛ [CI شاخه](https://github.com/alirezamizbani/building-ai-studio/actions?query=branch%3Afix%2Fstudio-laptop-ux-audit-01). پذیرش مجدد فایل خصوصی روی لپ‌تاپ لازم است.
گام‌های بعدی مستقل: سنجش واحد واقعی بر مبنای طول معلوم، حل‌گر مرز نامنظم با قرارداد مصوب، بهبود هدف مساحت و تنوع با ارزیاب مستقل، ردیابی Coordinator/Repair و دستیار آنلاین محلی. هیچ‌یک به‌عنوان قابلیت اثبات‌شده در این مأموریت ادعا نمی‌شود؛ H25 ثابت و اجرا نشده.

## MFEB-RUNTIME-RECOVERY-01 / slice A — IN_REVIEW
Owners 02/03/05/08/10; C01/C03/C05/C09. Explicit follow-up to the user's PR67 laptop test; base `02d223e1c9433bedc62d332cf5cb2b540264c16b`, includes prior UX fixes, frozen MFEB untouched. Add COMPACT_SEARCH: variable building width/length in the independently witnessed admitted rectangle; all original area bounds, widths, access, entry and grid constraints stay intact. The four bounded spine families remain the representation, not a general graph or polygon solver. Full parcel ring is retained in source-frame DXF `PARCEL_SOURCE`; footprint containment is rechecked. Drafting layers show measured overall dimensions and indicative door swing only; no verified windows, furniture, regulatory or construction approval. UI defaults compact search for irregular admitted source and explains entry clearance instead of silently shifting access. Synthetic wide-site, source-frame metre/cm/mm, irregular source HTTP generation and readback tests are required; private archived brief tested locally only. No official H25 execution, no ML installation, no new dependencies. [Branch](https://github.com/alirezamizbani/building-ai-studio/tree/feature/mfeb-runtime-recovery-01) and [CI](https://github.com/alirezamizbani/building-ai-studio/actions?query=branch%3Afeature%2Fmfeb-runtime-recovery-01) remain IN_REVIEW pending exact-head CI and personal laptop test. Next slices: canonical native polygon and variable spatial program, real graph provider qualification, shared Coordinator/repair, independent quality and learning gates. No claim that all 150 families are implemented.

## MFEB-POLYGON-SIMPLE-01 — IN_REVIEW
Owners 02/03/05/08/10; dependent follow-up to PR #68 at `fa81ac765117447749c61e58878fbe208a065cee`, including prior UX fixes. [Branch](https://github.com/alirezamizbani/building-ai-studio/tree/feature/mfeb-polygon-simple-01) · [CI](https://github.com/alirezamizbani/building-ai-studio/actions?query=branch%3Afeature%2Fmfeb-polygon-simple-01). Promote independently reread raw parcel ring to server-bound polygon domain; CP-SAT searches footprint size and horizontal position using a containment table and a grid-aligned south-facing entrance (sloping south edges supported using an inset). Verifier reconstructs the complete parcel and checks footprint containment; export retains raw native coordinates. The bounding frame remains a compatibility representation, never parcel area. Ordinary supported rectangle/polygon uploads auto-admit after valid units, with one generate action; irregular parcels that cannot be promoted do not silently fall back in simple view; ambiguous CAD metadata requires explicit unit confirmation. Existing advanced diagnostics remain. Local private archived geometry and original program: three geometry/DXF/publication-verified plans, no DWG reread or private source committed. 93 targeted tests passed; browser execution unavailable locally (missing Chromium binary); CI pending. Remaining scope: orthogonal building/rooms, four bounded topology families, 4–30 m frames, parcels that first pass existing independent admission, south entrance strategy only, no setbacks/code approval, no trained ML, no H25 rerun. Future arbitrary footprints, other entrance sides, design quality, windows and multi-storey remain explicitly open.

## MFEB-LEARNED-CAD-01 — IN_REVIEW
Owners 02/03/08/10. Explicit dependent continuation of user's PR69 test, parent `7b16623ca863d517f48061bf7675fa39907659f9`. [PR #69](https://github.com/alirezamizbani/building-ai-studio/pull/69) · [CI](https://github.com/alirezamizbani/building-ai-studio/pull/69/checks). Preserve frozen MFEB architecture and public contracts; the isolated provider experiment is NOT an implemented general Coordinator or approval.
- Repair the actual mismatched display frames: transparent derived metric CAD SVG, common parcel-frame projection for room/partition/tool overlays and metric grid, source-overlay view first for bound simple runs; keep canonical export/replay artifacts unchanged.
- Reuse the published Text2Floorplan Flow Matching inference instead of implementing another floor-plan generator. Pin source revision and published weight SHA-256. Isolated local CPU environment and no LLM/API. Simple bound Studio invokes actual subprocess when configured, only verified source-bound geometry may publish; no silent old-engine fallback after model rejection. Default two bedrooms/one bathroom/one balcony, not a fully general program. Proposal generation is **text-conditioned**, then independently rigidly placed inside the exact parcel, not end-to-end boundary-conditioned synthesis or optimization of full utilization; south entry only, no setbacks.
- Independent vector gate recomputes geometric dimensions, room overlaps, walls/opening hosts, door connectivity, net areas, parcel containment; native source-frame editable DXF contains walls, windows, doors, railings, labels and indicative dimensions, with readback. Furniture explicitly NOT_GENERATED; code/daylight/final design quality UNVERIFIED. Learned path is concept-only, no native shared edits/Undo or persistence until separately verified.
- Local evidence: 95 targeted tests passed in the full selected run, plus a separate HTTP no-provider/CSRF test passed; Ruff, node syntax and 2 schema catalogs/17 models passed. An upstream **published example**, not live inference, was interpreted, rigidly placed on the private audit's confirmed polygon (conditional metre interpretation), and DXF readback succeeded: site 258.02 m², footprint 128.06 m², clear area 106.12 m². No private geometry, model file, or third-party weights committed. Browser, full CI, real CPU inference, exact DWG rerun, professional review, H25 and multi-storey remain unproven.
- [Provider research and acceptance plan](learned-provider-evaluation.md). No training/furniture generation claims. The selected model is not a substitute for the full brain; keep A/B/C comparison and independent evaluator gates.

### MFEB-LEARNED-CAD-01 — Windows runtime correction (2026-12-20, IN_REVIEW)
Owners 02/03/06/10; dependent follow-up to the user's real PR69 laptop test, parent `ee40be64eb66777dcd910397e985e1d408e4915d`. The user-provided stderr witnesses the first actual model invocation reached CLIP import, then PyTorch Inductor failed at `getpass.getuser()` with `OSError: No username set in the environment`. The restricted subprocess environment had omitted all four identity variables. Preserve these specific runtime variables, use a non-personal fallback identity if missing, and isolate the Inductor cache per job; never inherit arbitrary credentials or disable offline/confinement controls. Distinguish process/output/export errors from geometry rejection; failed runs cannot publish plans. A real subprocess regression simulates Windows without the Unix `pwd` module, verifies username/cache and credential exclusion, and tests nonzero exit vs geometry rejection. Two focused tests passed locally; new Windows CI explicitly runs this regression. [PR/CI](https://github.com/alirezamizbani/building-ai-studio/pull/69/checks). No weights, dependencies, public contracts, H25 or geometry changed. Real laptop inference must be repeated with existing downloaded assets (`-SkipSetup`); no success claimed before it.
- Focused Linux regression: 96 tests passed (including the two learned tests), locked sync, Ruff, both schema catalogs and JavaScript syntax succeeded. First Windows learned regression at `949c1bc0` failed in its synthetic subprocess; the cache location assertion now compares actual directory identity rather than spelling of the Windows path (which may differ by short-path aliases), and child stderr is included on failure to make the next run diagnosable. This is a validation correction, not proof of live inference. [First Windows run](https://github.com/alirezamizbani/building-ai-studio/actions/runs/50667530745).

### MFEB-RECOVERY-R01-R02 — request-driven learned comparison (2026-12-20, IN_REVIEW)
Owners 02/03/05/06/08/10. Explicit dependent repair on [PR #69](https://github.com/alirezamizbani/building-ai-studio/pull/69), parent `c0c3cba4b421a7ec4b1a19d84845358e6029f85d`; [exact-head CI](https://github.com/alirezamizbani/building-ai-studio/pull/69/checks). This is a vertical runtime correction, not completion of the R01–R10 programme or a new Coordinator. The signed-off MFEB design, public schema, deterministic legacy Brief, budgets, source/weight pin and H25 remain unchanged. Actual learned UI submits a bounded variable apartment programme (four documented upstream prompt conditions) and optional measured area targets/minima; the provider receives its supported prompt. All bounded attempts are compared instead of stopping at the first valid result. User-required minimum clear room areas are hard gates; target area, access and exterior-window proxies are explicitly reported and used for selection, not professional or regulatory quality grades. Source-bound, non-distorted geometry and direct exterior approach are verified; exact duplicates are removed; option files, ranking report and legacy best-option aliases are hash-checked. CAD previews and native files distinguish bedrooms and include only geometrically feasible indicative door-swing symbols. The simple UI exposes the programme in the sidebar and lets the user choose any accepted option.
- Local proof: locked extra-plan sync, Ruff, both schema catalogs (17 models), node syntax, 117 tests in the available local snapshot; five focused learned tests include an actual loopback six-sided DXF upload → controlled **authored-vector** subprocess → option selection and source-frame readback, duplicate rejection, programme propagation, minimum-area rejection and runtime failure. No private parcel, source CAD or model assets committed. Browser not executed (Chromium wrapper lacks binary); ordinary CI and actual laptop inference must confirm the new head. H25 not run.
- Live model weights already installed by the user can be reused with `-SkipSetup -Port 8770`. Compare old/new raw files and reports on the real parcel. **Deferred**: site-conditioned inference (current proposal model remains text-conditioned), model/data rights qualification for other providers, actual furniture, general MFEB Coordinator/Repair, code, multi-storey and full architectural acceptance. [Provider scope and test instructions](learned-provider-evaluation.md).

### STUDIO-UNIFIED-ACCEPTANCE-01 — IN_REVIEW — 2026-12-23
Owners 02/03/05/07/08/10. Explicit integration for the user's next laptop test, based on the exact [PR #69](https://github.com/alirezamizbani/building-ai-studio/pull/69) head `933efd7e9e6cdab13d9c2ca4a09a33765787f2e2` and the [PR #70](https://github.com/alirezamizbani/building-ai-studio/pull/70) reference retrieval changes at `6e159fa6d5b8e40ad2064efceabe2d50e8cbe37d`. Preserve the existing MFEB master, Foundation contracts and baseline modes. New explicit simple-view engine choice; geometry, checked learned inference, and local ResPlan retrieval are distinct paths. Reference mode on a witnessed polygon uses the same full-parcel footprint constraint, source-frame export, independent publication and retrieval provenance. Missing index disables that UI choice and rejects direct submissions. The Foundation regression on #69 was three missing optional planner dependencies; the learned tests now declare them and still run with the plan extra.
- Acceptance: baseline/extra-plan CI, measured source CAD grid and geometry, real API/no-index rejection, authored ResPlan fixture on a sloping polygon with source-XY DXF readback, provenance and family ranking. [Review branch](https://github.com/alirezamizbani/building-ai-studio/tree/integration/studio-acceptance-20261223) / [CI](https://github.com/alirezamizbani/building-ai-studio/actions?query=branch%3Aintegration%2Fstudio-acceptance-20261223). Local execution of the installed Python was denied by sandbox permissions, so no local Python or browser test pass is claimed for this integration. Actual learned inference, full data installation and laptop acceptance are separate gates.
- Test procedure: preserve local checkout and model assets; fetch the explicit review branch and run `scripts/start-learned-studio.ps1 -SkipSetup -Port 8771` from the checkout. For optional ResPlan data, follow [trusted, pinned offline installer instructions](resplan-integration.md), then reload. No default automatic download/unpickle. No private drawings, models or indexes committed. No native polygon-conditioned neural generation, unrestricted topology search, furnished CAD, multi-storey or regulatory approval claimed; H25 unchanged.
