# دفتر منابع تحقیق

تاریخ بررسی همهٔ ردیف‌ها **۲۰۲۶-۱۱-۱۲** است. VERIFIED در منابع فنی یعنی نسخه یا دامنهٔ مورد استناد در منبع ناشر دیده شد. این وضعیت به معنی انتخاب ضابطه برای پروژه نیست.

| منبع | نسخه و وضعیت | کاربرد و حد استفاده |
|---|---|---|
| [ezdxf موجودیت‌ها](https://ezdxf.readthedocs.io/en/stable/dxfentities/index.html) و [تفکیک مرکب‌ها](https://ezdxf.readthedocs.io/en/stable/disassemble.html) | 1.4.5، VERIFIED | استخراج و تفکیک؛ موجودیت مجازی و تقریب منحنی منشأ و محدودیت دارند |
| [ezdxf Path](https://ezdxf.readthedocs.io/en/stable/path.html) و [Layout](https://ezdxf.readthedocs.io/en/stable/layouts/layouts.html) | 1.4.5، VERIFIED | تبدیل هندسه و فضای ترسیم؛ مقیاس و معنای رشته از زمینهٔ پروژه می‌آیند |
| [Shapely Manual](https://shapely.readthedocs.io/en/stable/manual.html) | 2.1.2، VERIFIED | توپولوژی مسطح؛ Z در تحلیل دخیل نیست، جایگزین موتور برخورد سه‌بعدی نمی‌شود |
| [IFC](https://www.buildingsmart.org/standards/bsi-standards/industry-foundation-classes/) و [IFC 4.3](https://standards.buildingsmart.org/IFC/RELEASE/IFC4_3/) | 4.3.2.0، VERIFIED | مدل تبادل و روابط؛ نگاشت DXF به IFC و تعیین ویژگی تخصصی به شاهد نیاز دارند |
| [اجزای IFC](https://standards.buildingsmart.org/IFC/RELEASE/IFC4_3/HTML/ifcsharedbldgelements/content.html) و [مدار و Property Set](https://standards.buildingsmart.org/IFC/RELEASE/IFC4_3/HTML/lexical/IfcDistributionCircuit.htm) | 4.3.2.0، VERIFIED | اجزا، شبکه‌ها، مدارها و خصوصیات؛ وجود ویژگی به معنی صحت آن نیست |
| [IDS](https://www.buildingsmart.org/standards/bsi-standards/information-delivery-specification-ids/) و [انتشار رسمی](https://github.com/buildingSMART/IDS/releases/tag/v1.0.0) | 1.0.0، VERIFIED | بیان و کنترل الزامات اطلاعاتی IFC؛ جایگزین کنترل هندسی یا ایمنی نیست |
| [bSDD OpenAPI](https://github.com/buildingSMART/bSDD/blob/master/Documentation/bSDD%20OpenAPI.yaml) | قرارداد ClassSearch v1 و Classification v4، VERIFIED؛ دیکشنری پروژه UNVERIFIED | طبقه‌بندی با URI و نسخهٔ دیکشنری؛ انتخاب دیکشنری، مجوز و نگاشت پروژه لازم است |

## دفتر مقررات و مراجع تخصصی

صفحهٔ ناشر [دفتر مقررات ملی و کنترل ساختمان](https://inbr.ir/) بررسی شد. [فهرست رسمی مباحث](https://inbr.ir/?page_id=5825) در این بررسی قابل بازیابی نبود. شماره‌ها و دامنه‌های زیر برای پیگیری‌اند. ویرایش لازم‌الاجرا، اصلاحیه، تاریخ ابلاغ و حوزهٔ کاربرد پروژه باید پیش از محاسبه از مرجع ذی‌صلاح تأیید شوند. هیچ مقدار عددی از نسخهٔ تأییدنشده استخراج نشده است.

| شناسه | دامنهٔ پیگیری | ویرایش انتشار | وضعیت ویرایش قابل اعمال | URL |
|---|---|---|---|---|
| IR-03 | حفاظت در مقابل حریق | UNVERIFIED | UNVERIFIED | [ناشر](https://inbr.ir/?page_id=5825) |
| IR-04 | الزامات عمومی ساختمان | UNVERIFIED | UNVERIFIED | [ناشر](https://inbr.ir/?page_id=5825) |
| IR-06 | بارهای وارد بر ساختمان | UNVERIFIED | UNVERIFIED | [ناشر](https://inbr.ir/?page_id=5825) |
| IR-07 | ژئوتکنیک و مهندسی پی | UNVERIFIED | UNVERIFIED | [ناشر](https://inbr.ir/?page_id=5825) |
| IR-09 | ساختمان‌های بتن‌آرمه | UNVERIFIED | UNVERIFIED | [ناشر](https://inbr.ir/?page_id=5825) |
| IR-10 | ساختمان‌های فولادی | UNVERIFIED | UNVERIFIED | [ناشر](https://inbr.ir/?page_id=5825) |
| IR-13 | تأسیسات برقی | UNVERIFIED | UNVERIFIED | [ناشر](https://inbr.ir/?page_id=5825) |
| IR-14 | تأسیسات مکانیکی | UNVERIFIED | UNVERIFIED | [ناشر](https://inbr.ir/?page_id=5825) |
| IR-15 | آسانسورها و پلکان برقی | UNVERIFIED | UNVERIFIED | [ناشر](https://inbr.ir/?page_id=5825) |
| IR-16 | تأسیسات بهداشتی | UNVERIFIED | UNVERIFIED | [ناشر](https://inbr.ir/?page_id=5825) |
| IR-17 | لوله‌کشی گاز طبیعی | UNVERIFIED | UNVERIFIED | [ناشر](https://inbr.ir/?page_id=5825) |
| IR-19 | انرژی ساختمان | UNVERIFIED | UNVERIFIED | [ناشر](https://inbr.ir/?page_id=5825) |
| NFPA-13 | طراحی، نصب و آزمون اسپرینکلر | 2025 | UNVERIFIED | [ناشر](https://www.nfpa.org/product/nfpa-13-standard-for-the-installation-of-sprinkler-systems/p0013code) |
| ASHRAE-62.1 | تهویه و کیفیت هوای داخل در دامنهٔ استاندارد | 2025 | UNVERIFIED | [ناشر](https://www.ashrae.org/technical-resources/bookstore/standards-62-1-62-2) |

NFPA 13 و ASHRAE 62.1 در این طرح مراجع تخصصی مقایسه‌ای هستند. پذیرش آن‌ها در پروژه، دامنهٔ کاربری و دسترسی به متن و اصلاحیهٔ مصوب جداگانه بررسی می‌شود. راهنمای تجهیزات، منحنی عملکرد، گزارش ژئوتکنیک، دادهٔ بار و آزمون راه‌اندازی نیز ورودی پروژه‌اند و تا دریافت نسخهٔ معتبر `UNVERIFIED` می‌مانند.
