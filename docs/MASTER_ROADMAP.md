# نقشهٔ جامع Building AI Studio

مرجع مرکزی دامنهٔ محصول، مرزهای معماری، وابستگی‌ها و شواهد تحویل. وضعیت این نسخه از فایل‌های `main` در کامیت `44d1e76` و سوابق PR و Actions همان مخزن به‌دست آمده است. آخرین خط پایهٔ تأییدشده شامل کنترل دو کاتالوگ Schema برای ۱۷ مدل، Ruff موفق و **۴۰۰ آزمون موفق** است. [کامیت مبنا](https://github.com/alirezamizbani/building-ai-studio/commit/44d1e763642ce8377c9eb03d24bb03598a289426) · [CI روی main](https://github.com/alirezamizbani/building-ai-studio/actions/runs/43310459035)

## دامنه و جهت وابستگی

محصول هدف، جریان بارگذاری نقشهٔ واقعی تا مشاهده، تحلیل، پیشنهاد چند طرح، تولید فایل قابل استفاده و راستی‌آزمایی مستقل با بازبینی مهندس مسئول است. ده بخش زیر در معماری Modular Monolith حفظ می‌شوند. بخش ۰۱ قرارداد مشترک را فراهم می‌کند. بخش ۰۲ فایل و اجرای Job را مدیریت می‌کند، بخش ۰۴ دادهٔ نقشه را استخراج می‌کند و بخش ۰۵ مدل مرجع را نگه می‌دارد. UI بخش ۰۳ از رابط‌های منتشرشده استفاده می‌کند. هستهٔ بخش ۰۶ از حوزهٔ ساختمان مستقل است و بخش ۱۰ شواهد را مستقل از تولیدکننده ارزیابی می‌کند. توسعهٔ موازی پس از مشخص‌شدن قرارداد و وابستگی مجاز است. [مرزهای معماری](architecture-boundaries.md)

## 01. Foundation & Engineering Contracts

- **هدف و خروجی:** قرارداد نسخه‌دار، قابل نصب و قابل آزمون برای همهٔ بخش‌ها.
- **زیرمأموریت‌ها و وضعیت:** 01.1 تا 01.10 ادغام شده‌اند. هویت، UTC، Decimal و SI، هندسهٔ پایه، پروژه، عناصر، روابط، Job، ایجنت، Artifact و شواهد به‌همراه دو کاتالوگ نسخهٔ 1.0.0 در `main` موجودند.
- **وابستگی:** پایهٔ بخش‌های 02 تا 10.
- **پذیرش:** نصب از lock، آزمون قرارداد و JSON، تولید قطعی Schema، Ruff و CI سبز روی main.
- **باقی‌مانده:** مهاجرت نسخه‌های بعدی P01-1 و اجرای قیود تخصصی در بخش‌های مالک. [قرارداد انتشار Foundation](foundation-release-contract.md)

## 02. Cloud Infrastructure & Security

- **هدف و خروجی:** دریافت و نگهداری مجاز فایل واقعی، اجرای Job با سهمیه و ارائهٔ Artifact قابل دانلود.
- **زیرمأموریت‌ها و وضعیت:** 02.1 اجرای مصنوعی و 02.2 پذیرش Fixture ثابت DXF ادغام شده‌اند. 02.3 پذیرش DXF محلی را تحویل داده است. P02-1 و P02-2 برنامه‌ریزی شده‌اند.
- **وابستگی:** 01.7 و 01.8 برای Job و منشأ، و رابط ورودی برای 03 و 04.
- **پذیرش:** دریافت نمونهٔ واقعی مجاز و رد فایل نامعتبر یا دسترسی نامجاز، ثبت اندازه و هش، اجرای Job و دانلود خروجی با شاهد قابل بررسی.
- **باقی‌مانده:** بارگذاری دلخواه، احراز هویت، جداسازی پروژه، ذخیرهٔ پایدار، سهمیه و مدیریت خطا. [Cloud Smoke](cloud-smoke.md) · [پذیرش آزمایشی DXF](dxf-input.md)

## 03. Web Engineering Studio

- **هدف و خروجی:** فضای کار وب برای بارگذاری، مشاهدهٔ DXF/DWG واقعی، گفت‌وگو دربارهٔ نقشه و دانلود خروجی.
- **زیرمأموریت‌ها و وضعیت:** P03-1 رابط فایل و نمایش، P03-2 گفت‌وگو و بازبینی. پیاده‌سازی قابل پذیرش در `main` ثبت نشده است.
- **وابستگی:** 01 برای قرارداد، 02 برای فایل و Job، 04 برای نمایش و داده، 10 برای وضعیت راستی‌آزمایی.
- **پذیرش:** اجرای سرتاسری روی نمونهٔ مجاز از بارگذاری تا نمایش، پرسش مستند و دانلود، همراه با آزمون دسترسی و خطا.
- **باقی‌مانده:** رابط کاربر، نمایش شواهد و بازخورد در محیط وب.

## 04. Drawing Intelligence Engine

- **هدف و خروجی:** خواندن DXF/DWG واقعی و استخراج ابعاد، مساحت، دهانه‌ها و هندسه؛ تشخیص معنایی دیوار، در، ستون، تیر، آسانسور و فضا؛ ثبت ناسازگاری معماری و سازه و پاسخ مستند به پرسش مهندس.
- **زیرمأموریت‌ها و وضعیت:** 04.1 تحلیل LINE از Fixture ثابت را در main تحویل داده است. P04-1 تا P04-4 خواندن، اندازه‌گیری، معنا و پاسخ را پوشش می‌دهند. کنترل Fixture بخش 02 فقط نوع بیرونی و هش را بررسی می‌کند.
- **وابستگی:** 01.3، 01.5 و مسیر دریافت 02؛ همکاری با مدل 05 و کنترل مستقل 10 برای تعارض و پاسخ.
- **پذیرش:** نمونه‌های واقعی مجاز با اندازه‌ها و عناصر مرجع، مقایسه در تلرانس مصوب، شناسایی تعارض نمونه و پاسخ با ارجاع به منبع.
- **باقی‌مانده:** خواننده و سازگاری DWG، توپولوژی، استخراج و تشخیص، ثبت عدم‌قطعیت.

## 05. Canonical Building Model

- **هدف و خروجی:** مدل مرجع ساختمان با شناسهٔ پایدار، روابط، دستگاه مختصات و منشأ قابل ردیابی.
- **زیرمأموریت‌ها و وضعیت:** P05-1 مدل و گراف، P05-2 چرخهٔ عمر، تبدیل دستگاه و یکپارچگی. قرارداد عناصر و هندسه در 01 موجود است؛ مدل اجرایی در `main` ثبت نشده است.
- **وابستگی:** 01 برای داده و 04 برای استخراج؛ منبع داده برای 08، 09 و 10.
- **پذیرش:** حفظ شناسه در ویرایش، ردیابی عنصر تا فایل و نسخهٔ ورودی، آزمون ارجاع یتیم، دستگاه مختصات و رفت‌وبرگشت داده.
- **باقی‌مانده:** گراف، توپولوژی، نسخه‌بندی موجودیت، مرز زمین نامنظم و ارجاع‌های واقعی.

## 06. Multi-Agent Runtime

- **هدف و خروجی:** Coordinator، نقش‌های توسعه‌پذیر و هستهٔ عمومی مستقل از ساختمان، با مدل‌های محلی و سرویس‌های AI قابل تعویض.
- **زیرمأموریت‌ها و وضعیت:** P06-1 زمان‌اجرا و P06-2 آداپتورها و نقش‌های تخصصی. 01.7 فقط قرارداد Job و ایجنت را دارد.
- **وابستگی:** 01.7 تا 01.9، اجرای Job در 02 و دادهٔ بخش‌های 04 و 05 برای نقش‌های مهندسی.
- **پذیرش:** اجرای هماهنگ کار چندمرحله‌ای با محدودیت واقعی بودجه و retry، تعویض ارائه‌دهنده و آزمون هسته با وظیفه‌ای خارج از ساختمان.
- **باقی‌مانده:** زمان‌بندی، ذخیرهٔ وضعیت، اجرای سقف مصرف، ارائه‌دهندهٔ محلی و اتصال سرویس مجاز.

## 07. Research & Self-Learning Engine

- **هدف و خروجی:** ثبت بازخورد، آزمایش و مسیر یادگیری کنترل‌شده و قابل بازتولید.
- **زیرمأموریت‌ها و وضعیت:** P07-1 ثبت داده و آزمایش، P07-2 ارزیابی و انتشار کنترل‌شده. اجرای قابل پذیرش در `main` ثبت نشده است.
- **وابستگی:** منشأ در 01.8، تجربهٔ وب 03، رخداد اجرای 06 و ارزیابی مستقل 10.
- **پذیرش:** اجرای دوبارهٔ آزمایش با نسخهٔ داده و خط پایهٔ مشخص، ثبت نتیجه و تصمیم تأیید یا رد تغییر، و امکان بازگشت.
- **باقی‌مانده:** چرخهٔ بازخورد، سیاست داده، مجموعهٔ ارزیابی و ثبت تصمیم انتشار.

## 08. CAD/BIM Generative Design Factory

- **هدف و خروجی:** چند طرح جایگزین معماری و سازه و فایل‌های واقعی DXF، DWG و BIM در IFC، با مسیر RVT از افزونهٔ Revit.
- **زیرمأموریت‌ها و وضعیت:** P08-1 طراحی گزینه‌ها و P08-2 صادرات برنامه‌ریزی شده‌اند. P08-3 به دسترسی مجاز Revit موکول است. موتور تولید در `main` ثبت نشده است.
- **وابستگی:** 05 برای مدل، 06 برای هماهنگی، 09 برای گزینه‌های سازه و 10 برای کنترل مستقل.
- **پذیرش:** تولید و مقایسهٔ گزینه‌ها، بازخوانی DXF/DWG و IFC در ابزار سازگار و سنجش هندسه و دادهٔ BIM؛ برای RVT، ساخت و بازکردن فایل واقعی با افزونه در Revit مجاز.
- **باقی‌مانده:** موتور تولید، آداپتورهای خروجی و افزونهٔ RVT.

## 09. Structural Engineering Engine

- **هدف و خروجی:** تحلیل و طراحی سازه با حل‌گر معتبر، گزارش محاسبات، پشتیبانی مقررات ایران و کاربری‌های گوناگون از جمله صنعتی و بیمارستانی؛ اتصال ETABS در صورت دسترسی مجاز.
- **زیرمأموریت‌ها و وضعیت:** P09-1 حل‌گر و طراحی، P09-2 مقررات و کاربری‌ها، P09-3 اتصال مشروط ETABS. اجرای سازه‌ای در `main` ثبت نشده است.
- **وابستگی:** واحدها و مراجع مقرراتی 01، مدل 05 و کنترل مستقل 10.
- **پذیرش:** مقایسه با نمونهٔ معیار و گزارش بازتولیدپذیر، ثبت ویرایش مقررات، آزمون کاربری‌ها و مقایسهٔ تبادل ETABS در محیط مجاز.
- **باقی‌مانده:** مدل تحلیلی، بارگذاری، طراحی، دادهٔ خاک حسب نیاز، پیاده‌سازی مقررات و اتصال مجاز.

## 10. Independent Verification & QA

- **هدف و خروجی:** کنترل مستقل هندسه، سازگاری معماری و سازه و نتایج محاسباتی، همراه با شواهد نسخه‌دار، مستندات محاسبات و بازبینی مهندس مسئول.
- **زیرمأموریت‌ها و وضعیت:** P10-1 کنترل مستقل و P10-2 پروندهٔ بازبینی. 01.9 ساختار نتیجه و شاهد را دارد.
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
| 04.8 | 04 | تطبیق محدوده‌های معرفی‌شده به‌عنوان ستون | `IN_REVIEW` | 04.2، 02.3 | [PR #24](https://github.com/alirezamizbani/building-ai-studio/pull/24) | [Foundation و DXF Column Crosscheck](https://github.com/alirezamizbani/building-ai-studio/pull/24/checks) | [گزارش تطبیق معماری و سازه](drawing-intelligence/column-crosscheck.md) | کنترل تیر، دیوار، بازشو، آسانسور و بررسی مستقل |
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
| SPIKE-HYWE-01 | 08 / 05 / 10 | اثبات اتصال headless موتور HYWE به Python | `IN_REVIEW` | 01.3، مرزهای معماری، HYWE pinned و .NET 10؛ مستقل از PRهای باز 12/25/26 | [#27](https://github.com/alirezamizbani/building-ai-studio/pull/27) | [HYWE PASS](https://github.com/alirezamizbani/building-ai-studio/actions/runs/43837940108)، [Foundation 544](https://github.com/alirezamizbani/building-ai-studio/actions/runs/43837940141) | [گزارش و JSON واقعی](../spikes/hywe/README.md): PASS اتصال، LIMITED هندسه؛ 4 فضا/79 سلول و 7 فضا/118 سلول؛ تکرار قطعی | پذیرش توپولوژی، مرز، اندازهٔ فضاها و ارتباط عمودی پیش از Adapter تولید؛ قرارداد عمومی بدون تغییر |
| SPIKE-HYWE-02 | 08 / 05 / 10 | ریشه‌یابی و ارزیابی هندسهٔ HYWE برای پلان معماری | `IN_REVIEW` | SPIKE-HYWE-01؛ شاخهٔ PR #27 در کامیت 2954647؛ HYWE pinned | [#28، پایهٔ #27](https://github.com/alirezamizbani/building-ai-studio/pull/28) | [Geometry 40](https://github.com/alirezamizbani/building-ai-studio/actions/runs/43843481296)، [Foundation 544](https://github.com/alirezamizbani/building-ai-studio/actions/runs/43843481284) | [مقایسه، JSON واقعی و SVG](../spikes/hywe_geometry/README.md): UNSUITABLE به‌عنوان موتور مستقل پلان؛ اصلاح بدون افزودن مساحت به‌علت تماس نقطه‌ای رد شد | موتور مکمل تخصیص و توپولوژی، واحدگذاری مصوب، دیوار/در/پله و گردش عمودی؛ قرارداد عمومی بدون تغییر |
| P08-1 | 08 | طرح‌های جایگزین معماری و سازه | `PLANNED` | P05-1، P06-1، P09-1 | — | — | — | چند گزینهٔ متمایز، قیود و دلیل مقایسهٔ قابل مشاهده |
| P08-2 | 08 | خروجی واقعی DXF/DWG/IFC | `PLANNED` | P08-1، P05-1 | — | — | — | بازخوانی فایل‌ها، آزمون هندسه و دادهٔ BIM؛ تأیید ابزار مجاز DWG |
| P08-3 | 08 | خروجی واقعی RVT از افزونهٔ Revit | `DEFERRED` | P08-2، دسترسی و مجوز Revit | — | — | — | نمونهٔ افزونه و بازکردن پروژهٔ تولیدشده در Revit مجاز |
| P09-1 | 09 | مدل تحلیلی، حل‌گر و طراحی سازه | `PLANNED` | 01.3، P05-1 | — | — | — | نمونهٔ معیار، گزارش محاسبات و مقایسهٔ مستقل نتایج |
| P09-2 | 09 | مقررات ایران و کاربری‌ها | `PLANNED` | P09-1، 01.4 | — | — | — | مراجع نسخه‌دار، آزمون صنعتی و بیمارستانی، و دادهٔ خاک در صورت نیاز |
| P09-3 | 09 | اتصال ETABS | `DEFERRED` | P09-1، دسترسی و مجوز ETABS | — | — | — | ورود و خروج مدل در محیط مجاز و تطبیق نتیجه با نمونهٔ معیار |
| P10-1 | 10 | کنترل مستقل و شواهد قابل بازتولید | `PLANNED` | 01.8، 01.9، P05-1 | — | — | — | کنترل توپولوژی، داده و محاسبه با ورودی، نسخه و شاهد |
| P10-2 | 10 | بازبینی مهندس مسئول | `PLANNED` | P10-1، P03-1 | — | — | — | پروندهٔ بازبینی، مستندات محاسباتی و ثبت تصمیم مهندس |
| P-GOV-1 | سراسری | Mission Gate، کنترل ماشینی مأموریت و قالب PR | `PLANNED` | نقشهٔ جامع و تصمیم مجزا دربارهٔ سیاست ادغام | [پیشنهاد #12](https://github.com/alirezamizbani/building-ai-studio/pull/12) | — | — | بازبینی امنیت گیت، تعریف معیارهای کنترل و افزودن قالب PR در مأموریت مستقل |

## اختلاف‌های ثبت‌شده و نحوهٔ نگهداری

- README هنوز محدوده را به زبان 01.1 توصیف می‌کند. فایل‌های ادغام‌شده و CI اکنون Foundation کامل و دو اجرای آزمایشی بخش 02 را نشان می‌دهند. [README](../README.md) · [CI مبنا](https://github.com/alirezamizbani/building-ai-studio/actions/runs/43310459035)
- سند مرزهای معماری JSON Schema را به‌صورت قابلیت آینده و سند پروژه و زمین 01.6 را به‌صورت مدل ساختمان توصیف می‌کند. کاتالوگ‌ها در 01.10 منتشر شدند و 01.6 قرارداد عنصر و رابطه را تحویل داد. مدل مرجع اجرایی در بخش 05 باقی است. [سند انتشار](foundation-release-contract.md) · [PR قرارداد عنصر و رابطه](https://github.com/alirezamizbani/building-ai-studio/pull/5)
- سند Cloud Smoke امکان آزمون اجرای دستی را به آینده ارجاع می‌دهد. اجرای دستی روی main پس از ادغام PR شمارهٔ ۱۰ تأیید شده است. [اجرای دستی](https://github.com/alirezamizbani/building-ai-studio/actions/runs/43305140676)
- پیشنهاد موازی GOV-01 در PR شمارهٔ ۱۲ باز است، در AGENTS.md هم‌پوشانی دارد و دامنهٔ وسیع‌تری شامل Workflow و گیت اجرایی پیشنهاد می‌کند. دفتر آن 02.2 را باز ثبت کرده است، در حالی که PR شمارهٔ ۱۱ اکنون ادغام شده است. [PR موازی](https://github.com/alirezamizbani/building-ai-studio/pull/12) · [PR ادغام‌شدهٔ 02.2](https://github.com/alirezamizbani/building-ai-studio/pull/11)

برای هر مأموریت، شناسه، وضعیت، وابستگی، PR، CI و خروجی را با شواهد همان تغییر ثبت کنید. جابه‌جایی ترتیب باید وابستگی و کار عقب‌افتاده را در جدول روشن کند. تغییر دامنه به تصمیم مستند نیاز دارد.

## شاهد مأموریت SPIKE-HYWE-01 (2026-11-16)

GitHub در این بررسی تأیید کرد main همچنان `3416e184ae78a61c2fd5cc4a89161998b9dd6943` است؛ [آخرین Foundation CI روی main](https://github.com/alirezamizbani/building-ai-studio/actions/runs/43412346044) شامل ۵۳۸ آزمون موفق، Ruff و دو کاتالوگ Schema برای ۱۷ مدل است. معرفی تاریخی ۴۰۰ آزمون در بالای سند به این خط پایهٔ جدید اشاره نمی‌کند. PRهای ۱۲، ۲۵ و ۲۶ باز مانده‌اند و ادغام نشده‌اند.

SPIKE-HYWE-01 صرفاً اثبات اتصال واقعی بخش 08 است؛ نتیجهٔ PASS برای پل Python/JSON/.NET/Hywe.Core و محدودیت هندسه با شواهد خام ثبت شده است. وضعیت مأموریت تا بازبینی و تصمیم ادغام `IN_REVIEW` می‌ماند؛ P08-1 یا هیچ بخش دیگری DONE نشده است. مراکز سلول‌ها با مرز صریح داخل زمین و خارج حیاط هستند، ولی بعضی پیرامون‌ها از مرز بیرون می‌روند و تخصیص بعضی فضاها ناقص است. ارتباط چندترازی فقط لنگر ورودی است، نه پله یا گردش تأییدشده. [گزارش، فرمان‌ها، منابع و شواهد](../spikes/hywe/README.md).

شاهد CI همین پیاده‌سازی در کامیت `a1bcb514`: [HYWE headless PASS](https://github.com/alirezamizbani/building-ai-studio/actions/runs/43837940108)، [Artifact ورودی/خروجی و stdout/stderr](https://github.com/alirezamizbani/building-ai-studio/actions/runs/43837940108/artifacts/14211891694)، [Foundation، ۵۴۴ آزمون موفق شامل ۵۳۸ قبلی و ۶ جدید، Ruff و Schema](https://github.com/alirezamizbani/building-ai-studio/actions/runs/43837940141). خروجی stdout هر دو سناریو بین محیط محلی و Actions نیز SHA-256 یکسان دارد. مصرف اندازه‌گیری‌شدهٔ Build/Run در CI: 25.513 ثانیه و حداکثر RSS فرزند 146040 KiB؛ سقف Job هشت دقیقه است. [PR مستقل #27](https://github.com/alirezamizbani/building-ai-studio/pull/27) برای بازبینی باز است و خودکار ادغام نمی‌شود.

## شاهد مأموریت SPIKE-HYWE-02

این مأموریت روی شاخهٔ جداگانهٔ `spike/hywe-plan-geometry`، وابسته به شاخهٔ PR #27 و بدون ادغام آن انجام شد. تصمیم برای نسخهٔ pinned به‌عنوان موتور مستقل تولید پلان **UNSUITABLE** است؛ موفقیت اتصال مأموریت قبلی تغییری نکرده است. اصلاح سخت‌گیرانهٔ سطح واقعی SVG تنها مساحت حذف می‌کند، ولی اتصال‌های اعلام‌شدهٔ Core که صرفاً نقطه‌اند به مرز مشترک با طول مثبت تبدیل نمی‌شوند؛ بنابراین نمونهٔ اصلاح رد شده است. مدل تشخیصی جایگزین مبتنی بر سلول‌ها همجواری را حفظ می‌کند، اما با سطح رسم‌شده برابر نیست و به‌عنوان اصلاح یا پلان پذیرفته نشده است. [شواهد خام، مقایسهٔ قبل/بعد، JSON و SVG، آزمون‌ها و پیشنهاد موتور مکمل](../spikes/hywe_geometry/README.md). ساختار ده‌بخشی، شناسه‌های قبلی، قراردادهای عمومی و هستهٔ اصلی تغییر نکرده‌اند؛ P08-1 یا هیچ مأموریت دیگری DONE نشده است.

شواهد اجرای همین پیاده‌سازی در کامیت `42b6ce8`: [GitHub Actions هندسه، ۴۰ آزمون موفق](https://github.com/alirezamizbani/building-ai-studio/actions/runs/43843481296) و [Artifact شامل JSON، SVG، stdout/stderr و JUnit](https://github.com/alirezamizbani/building-ai-studio/actions/runs/43843481296/artifacts/14214610841)؛ [Foundation، ۵۴۴ آزمون موفق، Ruff و Schema](https://github.com/alirezamizbani/building-ai-studio/actions/runs/43843481284). موفقیت آزمون هندسه به معنای تأیید رد اصلاحِ قطع‌کنندهٔ اتصال و صحت ممیزی است، نه موفقیت پلان. Artifact دانلود شد و خروجی بومی، هر دو JSON هندسه و SVG برای هر دو سناریو با اجرای محلی بایت‌به‌بایت یکسان بودند. ارزیابی CI: 17.559 ثانیه، حداکثر RSS فرزند 145652 KiB؛ زمان کامل Workflow حدود ۳۸ ثانیه. [PR #28](https://github.com/alirezamizbani/building-ai-studio/pull/28) روی `spike/hywe-headless-bridge` باز است؛ هیچ ادغامی انجام نشده است.
