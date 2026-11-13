const assert = require("node:assert/strict");
const { createHash } = require("node:crypto");
const { readFile, mkdir } = require("node:fs/promises");
const { chromium } = require(process.env.PLAYWRIGHT_PATH);
const base = process.env.STUDIO_URL || "http://127.0.0.1:8765";
const fixture = "gateway/fixtures/multi-line.dxf";
const digest = (data) => createHash("sha256").update(data).digest("hex");
(async () => {
  const browser = await chromium.launch({ channel: "chrome", headless: true });
  try {
    console.log("Chrome " + browser.version());
    const page = await browser.newPage({ acceptDownloads: true });
    const errors = [];
    page.on("pageerror", (error) => errors.push(error.message));
    await page.goto(base);
    assert.deepEqual(await page.locator("html").evaluate(
      (html) => [html.lang, getComputedStyle(html).direction]
    ), ["fa", "rtl"]);
    await page.locator("#file").setInputFiles(fixture);
    await page.locator("#submit").click();
    await page.locator("#results").waitFor({ state: "visible" });
    const metrics = await page.locator("#metrics").innerText();
    for (const expected of [
      "تعداد LINE\n2", "سایر موجودیت‌ها\n1", "CIRCLE\n1", "طول کل در واحد خام\n17",
      "طول خطوط در واحد خام\n5، 12", "لایهٔ first\n1", "لایهٔ second\n1",
      "نامشخص (UNKNOWN)", "(0, 0, 0) تا (3, 4, 12)",
    ]) assert.ok(metrics.includes(expected), metrics);
    assert.equal(await page.locator("#preview line:visible").count(), 1);
    assert.equal(await page.locator("#preview circle:visible").count(), 1);
    await mkdir("browser-evidence", { recursive: true });
    await page.screenshot({ path: "browser-evidence/dxf-window.png", fullPage: true });
    const verifyDownloads = async (inputPath) => {
      const downloads = {};
      for (const name of [
        "dxf-analysis.json", "dxf-input-manifest.json", "dxf-analysis-manifest.json",
      ]) {
        const pending = page.waitForEvent("download");
        await page.locator('#downloads a[download="' + name + '"]').click();
        const download = await pending;
        assert.equal(download.suggestedFilename(), name);
        assert.equal(await download.failure(), null);
        downloads[name] = await readFile(await download.path());
      }
      const reportBytes = downloads["dxf-analysis.json"];
      const report = JSON.parse(reportBytes);
      const input = JSON.parse(downloads["dxf-input-manifest.json"]);
      const output = JSON.parse(downloads["dxf-analysis-manifest.json"]);
      assert.equal(report.status, "DXF_ANALYSIS_OK");
      assert.deepEqual(report.source_artifact, input);
      assert.deepEqual(output.source_artifact_ids, [input.artifact_id]);
      assert.equal(output.sha256_hex, digest(reportBytes));
      assert.equal(output.size_bytes, reportBytes.length);
      assert.equal(input.sha256_hex, digest(await readFile(inputPath)));
      console.log("Three browser downloads verified; report SHA-256 " + output.sha256_hex);
    };
    await verifyDownloads(fixture);
    await page.locator("#file").setInputFiles({
      name: "broken.dxf", mimeType: "application/octet-stream", buffer: Buffer.from("bad"),
    });
    const badResponse = page.waitForResponse((response) => response.url().endsWith("/analyze"));
    await page.locator("#submit").click();
    assert.equal((await badResponse).status(), 400);
    await page.getByText("نام فایل یا محتوای DXF معتبر نیست.").waitFor();
    assert.equal(await page.locator("#results").isVisible(), false);
    const badRequest = await page.evaluate(async () => {
      const response = await fetch("/analyze", {
        method: "POST", headers: {"X-CSRF-Token": "invalid"}, body: "bad",
      });
      return [response.status, (await response.json()).error];
    });
    assert.deepEqual(badRequest, [403, "توکن درخواست معتبر نیست. صفحه را تازه کنید."]);
    await page.locator("#file").setInputFiles(fixture);
    await page.locator("#submit").click();
    await page.locator("#results").waitFor({ state: "visible" });
    const rectangle = "gateway/fixtures/rectangle-r2000.dxf";
    await page.locator("#file").setInputFiles(rectangle);
    await page.locator("#submit").click();
    await page.locator("#results").waitFor({ state: "visible" });
    const polygonMetrics = await page.locator("#metrics").innerText();
    for (const expected of [
      "تعداد LINE\n0", "Polyline باز\n1", "Polyline بسته\n1", "محیط شکل 1\n14",
      "مساحت شکل 1 در واحد خام مربع\n12", "نامشخص (UNKNOWN)",
    ]) assert.ok(polygonMetrics.includes(expected), polygonMetrics);
    assert.equal(await page.locator("#preview").isVisible(), true);
    const segments = await page.locator("#preview line").evaluateAll((lines) =>
      lines.map((line) => {
        const style = getComputedStyle(line);
        return [line.getTotalLength(), style.stroke, parseFloat(style.strokeWidth)];
      })
    );
    assert.equal(segments.length, 6);
    for (const [length, stroke, width] of segments) {
      assert.ok(Number.isFinite(length) && length > 0);
      assert.notEqual(stroke, "none");
      assert.ok(width > 0);
    }
    await page.screenshot({ path: "browser-evidence/dxf-polylines.png", fullPage: true });
    await verifyDownloads(rectangle);
    console.log("PASS: rectangle perimeter 14, area 12, open path and six SVG segments.");
    const fixtureReview = "gateway/fixtures/dimension-line-crosscheck-r2000.dxf";
    await page.locator("#file").setInputFiles(fixtureReview);
    await page.locator("#submit").click();
    await page.locator("#review").waitFor({state: "visible"});
    await page.locator("#review-submit").click();
    await page.getByText("بررسی انجام شد.", {exact: true}).waitFor();
    for (const [status, count] of Object.entries({
      CANDIDATE_CONSISTENT: 2, CANDIDATE_DISCREPANCY: 1,
      MULTIPLE_CANDIDATES: 1, NO_CANDIDATE: 1, NOT_EVALUATED: 2,
    })) assert.equal(await page.locator('#findings [data-status="' + status + '"]').count(), count);
    const difference = page.locator('[data-status="CANDIDATE_DISCREPANCY"]');
    assert.match(await difference.innerText(), /DIMENSION: 5\.04/);
    assert.match(await difference.innerText(), /LINE: 5 · اختلاف: 0\.04/);
    assert.match(await page.locator("#findings").innerText(), /متن دستی نیازمند بررسی: 999/);
    assert.equal(await page.locator('[data-status="MULTIPLE_CANDIDATES"] button').count(), 2);
    await difference.locator("button").click();
    assert.equal(await page.locator('#preview [data-line-index="2"].selected').count(), 1);
    await page.screenshot({path: "browser-evidence/dxf-dimension-review.png", fullPage: true});
    const downloaded = {};
    for (const name of ["dxf-crosscheck.json", "dxf-input-manifest.json", "dxf-crosscheck-manifest.json"]) {
      const pending = page.waitForEvent("download");
      await page.locator('#review-downloads a[download="' + name + '"]').click();
      const download = await pending;
      assert.equal(download.suggestedFilename(), name);
      assert.equal(await download.failure(), null);
      downloaded[name] = await readFile(await download.path());
    }
    const reviewBytes = downloaded["dxf-crosscheck.json"];
    const source = JSON.parse(downloaded["dxf-input-manifest.json"]);
    const manifest = JSON.parse(downloaded["dxf-crosscheck-manifest.json"]);
    assert.equal(manifest.sha256_hex, digest(reviewBytes));
    assert.equal(manifest.size_bytes, reviewBytes.length);
    assert.deepEqual(manifest.source_artifact_ids, [source.artifact_id]);
    assert.deepEqual(JSON.parse(reviewBytes).source_artifact, source);
    const bytes = await readFile(fixtureReview);
    assert.equal(source.sha256_hex, digest(bytes));
    assert.equal(source.size_bytes, bytes.length);
    const rejected = await page.evaluate(async ({bytes, digest}) => {
      const {csrf} = await (await fetch("/session")).json();
      const headers = {
        "Content-Type": "application/octet-stream", "X-CSRF-Token": csrf,
        "X-DXF-Filename": "706c616e2e647866", "X-Input-SHA256": digest,
        "X-Association-Tolerance": "-1", "X-Measurement-Tolerance": "0.005",
      };
      return (await fetch("/crosscheck", {method: "POST", headers, body: new Uint8Array(bytes)})).status;
    }, {bytes: [...bytes], digest: source.sha256_hex});
    assert.equal(rejected, 400);
    await page.locator("#submit").click();
    await page.locator("#review").waitFor({state: "visible"});
    assert.equal(await page.locator("#findings li").count(), 0);
    await page.locator("#review-submit").click();
    await page.getByText("بررسی انجام شد.", {exact: true}).waitFor();
    await page.locator("#file").setInputFiles(fixture);
    assert.equal(await page.locator("#review").isVisible(), false);
    await page.locator("#submit").click();
    await page.locator("#review").waitFor({state: "visible"});
    assert.equal(await page.locator("#review-downloads a").count(), 0);
    console.log("PASS: findings, SVG selection, three linked downloads, invalid tolerance and reset.");
    await page.goto(base + "/studio");
    await page.locator("#sample").click();
    await page.getByText("architecture: 4 · structure: 4", {exact:true}).waitFor();
    const external = [];
    page.on("request", request => {
      if (/^https?:/.test(request.url()) && !request.url().startsWith(base + "/")) {
        external.push(request.url());
      }
    });
    for (const role of ["architecture", "structure"]) {
      await page.locator("#show-" + role).click();
      await page.locator("#cad-mode").click();
      await page.getByText("نمای CAD · MLightCAD", {exact:true}).waitFor({timeout:25000});
      await page.locator("#cad-view canvas").first().waitFor({state:"visible"});
      assert.ok(await page.locator("#cad-view canvas").first().evaluate(c => c.width > 100 && c.height > 100));
      await page.screenshot({path:"browser-evidence/cad-" + role + ".png", fullPage:true});
      const native = page.locator("#cad-view");
      await native.getByRole("button", {name:"Layer Manager", exact:true}).click();
      await native.getByText(role === "architecture" ? "ARCH_COL" : "STRUCT_COL", {exact:true}).first().waitFor();
      await native.getByRole("button", {name:"Layer Manager", exact:true}).click();
      await native.getByRole("button", {name:"Pan", exact:true}).click();
      const canvas = native.locator("canvas").first();
      const box = await canvas.boundingBox();
      const before = await canvas.screenshot();
      await page.mouse.move(box.x + box.width / 2, box.y + box.height / 2);
      await page.mouse.down();
      await page.mouse.move(box.x + box.width / 2 + 45, box.y + box.height / 2 + 25, {steps:5});
      await page.mouse.up();
      assert.notDeepEqual(await canvas.screenshot(), before);
      const panned = await canvas.screenshot();
      await page.mouse.wheel(0, -300);
      assert.notDeepEqual(await canvas.screenshot(), panned);
      await native.getByRole("button", {name:"Select", exact:true}).click();
    }
    await page.locator("#analytic-mode").click();
    await page.reload();
    await page.locator("#sample").click();
    await page.getByText("architecture: 4 · structure: 4", {exact:true}).waitFor();
    await page.route("**/cad/viewer.js", route => route.abort());
    await page.locator("#cad-mode").click();
    await page.getByText("نمای CAD در دسترس نیست؛ نمای تحلیلی نمایش داده شد.", {exact:true}).waitFor();
    await page.locator("#map polygon").first().waitFor();
    await page.unroute("**/cad/viewer.js");
    assert.deepEqual(external, []);
    await page.locator("#unit").press("Tab");
    await page.locator("#compare").click();
    await page.getByText("مقایسه انجام شد.", {exact:true}).waitFor();
    for (const status of ["MATCH","POSITION_DISCREPANCY","SIZE_DISCREPANCY","NO_MATCH"]) {
      assert.equal(await page.locator('#findings [data-status="' + status + '"]').count(), 1);
    }
    assert.equal(await page.locator("#map polygon").count(), 7);
    await page.locator('[data-status="POSITION_DISCREPANCY"]').click();
    assert.equal(await page.locator("#map .selected").count(), 2);
    const ask = async (question, expected, status = "ANSWERED") => {
      await page.locator("#question").fill(question);
      await page.locator("#chat button").click();
      await page.locator("#answer p").waitFor();
      assert.equal(await page.locator("#answer").getAttribute("data-status"), status);
      assert.ok((await page.locator("#answer p").innerText()).includes(expected));
    };
    await ask("این نقشه چند ستون معرفی‌شده دارد؟", "4 محدوده");
    await ask("کدام ستون‌های معماری و سازه اختلاف موقعیت دارند؟", "50");
    await ask("بزرگ‌ترین جابه‌جایی مرکز ستون‌ها چقدر است؟", "50");
    await ask("ابعاد ستون متفاوت در دو نقشه چقدر است؟", "500 × 700");
    await ask("این اختلاف از کدام فایل و Layer و Handle استخراج شده؟", "architecture.dxf");
    await page.screenshot({path:"browser-evidence/drawing-assistant.png", fullPage:true});
    await page.locator("#answer button").first().click();
    await ask("همان ستون را روی نقشه نشان بده", "شاهد انتخاب‌شده");
    await page.locator('[data-status="MATCH"]').click();
    await ask("مساحت مستطیل بسته انتخاب‌شده چقدر است؟", "240000");
    await ask("آیا این سازه در برابر زلزله ایمن است؟", "سیستم باربر", "NOT_EVALUATED");
    const artifacts = {};
    for (const name of ["column-crosscheck.json","column-crosscheck-manifest.json"]) {
      const event = page.waitForEvent("download");
      await page.locator('#downloads a[download="' + name + '"]').click();
      const download = await event;
      artifacts[name] = await readFile(await download.path());
    }
    const comparisonBytes = artifacts["column-crosscheck.json"];
    const comparisonManifest = JSON.parse(artifacts["column-crosscheck-manifest.json"]);
    assert.equal(comparisonManifest.sha256_hex, digest(comparisonBytes));
    assert.equal(comparisonManifest.size_bytes, comparisonBytes.length);
    for (const role of ["architecture","structure"]) {
      const bytes = await readFile("gateway/fixtures/" + role + "-columns-r2000.dxf");
      assert.equal(comparisonManifest.sources[role].sha256_hex, digest(bytes));
    }
    await page.locator("#dimension-sample").check();
    await page.getByText(/architecture: UNKNOWN/).waitFor();
    assert.equal(await page.locator("#answer p").count(), 0);
    await ask("در کدام اندازه‌گذاری متن دستی با هندسه متفاوت است؟", "999");
    assert.equal(await page.locator("#ai").innerText(), "AI_UNAVAILABLE");
    assert.deepEqual(errors, []);
    console.log("PASS: studio overlay, eight questions, focus, comparison downloads and stale selection reset.");
    const studioRejections = await page.evaluate(async () => {
      const {csrf} = await (await fetch("/session")).json();
      const send = (token, body) => fetch("/studio-api", {
        method: "POST", headers: {"Content-Type":"application/json", "X-CSRF-Token":token}, body,
      }).then(result => result.status);
      return [await send("invalid", "{}"), await send(csrf, "{")];
    });
    assert.deepEqual(studioRejections, [403, 400]);
    assert.deepEqual(errors, []);
    console.log("PASS: RTL, metrics, two SVG projections, HTTP 400/403, recovery, zero JS exceptions.");
  } finally {
    await browser.close();
  }
})().catch((error) => { console.error(error); process.exitCode = 1; });
