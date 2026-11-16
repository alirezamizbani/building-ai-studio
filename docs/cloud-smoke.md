# اجرای آزمایشی ابری

Cloud Smoke روی Runner استاندارد GitHub یک Job مصنوعی از نوع infrastructure.smoke اجرا می‌کند. نتیجه SMOKE_OK و برچسب synthetic_non_engineering فقط اجرای موفق همین بررسی را نشان می‌دهند.

برای اجرای محلی از ریشهٔ مخزن و در یک پوشهٔ خروجی دلخواه اجرا کنید.

~~~sh
uv sync --locked
uv run python -m gateway.smoke_job --output-dir smoke-output
~~~

smoke-result.json شناسهٔ Job، زمان UTC، نسخهٔ قرارداد، وضعیت و برچسب را دارد. smoke-manifest.json یک ArtifactManifest برای همان گزارش است. برنامه پس از نوشتن فایل‌ها، Manifest و بایت‌های واقعی گزارش را بازخوانی و اندازه و SHA-256 را بررسی می‌کند. در صورت خطا کد خروج غیرصفر می‌دهد.

در اجرای موفق، دو فایل داخل Artifact با نام cloud-smoke-report و مهلت نگهداری یک روز منتشر می‌شوند. لینک دانلود و مشخصات گزارش در GitHub Job Summary دیده می‌شوند. اجرای Pull Request به تغییر فایل‌های همین مأموریت محدود است. اجرای دستی workflow_dispatch پس از ادغام روی main در [اجرای 43305140676](https://github.com/alirezamizbani/building-ai-studio/actions/runs/43305140676) موفق بوده است؛ مهلت دانلود تاریخی ممکن است منقضی شده باشد.

ورودی پروژه مصنوعی است. Workflow از کلید دسترسی سفارشی، API پولی، سرور دائمی، پردازش DXF یا اجرای ایجنت استفاده نمی‌کند.
