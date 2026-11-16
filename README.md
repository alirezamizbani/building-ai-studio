# Building AI Studio

هدف محصول، تولید و راستی‌آزمایی نقشه‌های ساختمان با تفکیک پیشنهادهای هوش مصنوعی از محاسبات قطعی مهندسی است.

## نصب و آزمون

Python 3.12 و uv باید در دسترس باشند. فرمان‌ها را از ریشهٔ پروژه اجرا کنید.

~~~sh
uv sync --locked
uv run python -c "import building_ai; print(building_ai.__version__)"
uv run ruff check .
uv run pytest -q
~~~

## محدودهٔ پروژه

این مخزن بنیاد قابل نصب مأموریت ۰۱.۱، آزمون‌های پایه و گردش‌کار GitHub Actions را در بر دارد. [سند مرزهای معماری](docs/architecture-boundaries.md) مالکیت ده بخش آینده را ثبت می‌کند.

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
