# نقشهٔ جامع Building AI Studio

این سند مرجع رسمی نقشه راه ده‌بخشی است. **خط مبنای تأییدشده روی main: ۵۳۸ آزمون Python، Ruff و دو کاتالوگ Schema برای ۱۷ مدل**؛ [PR #24 ادغام‌شده](https://github.com/alirezamizbani/building-ai-studio/pull/24) و [CI روی main](https://github.com/alirezamizbani/building-ai-studio/actions/runs/43412346044). [PR #25](https://github.com/alirezamizbani/building-ai-studio/pull/25) باز و در انتظار پذیرش کاربر است؛ [ساخت Windows و آزمون Chrome](https://github.com/alirezamizbani/building-ai-studio/actions/runs/43419377618) و [Foundation روی PR](https://github.com/alirezamizbani/building-ai-studio/actions/runs/43419377667) موفق‌اند اما کاربر ایرادات عملی گزارش کرده است. [خط مبنای قدیمی ۴۰۰ آزمون](https://github.com/alirezamizbani/building-ai-studio/actions/runs/43310459035) سابقه است.

## دامنه و جهت وابستگی

محصول هدف، جریان بارگذاری نقشهٔ واقعی تا مشاهده، تحلیل، پیشنهاد چند طرح، تولید فایل قابل استفاده و راستی‌آزمایی مستقل با بازبینی مهندس مسئول است. ده بخش زیر در معماری Modular Monolith حفظ می‌شوند. بخش ۰۱ قرارداد مشترک را فراهم می‌کند. بخش ۰۲ فایل و اجرای Job را مدیریت می‌کند، بخش ۰۴ دادهٔ نقشه را استخراج می‌کند و بخش ۰۵ مدل مرجع را نگه می‌دارد. UI بخش ۰۳ از رابط‌های منتشرشده استفاده می‌کند. هستهٔ بخش ۰۶ از حوزهٔ ساختمان مستقل است و بخش ۱۰ شواهد را مستقل از تولیدکننده ارزیابی می‌کند. توسعهٔ موازی پس از مشخص‌شدن قرارداد و وابستگی مجاز است. [مرزهای معماری](architecture-boundaries.md)


## چشم‌انداز 2026-11-13 — اتصال‌محور، کم‌کد و دستیار ابزارمحور

**قانون یک چت:** تنها **یک Unified AI Chat و یک Coordinator/Core Brain مشترک** در Studio وجود دارد؛ دکمه‌های Revit 2024، ETABS، SAFE و AutoCAD فقط ابزار/نرم‌افزار فعال را عوض می‌کنند، نه مغز یا تاریخچه مکالمه را. متخصص‌های AI آمادهٔ نرم‌افزارها به‌عنوان `Tool/Agent Plugin` تحت کنترل دستیار مرکزی عمل می‌کنند. حافظه، زمینه پروژه، نسخه اسناد، ردگیری، مجوزها و گزارش‌ها مشترک‌اند؛ اتصال واقعی و اجرای عمل در نرم‌افزار مقصد باید مستقلاً آزموده شوند. [قرارداد تجربه واحد](PRODUCT_VISION_INTEGRATION_FIRST.md#اصل-غیرقابلحذف-یک-هوش-مصنوعی-و-یک-چت-مشترک-برای-تمام-نرمافزارها).

**تعریف محصول غیرقابل حذف:** [چشم‌انداز رسمی Universal Engineering Desktop + App Launcher + AI Core](PRODUCT_VISION_INTEGRATION_FIRST.md). محصول فقط Drag & Drop یا Viewer نیست: یک **Software Dock** با دکمه‌های Revit 2024، ETABS، SAFE، AutoCAD و سایر برنامه‌های دارای Connector است؛ دستیار مرکزی داخل همان UI با اجازه کاربر، برنامه‌های نصب‌شده را از طریق Desktop Local Bridge باز/فعال می‌کند، روی مدل/نقشه واقعی به کمک ابزارهای تخصصی کار می‌کند و نتیجه را در نرم‌افزار مقصد قابل مشاهده و راستی‌آزمایی می‌سازد. هسته مشترک تحلیل و طراحی، منطق، قراردادها، ایجنت‌ها و شواهد را هماهنگ می‌کند؛ Calculator/Solver/CAD/BIM آماده به‌جای بازنویسی استفاده می‌شود. **ابزارها و AIهای قوی آماده و رایگان/متن‌باز در اولویت هستند؛ وجود AI آماده رایگان با پوشش کامل Revit یا اتصال عملی به ETABS/SAFE/AutoCAD بدون آزمایش ادعا نمی‌شود.**


**هدف:** یک استودیوی مهندسی چندمنظوره با رابط واحد که به ابزارهای نقشه، BIM، تحلیل، اسناد، خدمات و ایجنت‌ها از طریق Connectorهای نصب و مجاز **قابل اتصال** باشد. توانایی نزدیک به دستیار عمومی پیشرفته هدف است نه برابری تضمین‌شده با ChatGPT یا مجوز استفاده از تمام سرویس‌ها.

**اصل Build vs Buy:** به ترتیب Reuse → Configure → Thin Adapter (API/SDK/MCP) → Custom Build. پیش از توسعه هر جزء، نسخه/مجوز، هزینه، آزمون، امنیت، Offline، جایگزین‌ها و علت عدم استفاده از ابزار آماده ثبت شود. تنها یک Orchestrator اصلی؛ چند موتور موازی بدون دلیل ممنوع. Core شورای چندعامله مستقل از ساختمان بماند.

**قرارداد دستیار و اعتماد:** `project_id, conversation_id, file_version_ids, question, tool_calls, input_sha256, source_references, units, assumptions, uncertainty, answer_status, model_provider, costs, human_approval`. LLM برای برنامه‌ریزی/توضیح و انتخاب ابزار است؛ محاسبات، CAD/BIM و Solver مستقل اجرا و راستی‌آزمایی شوند. Prompt Injection در فایل/اسناد، ارسال داده خصوصی، اجرای Shell، تغییر فایل، خرید و نتیجه مهندسی نیازمند کنترل دسترسی و در موارد حساس تأیید صریح‌اند.

```mermaid
flowchart TD
  U["User / Project"] --> UI["03: Universal Studio + Chat"]
  UI --> C["06: Coordinator + AI Assistant"]
  C --> L["Local/Cloud LLM adapters"]
  C --> T["Tool Registry / MCP / API / SDK"]
  T --> E["04: Drawing Intelligence"]
  T --> M["05: Canonical Model / IFC"]
  T --> G["08: CAD/BIM Factory"]
  T --> S["09: Structural Solver"]
  T --> X["Connected Apps and Data"]
  E --> Q["10: Independent QA"]
  M --> Q
  G --> Q
  S --> Q
  Q --> UI
  C --> R["07: Research/Evaluation"]
  UI --> B["01/02: Contracts, Jobs, Security"]
```

**نمونه ابزارهای قابل ارزیابی، نه اتصال تأییدشده:** MLightCAD و ezdxf موجود؛ IfcOpenShell، OpenSeesPy، Ollama، اتصال‌های MCP/API، Council فعلی در برابر Runtime آماده، n8n در صورت منفعت. Revit، ETABS و DWG تا مجوز/محیط/آزمون معتبر DEFERRED. [MCP](https://github.com/modelcontextprotocol/modelcontextprotocol/blob/main/docs/specification/2026-07-28/server/tools.mdx) · [LangGraph](https://github.com/langchain-ai/docs/blob/main/src/oss/langgraph/overview.mdx) · [IfcOpenShell](https://docs.ifcopenshell.org/autoapi/ifcopenshell/api/index.html) · [Ollama](https://github.com/ollama/ollama/blob/main/docs/api/introduction.mdx)

**قانون خطا:** عیب امنیتی، تخریب داده و نتیجه مهندسی/عددی غلط فوراً مسدودکننده است؛ ایرادات ظاهری غیرمسدودکننده در Backlog بمانند. READY_FOR_USER_TEST با پذیرش واقعی تفاوت دارد.

### نسخه هدف اول: Autodesk Revit 2024 (اعلام کاربر)

- **Target Runtime:** Autodesk Revit **2024 for Windows** با Revit API 2024 و **.NET Framework 4.8**؛ DLLهای مرجع `RevitAPI.dll` و `RevitAPIUI.dll` باید از نصب همان Revit 2024 تهیه شوند. ویژگی‌های Revit 2025/2026/2027 و افزونه‌های .NET 8/10 **پیش‌نیاز یا قابل استفاده در 2024 فرض نشوند**.
- **استقرار افزونه:** فایل `.addin` در `%AppData%\\Autodesk\\Revit\\Addins\\2024\\` (کاربر) یا `%ProgramData%\\Autodesk\\Revit\\Addins\\2024\\` (همه کاربران) با اشاره به اسمبلی سازگار؛ نصب و فعال‌سازی فقط بعد از تأیید کاربر.
- **Low-code first:** ابتدا از Dynamo for Revit موجود استفاده کن. Revit 2024.0 با Dynamo Core 2.17، 2024.1 با 2.18 و 2024.2 با 2.19 عرضه شده‌اند؛ هنگام آزمون، **Build دقیق Revit و نسخه واقعی Dynamo را از خود برنامه بخوان**. گراف‌های Dynamo نسخه‌های جدیدتر را بدون آزمون سازگار فرض نکن.
- **Revit API lifecycle:** برای فراخوانی از UI/Chat از `ExternalEvent` و Context معتبر Revit API استفاده شود؛ هر تغییر در `Transaction`، با کنترل Undo/rollback و read-back واقعی ثبت شود. قفل/Worksharing، Save/Sync و دسترسی عملی کاربر باید رعایت شوند.
- **ورودی پروژه و آزمون:** نخست یک پروژه نمونه Revit 2024 یا فایل مجاز کاربر، خواندن Levels/Grids/Elements، انتخاب و زوم، Preview یک تغییر پارامتریک کم‌خطر و اجرای آن با تأیید و بازخوانی؛ سپس پوشش معماری، سازه، زیرسازی نما و MEP به‌تدریج توسعه یابد. **تا آزمون روی Revit 2024 نصب‌شده و دارای دسترسی مجاز، وضعیت اتصال `DEFERRED/NOT_TESTED_IN_REVIT` است.**
- **مستندات 2024:** [نیازمندی API](https://help.autodesk.com/cloudhelp/2024/ENU/Revit-API/files/Revit_API_Developers_Guide/Introduction/Getting_Started/Welcome_to_the_Revit_Platform_API/Revit_API_Revit_API_Developers_Guide_Introduction_Getting_Started_Welcome_to_the_Revit_Platform_API_Development_Requirements_html.html) · [ثبت افزونه](https://help.autodesk.com/cloudhelp/2024/ENU/Revit-API/files/Revit_API_Developers_Guide/Introduction/Getting_Started/Using_the_Autodesk_Revit_API/Revit_API_Revit_API_Developers_Guide_Introduction_Getting_Started_Using_the_Autodesk_Revit_API_Registration_of_add_ins_html.html) · [Dynamo نسخه‌های مختلف](https://www.autodesk.com/support/technical/article/caas/sfdcarticles/sfdcarticles/Which-Dynamo-versions-are-supported-for-Revit.html).

## Revit Live Manager — هدف محصول و اتصال دیداری به Revit

**نقشه اجرای هفت‌فازی تصویب‌شده:** [R1 تا R7 — Revit AI Manager](REVIT_AI_MANAGER_EXECUTION_PLAN.md). مرحله بعد `R1` فقط ارزیابی ابزار آماده و خواندن واقعی **Revit 2024 در Windows** بدون نوشتن مدل است. `R2` اتصال همان ابزار به **چت مشترک** را انجام می‌دهد؛ ساخت BIM در `R4` پس از Preview، Approval و آزمون read-back/Undo است. این فازها جایگزین شماره‌های 01 تا 10 و وابستگی‌های P08-4 نمی‌شوند.


**نیاز محصول:** هوش مصنوعی گفت‌وگومحور در **Building AI Studio** باید در آینده به نسخهٔ نصب‌شده، قابل استفاده و دارای مجوز Revit روی Windows متصل شود، مدل RVT بازشده را بخواند، مثل دستیار/مدیر BIM در حوزه‌های معماری، سازه، شاسی‌کشی، زیرسازی و نمای ساختمان، تأسیسات مکانیکی و برقی و هماهنگی چندرشته‌ای کار کند و با تأیید کاربر عملیات مجاز را **در خود Revit، جلوی چشم او** اجرا کند. نمایش نتایج فقط در SVG/مرورگر یا تولید IFC به تنهایی پذیرش این هدف نیست. پنجرهٔ گفت‌وگوی Studio و در صورت نیاز یک Dockable Pane در Revit می‌توانند وضعیت عملیات مشترک را نشان دهند.

### فهرست کارهای مورد انتظار — نقشه پوشش قابلیت، نه ادعای پیاده‌سازی

| حوزه | نمونه قابلیت خواندن، کنترل یا ایجاد/ویرایش در صورت پشتیبانی واقعی |
|---|---|
| مدیریت BIM و پروژه | سند و View فعال، Levels/Grids، Worksets/Links/Phases، Families/Types/Parameters، Sheets/Schedules/Tags، Revision، Quantity و شواهد تغییر |
| معماری | دیوار، در، پنجره، کف/سقف، بام، پله، اتاق و فضا؛ نماهای معماری، متریال، دتایل و کنترل هم‌جواری |
| سازه | ستون، تیر، دال، فونداسیون، مهاربند، شاسی‌کشی و اجزای زیرسازی، هندسه و پارامترها؛ طراحی یا تأیید مقاومت فقط پس از حل‌گر معتبر و داوری |
| نمای ساختمان | Curtain Wall، Panel/Mullion/Grid، متریال و تیپ‌بندی، فریم و زیرسازی قابل مدل‌سازی، مقدار مصالح، مستندات نما و اتصالات دارای مدل/خانواده معتبر |
| تأسیسات MEP | HVAC، کانال و لوله و اتصالات، تجهیزات، لوله‌کشی آب و فاضلاب، برق، مدار، پنل، سینی/مسیر کابل و اجزای ایمنی حریق در حد مدل و API |
| هماهنگی و خروجی | انتخاب/Highlight/Zoom عناصر و View، بررسی برخورد یا نبود فضای لازم، مقایسه نسخه‌ها، Schedule/Sheet/IFC و ذخیره RVT، گزارش قبل/بعد |

«همه امکانات Revit» **هدف پوشش تدریجی** است؛ هر فرمان باید برای نسخه مشخص Revit به‌صورت `SUPPORTED_READ`، `SUPPORTED_WRITE_WITH_APPROVAL`، `READ_ONLY`، `UNSUPPORTED` یا `BLOCKED` طبقه‌بندی شود. امکانات وابسته به License، Family، Plugin شخص ثالث، تحلیل مهندسی یا تعامل محدود UI ممکن است از API عمومی در دسترس نباشند. شبیه‌سازی کنترل Revit در مرورگر با کنترل واقعی مدل اشتباه نشود.

### معماری اتصال و کنترل امن

```mermaid
flowchart LR
  USER["کاربر در Studio / Chat"] --> AI["06 Assistant / Coordinator"]
  AI --> REG["Tool Registry + approval"]
  REG --> BR["Windows localhost Bridge"]
  BR --> ADD["Revit .NET Add-in"]
  ADD --> EVT["ExternalEvent: API context"]
  EVT --> RVT["Revit open RVT + UI"]
  RVT --> OBS["Selection / View / Element IDs / Transaction Result"]
  OBS --> AI
  OBS --> USER
```

- **Build-vs-buy:** ابتدا Dynamo/Dynamo Player، ابزارهای آماده Revit و Add-inهای دارای مجوز مناسب را برای اتوماسیون معمولی بررسی کن؛ تنها یک `Thin Revit Add-in` و Bridge محلی برای عملیات لازم و پوشش‌نداده‌شده بساز. API/SDK/MCP واسط هستند، جایگزین Revit فعال روی Windows نیستند.
- **زمان‌بندی و ایمنی API:** درخواست UI/AI روی نخ دلخواه Revit API اجرا نشود؛ فرمان‌های نیازمند Revit API در Context معتبر `ExternalEvent` اجرا شوند و تغییرات مدل با `Transaction` معتبر و نتیجه صریح Commit/Rollback مدیریت شوند. به جای اجرای آزاد Python/C#/Dynamo تولیدشده توسط مدل، تنها فرمان‌های Allowlist با Schema و Scope ثابت اجرا شوند.
- **چارچوب عملیات:** `Inspect → Propose → Preview/Diff → User Approve → Execute In Revit → Read-back Verify → Audit/Undo plan`. پیش‌نمایش/خواندن بدون تغییر؛ تغییر مدل فقط پس از تأیید صریح و ثبت Document identity، مدل/نسخه، ElementId/UniqueId، واحد، Worksharing/Ownership، Permission، Target View، نتیجه Transaction و خطا. فایل اصلی پیش از تغییر با Revision/Backup مجاز حفاظت شود؛ Save/Sync/Publish مستقل نیازمند تأیید جدا است.
- **امنیت:** Bridge فقط روی loopback یا IPC محافظت‌شده؛ Session/CSRF/authentication، عدم پذیرش فرمان‌های دریافتی از DXF/RVT به‌عنوان instruction، عدم اجرای Shell/کد دلخواه و عدم انتشار Credential در Add-in. پیام‌هایی مثل «تمام نقشه را اصلاح کن» ابتدا به برنامه تغییرات محدود، قابل بررسی و مرحله‌ای شکسته شوند.
- **همگام‌سازی دیداری:** مدل و View واقعاً در Revit باز باشند؛ انتخاب/Highlight/Zoom/تغییر View و مشاهده نتیجه بلافاصله پس از Transaction/Refresh، با ابزار ردیابی Revit و اسکرین‌شات/لاگ آزمون. UI وب صرفاً کنترل/گفت‌وگو/گزارش است؛ برای مشاهده Revit روی کامپیوتر کاربر باید برنامه Revit در همان محیط در دسترس باشد.
- **معیار پذیرش نسخه آزمایشی:** روی Revit مجاز Windows یک پروژه RVT نمونه باز شود؛ دستیار عناصر یک نما را بخواند، یک جزء را انتخاب/Highlight کند، یک تغییر پارامتریک کم‌خطر را پیشنهاد دهد؛ کاربر پیش‌نمایش و تأیید کند، تغییر **در Revit قابل مشاهده** باشد، read-back مقدار جدید را ثابت کند، Undo/rollback آزموده شود و هیچ فایل بدون مجوز ذخیره نگردد. آزمون صرفاً Mock، IFC یا Windows Runner بدون Revit واقعی = `NOT_TESTED_IN_REVIT`.
- **اولویت و وضعیت:** طراحی قرارداد و بررسی ابزارهای آماده می‌تواند قبل از فراهم‌شدن مجوز انجام شود؛ اما اتصال زنده، خروجی بومی RVT و آزمون عملی تا **وجود Revit نصب‌شده و دسترسی مجاز** `DEFERRED` هستند. بدون اجازه خرید/نصب/دورزدن مجوز انجام نشود.

منابع اولیه Autodesk: [External Events](https://help.autodesk.com/cloudhelp/2026/ENU/Revit-API/files/Revit_API_Developers_Guide/Advanced_Topics/Revit_API_Revit_API_Developers_Guide_Advanced_Topics_External_Events_html.html) · [Dockable Panes](https://help.autodesk.com/cloudhelp/2026/ENU/Revit-API/files/Revit_API_Developers_Guide/Advanced_Topics/Revit_API_Revit_API_Developers_Guide_Advanced_Topics_Dockable_Dialog_Panes_html.html) · [Dynamo Player](https://help.autodesk.com/cloudhelp/2026/ENU/RevitDynamo/files/RevitDynamo_Dynamo_Player_html.html)

## 01. Foundation & Engineering Contracts

- **هدف و خروجی:** قرارداد نسخه‌دار، قابل نصب و قابل آزمون برای همهٔ بخش‌ها.
- **زیرمأموریت‌ها و وضعیت:** 01.1 تا 01.10 ادغام شده‌اند. هویت، UTC، Decimal و SI، هندسهٔ پایه، پروژه، عناصر، روابط، Job، ایجنت، Artifact و شواهد به‌همراه دو کاتالوگ نسخهٔ 1.0.0 در `main` موجودند.
- **وابستگی:** پایهٔ بخش‌های 02 تا 10.
- **پذیرش:** نصب از lock، آزمون قرارداد و JSON، تولید قطعی Schema، Ruff و CI سبز روی main.
- **باقی‌مانده:** مهاجرت نسخه‌های بعدی P01-1 و اجرای قیود تخصصی در بخش‌های مالک. [قرارداد انتشار Foundation](foundation-release-contract.md)


### جهت‌گیری به‌روز / معیار پذیرش

**گسترش قرارداد، بدون بازنویسی:** برپایه ElementRecord، RelationRecord، JobRecord، ArtifactManifest و ۱۷ Schema موجود، قرارداد نسخه‌دار Tool/Connector/Provider، مجوز، هزینه، خطا، Unit، WCS/CRS، SHA و provenance تعریف شود. **گیت:** دو Adapter واقعی از یک قرارداد عبور کنند و آزمون مهاجرت/رد دسترسی/بازخوانی موفق شود.

## 02. Cloud Infrastructure & Security

- **هدف و خروجی:** دریافت و نگهداری مجاز فایل واقعی، اجرای Job با سهمیه و ارائهٔ Artifact قابل دانلود.
- **زیرمأموریت‌ها و وضعیت:** 02.1 اجرای مصنوعی و 02.2 پذیرش Fixture ثابت DXF ادغام شده‌اند. 02.3 پذیرش DXF محلی را تحویل داده است. P02-1 و P02-2 برنامه‌ریزی شده‌اند.
- **وابستگی:** 01.7 و 01.8 برای Job و منشأ، و رابط ورودی برای 03 و 04.
- **پذیرش:** دریافت نمونهٔ واقعی مجاز و رد فایل نامعتبر یا دسترسی نامجاز، ثبت اندازه و هش، اجرای Job و دانلود خروجی با شاهد قابل بررسی.
- **باقی‌مانده:** بارگذاری دلخواه، احراز هویت، جداسازی پروژه، ذخیرهٔ پایدار، سهمیه و مدیریت خطا. [Cloud Smoke](cloud-smoke.md) · [پذیرش آزمایشی DXF](dxf-input.md)


### جهت‌گیری به‌روز / معیار پذیرش

**Local-first + اتصال انتخابی:** Windows portable، پردازش محلی بدون API پولی، Storage و Job با سرویس/SDK آماده در صورت نیاز؛ Connector Registry با Secrets فقط در Backend، OAuth/scopes محدود، جداکردن پروژه، وضعیت Connected/Unavailable و امکان قطع. خطای Codespaces 402 نباید محصول را متوقف کند. **گیت:** ورودی واقعی با محدودیت/Hash، اجرای Job قابل توقف و خروجی امن؛ تست بدون اینترنت و با Connector مجاز.

## 03. Web Engineering Studio

- **هدف و خروجی:** فضای کار وب برای بارگذاری، مشاهدهٔ DXF/DWG واقعی، گفت‌وگو دربارهٔ نقشه و دانلود خروجی.
- **زیرمأموریت‌ها و وضعیت:** 03.1 و 03.2 در دامنه محدود خود DONE در main هستند. 03.3/MVP-01 در PR #25 باز و بدون پذیرش عملی کاربر است. P03-1 و P03-2 کامل همچنان PLANNED هستند.
- **وابستگی:** 01 برای قرارداد، 02 برای فایل و Job، 04 برای نمایش و داده، 10 برای وضعیت راستی‌آزمایی.
- **پذیرش:** اجرای سرتاسری روی نمونهٔ مجاز از بارگذاری تا نمایش، پرسش مستند و دانلود، همراه با آزمون دسترسی و خطا.
- **باقی‌مانده:** رابط کاربر، نمایش شواهد و بازخورد در محیط وب.


### جهت‌گیری به‌روز / معیار پذیرش

**Universal Engineering Workspace:** UI موجود و MLightCAD را حفظ؛ پروژه/نقشه/لایه/Overlay/IFC/یافته‌ها/نسخه/دانلود/اتصال ابزار و مدل در یک صفحه. دستیار «مشابه تجربه یک ChatGPT توانمند» باید پرسش عمومی و مهندسی آزاد، حافظه مجاز، گفت‌وگوی چندنوبتی، ابزارهای قابل فراخوانی، Streaming، جست‌وجوی مستندات، شاهد کلیک‌پذیر، هزینه و Approval داشته باشد؛ مدل، وب/صدا/تصویر و هر سرویس فقط در صورت Provider و مجوز آزموده‌شده فعال اعلام شوند. **گیت:** تست کاربر با DXF واقعی و سؤال آزاد/محاسباتی؛ PR #25 هنوز پذیرش نشده و 03 کامل نیست.


### Revit Live Manager در UI

از همان پنجره گفت‌وگوی Studio، وضعیت `Revit Connected / Not Installed / Needs Permission / Busy / Unsupported`، سند/نمای فعال، فهرست ابزارهای قابل اجرا و Preview/Diff/Approval/Audit نمایش داده شود. انتخاب نتیجه در UI باید با ElementId/UniqueId به انتخاب واقعی Revit و برعکس مرتبط شود؛ هیچ عملیات نوشتنی خودکار بدون تأیید کاربر. این هدف به بخش 06 و 08 متصل است و هنوز IMPLEMENTED نیست.


### شرط دائمی UI: Software Dock قابل کنترل

نسخه نهایی UI باید Drag & Drop چندنوع فایل و **دکمه‌های مستقل Revit 2024، ETABS، SAFE، AutoCAD، CAD/IFC Viewer و ابزارهای بعدی** داشته باشد. هر دکمه وضعیت نصب، اتصال، مجوز، قابلیت read/write و خطا را نشان دهد. هدف دکمه فقط بازکردن لینک نیست: با رضایت کاربر، Desktop Bridge محلی برنامه مقصد را باز/فعال و ابزار AI آن را کنترل کند. UI اصلی چت، تاریخچه، انتخاب عناصر، Preview/Diff، Approval و نتیجه واقعی ابزار را حفظ کند؛ جزئیات و گیت‌ها در [Product Vision](PRODUCT_VISION_INTEGRATION_FIRST.md).

## 04. Drawing Intelligence Engine

- **هدف و خروجی:** خواندن DXF/DWG واقعی و استخراج ابعاد، مساحت، دهانه‌ها و هندسه؛ تشخیص معنایی دیوار، در، ستون، تیر، آسانسور و فضا؛ ثبت ناسازگاری معماری و سازه و پاسخ مستند به پرسش مهندس.
- **زیرمأموریت‌ها و وضعیت:** 04.1 تا 04.8 در دامنه محدود روی main ادغام شده‌اند؛ خواندن هندسه، متن/بلوک، DIMENSION و تطبیق محدوده‌های ستون. P04-1 تا P04-4 برای فهم معنایی واقعی PLANNED باقی‌اند.
- **وابستگی:** 01.3، 01.5 و مسیر دریافت 02؛ همکاری با مدل 05 و کنترل مستقل 10 برای تعارض و پاسخ.
- **پذیرش:** نمونه‌های واقعی مجاز با اندازه‌ها و عناصر مرجع، مقایسه در تلرانس مصوب، شناسایی تعارض نمونه و پاسخ با ارجاع به منبع.
- **باقی‌مانده:** خواننده و سازگاری DWG، توپولوژی، استخراج و تشخیص، ثبت عدم‌قطعیت.


### جهت‌گیری به‌روز / معیار پذیرش

**اول استفاده مجدد از ezdxf و استخراجگرهای فعلی:** LINE/Polyline/TEXT/BLOCK/DIMENSION، تبدیل مختصات و Crosscheck؛ DWG فقط از مسیر قانونی. لایه معنایی با شواهد و uncertainty برای ستون، تیر، دیوار، در، پنجره، پله، آسانسور، بازشو، محور، طبقه، فضا و سپس تأسیسات؛ استنتاج LLM جای اثبات هندسی را نگیرد. **گیت:** نقشه‌های واقعی برچسب‌خورده، سنجش صحت تشخیص/اندازه/Unknown و خروجی قابل ردیابی. دامنه ۹ رشته، ۱۹ زیرسیستم و ۵۷ کنترل PLANNED حفظ شود.

## 05. Canonical Building Model

- **هدف و خروجی:** مدل مرجع ساختمان با شناسهٔ پایدار، روابط، دستگاه مختصات و منشأ قابل ردیابی.
- **زیرمأموریت‌ها و وضعیت:** P05-1 مدل و گراف، P05-2 چرخهٔ عمر، تبدیل دستگاه و یکپارچگی. قرارداد عناصر و هندسه در 01 موجود است؛ مدل اجرایی در `main` ثبت نشده است.
- **وابستگی:** 01 برای داده و 04 برای استخراج؛ منبع داده برای 08، 09 و 10.
- **پذیرش:** حفظ شناسه در ویرایش، ردیابی عنصر تا فایل و نسخهٔ ورودی، آزمون ارجاع یتیم، دستگاه مختصات و رفت‌وبرگشت داده.
- **باقی‌مانده:** گراف، توپولوژی، نسخه‌بندی موجودیت، مرز زمین نامنظم و ارجاع‌های واقعی.


### جهت‌گیری به‌روز / معیار پذیرش

**یک حقیقت مشترک:** Site/Building/Storey/Element/Relation با شناسه پایدار، SI، دستگاه مختصات، نسخه، SHA، Layer/Handle و روابط. برای BIM واقعی از IfcOpenShell API به‌جای نوشتن موتور IFC استفاده شود؛ IFC GlobalId، مصالح، خصوصیات، LOD/LOI و منشأ نگهداری شوند. **گیت:** DXF evidence → مدل → IFC → بازخوانی مستقل با مختصات/ID/ارتباط معتبر.


### نگاشت زنده Revit به مدل مرجع

شناسه عنصر مشترک باید ارتباط `Project/Document Version ↔ Revit UniqueId/ElementId ↔ IFC GlobalId ↔ DXF Evidence` را حفظ کند. تغییر Revit پس از Commit و read-back به‌صورت نسخه‌دار در Canonical Model منعکس شود؛ از هم‌ترازسازی حدسی، وابستگی مطلق به ElementId موقتی یا overwrite داده واقعی جلوگیری شود.

## 06. Multi-Agent Runtime

- **هدف و خروجی:** Coordinator، نقش‌های توسعه‌پذیر و هستهٔ عمومی مستقل از ساختمان، با مدل‌های محلی و سرویس‌های AI قابل تعویض.
- **زیرمأموریت‌ها و وضعیت:** P06-1 زمان‌اجرا و P06-2 آداپتورها و نقش‌های تخصصی. 01.7 فقط قرارداد Job و ایجنت را دارد.
- **وابستگی:** 01.7 تا 01.9، اجرای Job در 02 و دادهٔ بخش‌های 04 و 05 برای نقش‌های مهندسی.
- **پذیرش:** اجرای هماهنگ کار چندمرحله‌ای با محدودیت واقعی بودجه و retry، تعویض ارائه‌دهنده و آزمون هسته با وظیفه‌ای خارج از ساختمان.
- **باقی‌مانده:** زمان‌بندی، ذخیرهٔ وضعیت، اجرای سقف مصرف، ارائه‌دهندهٔ محلی و اتصال سرویس مجاز.


### جهت‌گیری به‌روز / معیار پذیرش

**یک Orchestrator منتخب:** Council فعلی را در برابر یک Runtime آماده (مثلاً LangGraph یا Agent سطح بالا) با آزمون یکسان بررسی کن؛ n8n فقط در صورت نیاز Workflow/Connector بیرونی باشد. Core شورا مستقل از ساختمان؛ Coordinator و Role Pluginهای معماری، سازه، MEP، مقررات، داور. Adapter مدل محلی (Ollama) و ابری مجاز (مانند Gemini) با tool-calling واقعی، budget، retry، checkpoint، توقف، approval و trace. **گیت:** یک وظیفه غیرساختمانی + یک گردش مهندسی با ۲ Agent و Judge و ابزارهای واقعی؛ بی‌کلید AI_UNAVAILABLE، نه Mock متصل.


### کنترل عملیات Revit توسط Assistant

Coordinator عمومی Revit را فقط در قالب ابزار Plugin اختصاصی دامنه بشناسد. Agentها درخواست نوع `inspect/select/preview/modify/verify` بدهند، اما اجرای واقعی از **Allowlisted Tool Adapter** در Bridge Windows و Add-in Revit بگذرد. Scope و Approval برای هر عمل حساس و بودجه زمانی/Queue/Retry قابل پیگیری باشند. Core شورا هیچ وابستگی Revit یا مهندسی نگیرد.


### شرط دائمی هسته: مغز مشترک با ابزارهای آماده

`Coordinator / Tool Registry / Model Provider / Domain Tool Adapters` باید بتواند در یک گفت‌وگوی واحد از نرم‌افزارهای مختلف استفاده کند. **هسته عمومی Agent مستقل از ساختمان است**؛ منطق تحلیل/طراحی ساختمان در دامنه/ابزارها، نه Prompt عمومی Core. برای قابلیت AI تخصصی آمادهٔ Revit/ETABS/SAFE/AutoCAD ابتدا Discovery و مقایسه نسخه، هزینه، مجوز، API و کیفیت انجام شود؛ پس از آن Adapter کوچک یا کد اختصاصی حداقلی. مدل فقط زمانی `CONNECTED` است که Tool Call واقعی تأیید شده باشد.

## 07. Research & Self-Learning Engine

- **هدف و خروجی:** ثبت بازخورد، آزمایش و مسیر یادگیری کنترل‌شده و قابل بازتولید.
- **زیرمأموریت‌ها و وضعیت:** P07-1 ثبت داده و آزمایش، P07-2 ارزیابی و انتشار کنترل‌شده. اجرای قابل پذیرش در `main` ثبت نشده است.
- **وابستگی:** منشأ در 01.8، تجربهٔ وب 03، رخداد اجرای 06 و ارزیابی مستقل 10.
- **پذیرش:** اجرای دوبارهٔ آزمایش با نسخهٔ داده و خط پایهٔ مشخص، ثبت نتیجه و تصمیم تأیید یا رد تغییر، و امکان بازگشت.
- **باقی‌مانده:** چرخهٔ بازخورد، سیاست داده، مجموعهٔ ارزیابی و ثبت تصمیم انتشار.


### جهت‌گیری به‌روز / معیار پذیرش

**اول RAG/Evaluation آماده، بعد Train:** جست‌وجوی مستندات/مقررات نسخه‌دار، داده مرجع، بازخورد مهندس، metric و نسخه ابزار/پرامپت/مدل. Vector DB و fine-tuning فقط در صورت منفعت اندازه‌گیری‌شده و داده مجاز؛ rollback اجباری. **گیت:** اجرای قابل بازتولید، مقایسه baseline و ثبت رد/قبول انتشار.

## 08. CAD/BIM Generative Design Factory

- **هدف و خروجی:** چند طرح جایگزین معماری و سازه و فایل‌های واقعی DXF، DWG و BIM در IFC، با مسیر RVT از افزونهٔ Revit.
- **زیرمأموریت‌ها و وضعیت:** P08-1 طراحی گزینه‌ها و P08-2 صادرات برنامه‌ریزی شده‌اند. P08-3 به دسترسی مجاز Revit موکول است. موتور تولید در `main` ثبت نشده است.
- **وابستگی:** 05 برای مدل، 06 برای هماهنگی، 09 برای گزینه‌های سازه و 10 برای کنترل مستقل.
- **پذیرش:** تولید و مقایسهٔ گزینه‌ها، بازخوانی DXF/DWG و IFC در ابزار سازگار و سنجش هندسه و دادهٔ BIM؛ برای RVT، ساخت و بازکردن فایل واقعی با افزونه در Revit مجاز.
- **باقی‌مانده:** موتور تولید، آداپتورهای خروجی و افزونهٔ RVT.


### جهت‌گیری به‌روز / معیار پذیرش

**تولید به کمک ابزار آماده:** ezdxf برای DXF، IfcOpenShell برای IFC واقعی و مدل مشترک 05؛ چند گزینه پارامتریک با شواهد و محدودیت. Mesh را BIM معرفی نکن. DWG با Adapter قانونی؛ RVT فقط افزونه Revit در محیط مجاز و همچنان DEFERRED. **گیت:** ایجاد DXF و IFC قابل بازکردن با عناصر/خواص واقعی و round-trip مستقل؛ گزینه سازه بدون تحلیل 09 فقط پیشنهادی.


### مسیر P08-3 و Revit Live Manager

P08-3 تولید RVT با Revit واقعی را هدف دارد؛ P08-4 مدیریت زنده Revit و اتصال به دستیار داخل Studio را پوشش می‌دهد. ابتدا بررسی Dynamo Player و افزونه‌های موجود، سپس Thin Add-in با ExternalEvent و Transaction. شاسی‌کشی، نما و MEP به‌صورت بسته‌های عملیات قابل توسعه با آزمون و Permission جدا اجرا شوند. **DEFERRED** برای تست زنده باقی است؛ این تغییر مستندات، دسترسی واقعی یا اتصال Revit ایجاد نمی‌کند.

## 09. Structural Engineering Engine

- **هدف و خروجی:** تحلیل و طراحی سازه با حل‌گر معتبر، گزارش محاسبات، پشتیبانی مقررات ایران و کاربری‌های گوناگون از جمله صنعتی و بیمارستانی؛ اتصال ETABS در صورت دسترسی مجاز.
- **زیرمأموریت‌ها و وضعیت:** P09-1 حل‌گر و طراحی، P09-2 مقررات و کاربری‌ها، P09-3 اتصال مشروط ETABS. اجرای سازه‌ای در `main` ثبت نشده است.
- **وابستگی:** واحدها و مراجع مقرراتی 01، مدل 05 و کنترل مستقل 10.
- **پذیرش:** مقایسه با نمونهٔ معیار و گزارش بازتولیدپذیر، ثبت ویرایش مقررات، آزمون کاربری‌ها و مقایسهٔ تبادل ETABS در محیط مجاز.
- **باقی‌مانده:** مدل تحلیلی، بارگذاری، طراحی، دادهٔ خاک حسب نیاز، پیاده‌سازی مقررات و اتصال مجاز.


### جهت‌گیری به‌روز / معیار پذیرش

**Solver آماده:** OpenSeesPy پس از بررسی مجوز و Benchmarks، و ETABS/SAP2000 از Adapter مجاز بدون بازنویسی حل‌گر. جرم/بار/زلزله/مقاطع/مصالح/خاک و مقررات ایران نسخه‌دار؛ کاربری صنعتی و بیمارستانی حفظ. **گیت:** حل نمونه مرجع و مقایسه مستقل نیرو/جابجایی؛ LLM حق تأیید ایمنی ندارد؛ ETABS تا دسترسی قانونی DEFERRED.


### ابزارهای محاسباتی/طراحی مورد انتظار در Software Dock

ETABS و SAFE هر دو مقصد اتصال هدف برای مدل، تحلیل و نتایج هستند؛ **SAFE به‌طور مستقل از ETABS** در Capability Matrix ثبت شود. نسخه نصب‌شده، API و مجوز هر برنامه پیش از اتصال واقعی بررسی شوند؛ تا آن زمان `DEFERRED`. به‌جای نوشتن حل‌گر از صفر، از Solver معتبر آماده و Adapter استفاده شود. تحلیل یا طراحی صحیح بدون داده کامل، اعتبارسنجی مستقل و بازبینی مهندس تضمین نمی‌شود.

## 10. Independent Verification & QA

- **هدف و خروجی:** کنترل مستقل هندسه، سازگاری معماری و سازه و نتایج محاسباتی، همراه با شواهد نسخه‌دار، مستندات محاسبات و بازبینی مهندس مسئول.
- **زیرمأموریت‌ها و وضعیت:** P10-1 کنترل مستقل و P10-2 پروندهٔ بازبینی. 01.9 ساختار نتیجه و شاهد را دارد.
- **وابستگی:** 01.8 و 01.9، دادهٔ 04 و 05 و خروجی 08 و 09.
- **پذیرش:** اجرای کنترل با نمونهٔ قبول و رد معلوم، تطبیق شواهد واقعی، بازتولید از نسخه و ورودی، و ثبت تصمیم مهندس مستقل از وضعیت Job.
- **باقی‌مانده:** اجرای کنترل، احراز منشأ، معیارهای تخصصی و گردش بازبینی.


### جهت‌گیری به‌روز / معیار پذیرش

**داور مستقل از تولیدکننده:** صحت هندسه، تطبیق معماری/سازه/MEP، مدل BIM، نتایج Solver، مقررات، اسناد و Artifact؛ شواهد با Hash/Version/Tool/Rule/Tolerance. تفاوت PASS نرم‌افزار، ACCEPTED کاربر و APPROVED مهندس حفظ شود. **گیت:** کشف عیوب تزریق‌شده، طبقه‌بندی UNKNOWN و بازبینی مهندس با audit/rollback.



### QA مستقل اجرای Revit

قبل/بعد هر عملیات دارای Revit Document Version، UniqueId، کاربر تأییدکننده، پارامتر یا هندسه تغییرکرده، نتیجه Transaction، نشانه Read-back و خروجی مشاهده در View واقعی باشد. تغییرهای پرخطر سازه/نما/MEP و عملیات Save/Sync بدون تأیید مستقل مهندس یا دسترسی لازم نباید APPROVED اعلام شوند.

## ترتیب اجرای وابستگی‌محور (ده بخش ثابت، موج‌ها متغیر)

| موج | بخش/شناسه موجود | خروجی آزموده‌شده |
|---|---|---|
| A | 01/02 و ارزیابی PR #25، مقایسه Council با یک Runtime آماده، ماتریس Reuse/Adapter | انتخاب یک Orchestrator و ابزارهای آماده، ثبت مجوز، هزینه و گیت پذیرش |
| B | P04-1 تا P04-3، P05-1 و P05-2 | نقشه واقعی → عناصر با منشأ/عدم‌قطعیت → مدل/IFC قابل بازخوانی |
| C | P06-1/P06-2 و تکمیل P03-2 | Provider واقعی، چت چندنوبتی، ۲ Agent + Judge، ابزار قطعی و شواهد |
| D | P09-1/P09-2، P08-1/P08-2 و QA لازم | نمونه سازه Benchmarked و تولید DXF/IFC با read-back مستقل |
| E | P07-1/P07-2، P10-1/P10-2، تکمیل P03-1/P03-2 | خودارزیابی کنترل‌شده، بازبینی مهندس، تست کاربر و رفع ایراد یکپارچه |
| نیازمند مجوز | P08-3 و P09-3 | Revit/RVT و ETABS همچنان DEFERRED |

**توسعه مرحله‌ای:** اولویت پایلوت معماری و سازه است؛ ۹ رشته، ۱۹ زیرسیستم و ۵۷ کنترل برنامه‌ریزی‌شده حذف نمی‌شوند. P-GOV-1/PR #12 مستقل است. هیچ PR باز خودکار ادغام نمی‌شود.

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
| 03.3 / MVP-01 | 03 | استودیوی DXF و دستیار ابزارمحور و بسته Windows | `IN_REVIEW` | 03.2، 04.7، 04.8 | [PR #25 باز](https://github.com/alirezamizbani/building-ai-studio/pull/25) | [Foundation ۵۳۸ آزمون](https://github.com/alirezamizbani/building-ai-studio/actions/runs/43419377667)، [Windows/Chrome](https://github.com/alirezamizbani/building-ai-studio/actions/runs/43419377618) | [مستند در PR](https://github.com/alirezamizbani/building-ai-studio/blob/wp03-03-mvp-drawing-assistant/docs/drawing-assistant.md) | کاربر مشکلات عملی گزارش کرده؛ Gemini UNAVAILABLE و گفت‌وگوی پیشرفته/پذیرش نهایی باقی است |
| 04.1 | 04 | تحلیل هندسهٔ LINE از Fixture ثابت DXF | `DONE` | 01.3، 01.8، 02.2 و ورودی ثابت با SHA-256 | [#14](https://github.com/alirezamizbani/building-ai-studio/pull/14) | [main، ۴۱۲ آزمون](https://github.com/alirezamizbani/building-ai-studio/actions/runs/43325127068)، [تحلیل روی PR](https://github.com/alirezamizbani/building-ai-studio/actions/runs/43323887471) | گزارش XYZ، طول خام، Layer و Bounding Box با Manifest؛ [Artifact](https://github.com/alirezamizbani/building-ai-studio/actions/runs/43323887471/artifacts/13991691870) | خواندن گسترده‌تر DXF/DWG در P04-1 |
| 04.2 | 04 | تحلیل Polyline و اندازه‌گیری مرز ساده | `DONE` | 04.1، 03.1 | [PR](https://github.com/alirezamizbani/building-ai-studio/pull/17) | [Foundation روی main، ۴۵۰ آزمون](https://github.com/alirezamizbani/building-ai-studio/actions/runs/43337202655)، [Chrome](https://github.com/alirezamizbani/building-ai-studio/actions/runs/43335421559) | [محیط، مساحت و SVG](dxf-polylines.md) | واحدگذاری واقعی، قوس، DWG و تحلیل معنایی و سازه در کارهای بعدی |
| 04.3 | 04 | طرح فنی فهم چندرشته‌ای | `DONE` | 04.2، 01.8، 01.9 | [PR](https://github.com/alirezamizbani/building-ai-studio/pull/18) | [Foundation CI](https://github.com/alirezamizbani/building-ai-studio/actions/runs/43397099985) | [معماری و پوشش رشته‌ای](drawing-intelligence/architecture.md) | استخراج در 04، مدل و روابط در 05، Adapterهای تخصصی و تحلیل سازه در 09، بررسی مستقل در 10؛ بهینه‌سازی گزینه‌ها در 08 |
| 04.4 | 04 | استخراج خام متن، بلوک و نماد CAD | `DONE` | 04.3، 02.3، 01.8 | [PR](https://github.com/alirezamizbani/building-ai-studio/pull/19) | [main، ۴۸۰ آزمون](https://github.com/alirezamizbani/building-ai-studio/actions/runs/43400237556)، [شواهد CI](https://github.com/alirezamizbani/building-ai-studio/actions/runs/43397833554) | [شواهد و Manifest](drawing-intelligence/raw-evidence.md) | تشخیص معنایی، شبکه، DWG و کنترل مهندسی در مأموریت‌های بعدی |
| 04.5 | 04 | تبدیل نقطهٔ مرجع CAD در Layout | `DONE` | 04.4، 02.3، 01.8 | [PR #20](https://github.com/alirezamizbani/building-ai-studio/pull/20) | [main، ۴۹۰ آزمون](https://github.com/alirezamizbani/building-ai-studio/actions/runs/43402524305)، [DXF Evidence](https://github.com/alirezamizbani/building-ai-studio/actions/runs/43401110375) | [گزارش موقعیت و زنجیرهٔ تبدیل](drawing-intelligence/transforms.md) | MINSERT، XREF، Viewport، منحنی‌ها، شبکه‌ها، تفسیر معماری، سازه، مکانیک و برق و کنترل مهندسی |
| 04.6 | 04 | استخراج اندازه‌گذاری و ثبت موارد نیازمند بررسی | `DONE` | 04.5، 02.3، 01.8 | [PR #21](https://github.com/alirezamizbani/building-ai-studio/pull/21) | [main، ۵۰۰ آزمون](https://github.com/alirezamizbani/building-ai-studio/actions/runs/43404684503)، [بررسی‌های PR](https://github.com/alirezamizbani/building-ai-studio/pull/21/checks)، [DXF Dimensions](https://github.com/alirezamizbani/building-ai-studio/actions/runs/43403048171) | [گزارش مستقل DIMENSION و دو Manifest](drawing-intelligence/dimensions.md) | واحدگذاری، هندسهٔ بلوک، قوس و مقایسهٔ مستقل |
| 04.7 | 04 | مقایسهٔ نامزد LINE با اندازه‌گذاری Aligned | `DONE` | 04.1، 04.6، 02.3، 01.8 | [PR #22](https://github.com/alirezamizbani/building-ai-studio/pull/22) | [main، ۵۱۸ آزمون](https://github.com/alirezamizbani/building-ai-studio/actions/runs/43406167768)، [Foundation و Crosscheck](https://github.com/alirezamizbani/building-ai-studio/pull/22/checks) | [شواهد و Manifest](drawing-intelligence/dimension-line-crosscheck.md) | پیوند مستقل با عضو واقعی در P04-DIM |
| 04.8 | 04 | تطبیق محدوده‌های معرفی‌شده به‌عنوان ستون | `DONE` | 04.2، 02.3 | [PR #24](https://github.com/alirezamizbani/building-ai-studio/pull/24) | [main، ۵۳۸ آزمون](https://github.com/alirezamizbani/building-ai-studio/actions/runs/43412346044) | [شواهد](drawing-intelligence/column-crosscheck.md) | تشخیص نوع عضو و کنترل مهندسی باقی است |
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
| P08-4 | 03 / 05 / 06 / 08 / 10 | Revit Live Manager: ابزارهای معماری، سازه، شاسی‌کشی، نما و MEP با کنترل زنده از Studio | `DEFERRED` | P06-2، P05-1، P08-3، قرارداد Approval و Revit 2024 Windows با دسترسی مجاز | — | [طرح API Autodesk](https://help.autodesk.com/cloudhelp/2026/ENU/Revit-API/files/Revit_API_Developers_Guide/Advanced_Topics/Revit_API_Revit_API_Developers_Guide_Advanced_Topics_External_Events_html.html) | — | نسخه اول: Inspect/Select/Preview/Approve/Modify/Read-back/Undo در Revit 2024 واقعی؛ گسترش دسته‌های مهندسی با Feature Matrix؛ نیازمند مجوز و آزمون مستقل |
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
