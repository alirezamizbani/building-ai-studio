# درخت محصول و معماری هدف

**مرجع:** [North Star](PRODUCT_NORTH_STAR.md)، [مرزهای فعلی معماری](architecture-boundaries.md).  
**هشدار:** زیرشاخه‌های زیر هدف نهایی‌اند؛ وجود در این درخت به معنای پیاده‌سازی/تست موفق نیست.

```text
Building AI Studio
├── 01 Foundation & Contracts
│   ├── project/site, geometry, elements, relations, versions, units
│   └── agent/job, artifact/provenance, evidence/verification schemas
├── 02 Cloud Infrastructure & Security
│   ├── controlled input, job orchestration, storage, secrets, audit
│   └── CI, artifact publishing, observability, budgets, recovery
├── 03 Engineering Web Studio
│   ├── project and file workspace, DWG/DXF/PDF/IFC viewers via adapters
│   ├── conversational window, drawing overlays, review/undo
│   └── job status, evidence inspection, approvals
├── 04 Drawing Intelligence
│   ├── parse geometry/units/layers/blocks, recognize symbols
│   ├── measure areas, openings, shafts, spans, levels
│   └── detect collisions, inconsistencies, uncertainty and traceability
├── 05 Canonical Building Model
│   ├── semantic entities, topology, constraints, floors/levels
│   └── provenance, revisions, interoperability adapters
├── 06 Domain-neutral Multi-Agent Runtime + AI Router
│   ├── generic council coordinator, roles, judge, review and budgets
│   ├── pluggable local/cloud model providers, sandboxed tool calls
│   └── domain-specific building agent packs OUTSIDE generic core
├── 07 Research, Evaluation & Learning
│   ├── experiment protocols, benchmark, dataset provenance
│   ├── feedback, failure analysis, reproducibility
│   └── hybrid/local model training pathway under human governance
├── 08 Generative CAD/BIM Factory
│   ├── constrained solution generation and drawing production
│   ├── DXF/DWG/IFC exporters and round-trip validation
│   └── RVT via a Revit plugin/integration, LOD/material semantics
├── 09 Structural Engineering Engine
│   ├── load paths, member sizing, analysis and design checks
│   ├── seismic/load combinations and Iran-code rule packs
│   └── ETABS/other solver adapters where legitimately available
└── 10 Independent Verification & Quality
    ├── deterministic geometry/calculation checks, cross-review
    ├── evidence chain, versioned standards, safety cases
    └── regression suite and qualified engineer approval workflow
```

## جهت وابستگی معماری
- 01 پشتیبان قرارداد همهٔ بخش‌هاست.
- 02 میزبان اجرای ایمن و تحویل گزارش است؛ 03 از APIهای منتشرشدهٔ 02/01 استفاده می‌کند، نه دسترسی مستقیم به داده‌های داخلی.
- 04 اطلاعات نقشه را استخراج می‌کند و به 05 تحویل می‌دهد. 05 به UI یا مدل AI وابسته نیست.
- 06 عمومی و domain-neutral است؛ بستهٔ ساختمانی از بیرون به آن ابزار و زمینه می‌دهد.
- 07 از داده‌های 06 و 10 و بازخورد کاربران استفاده می‌کند؛ یادگیری روی دادهٔ واقعی نیازمند مجوز/حریم خصوصی است.
- 08 مدل 05 و محاسبات 09 را مصرف می‌کند؛ 09 به موتور قطعی و rule-pack نسخه‌دار متکی است.
- 10 باید مستقل از ایجنت/موتور تولیدکننده شواهد را بررسی کند.
- برنامهٔ اجرا **مرحله‌ای و دروازه‌دار** است: اتمام 01 → 02 → 03 → 04 → ... → 10، مگر با مصوبهٔ صریحِ تغییر ترتیب، تحلیل وابستگی و آزمون پذیرش. نمونهٔ مصنوعی ورودی DXF در 02، به معنی آغاز یا پذیرش 04 نیست.

## نمای فیزیکی هدف (مسیرها)
```text
src/building_ai/contracts/       # 01
gateway/ + .github/workflows/    # 02
frontend/                        # 03
src/building_ai/drawing/         # 04
src/building_ai/building_model/  # 05
src/building_ai/agents/          # 06
providers/                       # 06
src/building_ai/learning/        # 07
src/building_ai/design/          # 08
exporters/                       # 08
src/building_ai/structural/      # 09
src/building_ai/verification/    # 10
```
مسیرهای خالی صرفاً **مالکیت آینده** را بیان می‌کنند؛ بدون مأموریت مجاز نباید پوشهٔ نمایشی ساخته شود.

## قاعدهٔ جلوگیری از شاخه‌به‌شاخه‌پریدن
هر PR دقیقاً یک `Mission-ID`، پیش‌نیازهای پذیرفته‌شده، مرز تغییرات، تست پذیرش واقعی، و شواهد مرتبط دارد. یک گزارش PASS فقط همان آزمون را اثبات می‌کند، نه بلوغ بخش بعدی. `project-state.json` فقط «دروازهٔ فعلی» را نگه می‌دارد؛ راهبرد کلان در این سند است.
