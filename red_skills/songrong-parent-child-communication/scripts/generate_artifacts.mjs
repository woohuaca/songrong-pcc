import fs from "node:fs/promises";
import path from "node:path";
import { createRequire } from "node:module";
import { fileURLToPath, pathToFileURL } from "node:url";

const scriptDir = path.dirname(fileURLToPath(import.meta.url));
const skillDir = path.resolve(scriptDir, "..");

function parseArgs(argv) {
  const args = {};
  for (let index = 0; index < argv.length; index += 2) {
    const key = argv[index];
    const value = argv[index + 1];
    if (!key?.startsWith("--") || value === undefined) {
      throw new Error("Usage: generate_artifacts.mjs --input case.json --output DIR --node-modules DIR [--chrome PATH]");
    }
    args[key.slice(2)] = value;
  }
  for (const required of ["input", "output", "node-modules"]) {
    if (!args[required]) throw new Error(`Missing --${required}`);
  }
  return args;
}

function assertText(value, name, max = 240) {
  if (typeof value !== "string" || value.trim() === "") {
    throw new Error(`${name} must be a non-empty string`);
  }
  if ([...value].length > max) throw new Error(`${name} exceeds ${max} characters`);
}

function validateInput(data) {
  for (const key of ["case_id", "title", "scene_label", "cover_summary", "issue", "goal", "avoid", "say", "age_strategy", "dialogue_note", "responsibility_note", "observation"]) {
    assertText(data[key], key);
  }
  if (!Number.isInteger(data.age) || data.age < 4 || data.age > 12) {
    throw new Error("age must be an integer from 4 to 12");
  }
  if (!Array.isArray(data.cover_title_lines) || data.cover_title_lines.length < 1 || data.cover_title_lines.length > 3) {
    throw new Error("cover_title_lines must contain 1-3 lines");
  }
  data.cover_title_lines.forEach((line, index) => assertText(line, `cover_title_lines[${index}]`, 14));
  if (!Array.isArray(data.key_points) || data.key_points.length !== 3) throw new Error("key_points must contain exactly 3 items");
  data.key_points.forEach((item, index) => {
    assertText(item.title, `key_points[${index}].title`, 18);
    assertText(item.detail, `key_points[${index}].detail`, 54);
  });
  if (!Array.isArray(data.dialogue) || data.dialogue.length < 2) throw new Error("dialogue must contain at least 2 turns");
  data.dialogue.slice(0, 2).forEach((item, index) => {
    assertText(item.speaker, `dialogue[${index}].speaker`, 8);
    assertText(item.text, `dialogue[${index}].text`, 110);
  });
  for (const phase of ["before", "during", "after"]) {
    assertText(data.sop?.[phase]?.title, `sop.${phase}.title`, 18);
    assertText(data.sop?.[phase]?.detail, `sop.${phase}.detail`, 60);
  }
  if (!Array.isArray(data.schedule_card) || data.schedule_card.length < 3 || data.schedule_card.length > 5) {
    throw new Error("schedule_card must contain 3-5 rows");
  }
  data.schedule_card.forEach((row, index) => {
    for (const key of ["time", "task", "owner"]) assertText(row[key], `schedule_card[${index}].${key}`, 24);
  });
  if (!Array.isArray(data.schedule) || data.schedule.length < 1 || data.schedule.length > 8) {
    throw new Error("schedule must contain 1-8 rows");
  }
  data.schedule.forEach((row, index) => {
    for (const key of ["time", "task", "standard", "reminder", "owner", "reviewer"]) {
      assertText(row[key], `schedule[${index}].${key}`, 42);
    }
  });
  for (const key of ["shared_boundary", "choices", "reminder_phrase", "not_done", "responsibilities"]) {
    assertText(data.communication_sheet?.[key], `communication_sheet.${key}`, 120);
  }
  if (!Array.isArray(data.profile_highlights) || data.profile_highlights.length !== 3) {
    throw new Error("profile_highlights must contain exactly 3 items");
  }
  data.profile_highlights.forEach((item, index) => {
    for (const key of ["label", "title", "detail"]) assertText(item[key], `profile_highlights[${index}].${key}`, 60);
  });
  if (!data.profile || Object.keys(data.profile).length < 1 || Object.keys(data.profile).length > 8) {
    throw new Error("profile must contain 1-8 fields");
  }
}

function escapeHtml(value) {
  return String(value)
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#039;");
}

function stageFor(age) {
  if (age <= 6) return "4-6 岁";
  if (age <= 9) return "7-9 岁";
  return "10-12 岁";
}

function safeId(value) {
  return String(value).toLowerCase().replace(/[^a-z0-9-]+/g, "-").replace(/^-+|-+$/g, "") || "case";
}

function buildHtml(data) {
  const e = escapeHtml;
  const brand = (section, page) => `<div class="songrong-brand"><span>${section}</span><span>${page} / 07</span></div>`;
  const roots = data.key_points.map((item) => `
    <div class="songrong-root-item"><strong>${e(item.title)}</strong><p>${e(item.detail)}</p></div>`).join("");
  const sopRows = [["事前", data.sop.before], ["当下", data.sop.during], ["事后", data.sop.after]].map(([label, item]) => `
    <div class="songrong-sop-step"><span class="phase">${label}</span><strong>${e(item.title)}</strong><p>${e(item.detail)}</p></div>`).join("");
  const scheduleRows = data.schedule_card.map((row) => `
    <div class="songrong-schedule-row"><span class="time">${e(row.time)}</span><span class="task">${e(row.task)}</span><span class="owner">${e(row.owner)}</span></div>`).join("");
  const highlights = data.profile_highlights.map((item) => `
    <div class="songrong-profile-item"><span class="label">${e(item.label)}</span><div><strong>${e(item.title)}</strong><p>${e(item.detail)}</p></div></div>`).join("");
  const titleLines = data.cover_title_lines.map(e).join("<br>");
  const dialogue = data.dialogue.slice(0, 2);
  const status = data.profile_status === "confirmed" ? "已确认写入" : "尚未写入，等待使用者确认";
  const profileTitle = data.profile_status === "confirmed" ? "最新版家庭档案" : "待确认档案更新";
  const profileRows = Object.entries(data.profile).map(([key, value]) => `<tr><th>${e(key)}</th><td>${e(value)}</td></tr>`).join("");
  const scheduleTableRows = data.schedule.map((row) => `<tr><td>${e(row.time)}</td><td>${e(row.task)}</td><td>${e(row.standard)}</td><td>${e(row.reminder)}</td><td>${e(row.owner)}</td><td>${e(row.reviewer)}</td></tr>`).join("");
  const routeIndexes = [0, Math.floor((data.schedule_card.length - 1) / 2), data.schedule_card.length - 1];
  const routeNodes = routeIndexes.map((index) => {
    const row = data.schedule_card[index];
    return `<div class="songrong-route-node">${e(row.owner)}<br>${e(row.task)}</div>`;
  }).join("");

  return {
    "xhs-01-cover": `
      <div class="songrong-page">
        ${brand("松茸亲子沟通工具箱", "01")}
        <p class="songrong-scene">${e(data.scene_label)} · ${e(stageFor(data.age))}</p>
        <h1 class="songrong-title">${titleLines}</h1>
        <p class="songrong-summary">${e(data.cover_summary)}</p>
        <div class="songrong-cover-foot">松茸共生路径 · 家庭协作方案</div>
      </div>
      <div class="songrong-path"><div class="songrong-path-line"></div>${routeNodes}</div>`,
    "xhs-02-understand": `
      <div class="songrong-page">
        ${brand("先理解", "02")}
        <p class="songrong-scene">当前真正卡住的点</p>
        <h2 class="songrong-title">先看发生了什么<br>不急着贴标签</h2>
        <div class="songrong-root-map">${roots}</div>
        <div class="songrong-observation">本次目标：${e(data.goal)}。</div>
      </div>`,
    "xhs-03-say": `
      <div class="songrong-page">
        ${brand("怎么说", "03")}
        <p class="songrong-scene">把评价换成可执行的下一步</p>
        <h2 class="songrong-title">少说评价<br>多说下一步</h2>
        <div class="songrong-say-grid">
          <div class="songrong-say-panel is-avoid"><p class="label">不建议这样说</p><p>“${e(data.avoid)}”</p></div>
          <div class="songrong-say-panel is-say"><p class="label">可以这样说</p><p>“${e(data.say)}”</p></div>
        </div>
        <div class="songrong-age-note">${e(data.age_strategy)}</div>
      </div>`,
    "xhs-04-sop": `
      <div class="songrong-page">
        ${brand("三段 SOP", "04")}
        <p class="songrong-scene">从临时提醒改为可重复的处理路径</p>
        <h2 class="songrong-title">事前说清楚<br>事后只改一步</h2>
        <div class="songrong-sop-path">${sopRows}</div>
        <div class="songrong-responsibility"><strong>家庭分工：</strong>${e(data.responsibility_note)}</div>
      </div>`,
    "xhs-05-dialogue": `
      <div class="songrong-page">
        <div class="songrong-dialogue-head">
          ${brand("真实对话", "05")}
          <h2 class="songrong-title">孩子不同意时<br>下一句这样接</h2>
        </div>
        <div class="songrong-voice songrong-voice-child"><p class="who">${e(dialogue[0].speaker)}</p><p>“${e(dialogue[0].text)}”</p></div>
        <div class="songrong-voice songrong-voice-parent"><p class="who">${e(dialogue[1].speaker)}</p><p>“${e(dialogue[1].text)}”</p></div>
        <div class="songrong-dialogue-note">${e(data.dialogue_note)}</div>
      </div>`,
    "xhs-06-schedule": `
      <div class="songrong-page">
        ${brand("今天怎么排", "06")}
        <p class="songrong-scene">时间、任务和责任人同时写清楚</p>
        <h2 class="songrong-title">责任写进表里</h2>
        <div class="songrong-schedule-table">${scheduleRows}</div>
        <div class="songrong-schedule-note">今天只观察：${e(data.observation)}。</div>
      </div>`,
    "xhs-07-profile": `
      <div class="songrong-page">
        ${brand("下次更准", "07")}
        <p class="songrong-scene">家庭档案 · 只记录对下次有用的信息</p>
        <h2 class="songrong-title">这次只记录<br>真正有用的</h2>
        <div class="songrong-profile-status">${e(status)}</div>
        <div class="songrong-profile-list">${highlights}</div>
        <div class="songrong-profile-question">${data.profile_status === "confirmed" ? "家庭档案卡已按确认内容更新。" : "是否确认更新家庭档案卡？"}</div>
      </div>`,
    "a4-communication": `
      <div class="annex-head"><span class="annex-brand">松茸亲子沟通工具箱</span><span class="annex-code">附表 A</span></div><h1>场景沟通单</h1>
      <table><tr><th>今天只解决</th><td>${e(data.issue)}</td></tr><tr><th>共同边界</th><td>${e(data.communication_sheet.shared_boundary)}</td></tr>
      <tr><th>两个可接受选择</th><td>${e(data.communication_sheet.choices)}</td></tr><tr><th>提醒句</th><td>${e(data.communication_sheet.reminder_phrase)}</td></tr>
      <tr><th>没做到怎么办</th><td>${e(data.communication_sheet.not_done)}</td></tr><tr><th>谁提醒 / 执行 / 复盘</th><td>${e(data.communication_sheet.responsibilities)}</td></tr></table>`,
    "a4-schedule": `
      <div class="annex-head"><span class="annex-brand">松茸亲子沟通工具箱</span><span class="annex-code">附表 B</span></div><h1>每日任务时间表</h1>
      <table><tr><th>时间</th><th>任务</th><th>完成标准</th><th>谁提醒</th><th>谁执行</th><th>谁复盘</th></tr>${scheduleTableRows}</table>
      <div class="observation-row">今天只观察：${e(data.observation)}。</div>`,
    "a4-review": `
      <div class="annex-head"><span class="annex-brand">松茸亲子沟通工具箱 · 三日试行</span><span class="annex-code">附表 C</span></div><h1>晚间复盘单</h1>
      <table><tr><th>日期</th><th>目标做到</th><th>主要任务完成</th><th>边界执行</th><th>情绪恢复</th></tr>
      <tr><td>第 1 天</td><td>□ 是　□ 否</td><td>□</td><td>□</td><td>□</td></tr><tr><td>第 2 天</td><td>□ 是　□ 否</td><td>□</td><td>□</td><td>□</td></tr><tr><td>第 3 天</td><td>□ 是　□ 否</td><td>□</td><td>□</td><td>□</td></tr></table>
      <div class="write-lines"><div class="write-line">今天哪一步有一点用？</div><div class="write-line">哪一步最卡？</div><div class="write-line">明天只调整哪一个步骤？</div></div>`,
    "a4-profile": `
      <div class="annex-head"><span class="annex-brand">松茸亲子沟通工具箱</span><span class="annex-code">家庭档案卡</span></div><h1>${e(profileTitle)}</h1>
      <p class="status-pending">状态：${e(status)}</p><table>${profileRows}</table>`,
  };
}

async function loadModules(nodeModules) {
  const runtimeRequire = createRequire(path.join(path.resolve(nodeModules), "package.json"));
  const load = async (name) => import(pathToFileURL(runtimeRequire.resolve(name)).href);
  const playwrightModule = await load("playwright");
  const artifactModule = await load("@oai/artifact-tool");
  const pdfModule = await load("pdf-lib");
  return {
    chromium: playwrightModule.chromium || playwrightModule.default?.chromium,
    Workbook: artifactModule.Workbook,
    SpreadsheetFile: artifactModule.SpreadsheetFile,
    PDFDocument: pdfModule.PDFDocument || pdfModule.default?.PDFDocument,
  };
}

async function buildWorkbook(data, outputDir, modules) {
  const { Workbook, SpreadsheetFile } = modules;
  const FOREST = "#153D2E";
  const CORAL = "#F05A3F";
  const SUN = "#F4C542";
  const MIST = "#DCEBE5";
  const INK = "#18241E";
  const workbook = Workbook.create();
  const schedule = workbook.worksheets.add("每日时间表");
  schedule.showGridLines = false;
  schedule.freezePanes.freezeRows(4);
  schedule.getRange("A1:F1").merge();
  schedule.getRange("A1").values = [[`松茸亲子沟通工具箱｜${data.title}`]];
  schedule.getRange("A2:F2").merge();
  schedule.getRange("A2").values = [[`本次只观察：${data.observation}`]];
  const rows = [["时间", "任务", "完成标准", "谁提醒", "谁执行", "谁复盘"], ...data.schedule.map((row) => [row.time, row.task, row.standard, row.reminder, row.owner, row.reviewer])];
  const endRow = 3 + rows.length;
  schedule.getRange(`A4:F${endRow}`).values = rows;
  const noteRow = endRow + 2;
  schedule.getRange(`A${noteRow}:F${noteRow}`).merge();
  schedule.getRange(`A${noteRow}`).values = [[`提醒句：${data.communication_sheet.reminder_phrase}`]];
  const responsibilityRow = noteRow + 2;
  schedule.getRange(`A${responsibilityRow}:F${responsibilityRow}`).merge();
  schedule.getRange(`A${responsibilityRow}`).values = [[`家庭分工：${data.responsibility_note}`]];
  schedule.getRange("A1:F1").format = { fill: FOREST, font: { name: "Noto Sans SC", size: 20, color: "#FFFFFF" }, verticalAlignment: "center" };
  schedule.getRange("A1:F1").format.rowHeight = 38;
  schedule.getRange("A2:F2").format = { fill: CORAL, font: { name: "Noto Sans SC", size: 11, color: "#FFFFFF", bold: true }, verticalAlignment: "center" };
  schedule.getRange("A2:F2").format.rowHeight = 26;
  schedule.getRange("A4:F4").format = { fill: MIST, font: { name: "Noto Sans SC", size: 11, color: INK, bold: true }, horizontalAlignment: "center", verticalAlignment: "center", borders: { preset: "doubleBottom", style: "medium", color: FOREST } };
  schedule.getRange(`A5:F${endRow}`).format = { font: { name: "Noto Sans SC", size: 10, color: INK }, verticalAlignment: "center", wrapText: true, borders: { preset: "inside", style: "thin", color: "#BFCBC4" } };
  schedule.getRange(`A5:A${endRow}`).format.font = { name: "IBM Plex Mono", size: 10, color: FOREST, bold: true };
  schedule.getRange(`A${noteRow}:F${noteRow}`).format = { fill: SUN, font: { name: "Noto Sans SC", size: 11, color: INK, bold: true }, wrapText: true };
  schedule.getRange(`A${responsibilityRow}:F${responsibilityRow}`).format = { fill: FOREST, font: { name: "Noto Sans SC", size: 10, color: "#FFFFFF" }, wrapText: true };
  [115, 120, 230, 120, 105, 120].forEach((width, index) => { schedule.getRangeByIndexes(0, index, responsibilityRow, 1).format.columnWidthPx = width; });
  schedule.getRange(`A5:F${endRow}`).format.rowHeight = 38;
  schedule.getRange(`A${noteRow}:F${noteRow}`).format.rowHeight = 34;
  schedule.getRange(`A${responsibilityRow}:F${responsibilityRow}`).format.rowHeight = 34;

  const review = workbook.worksheets.add("三日复盘");
  review.showGridLines = false;
  review.getRange("A1:F1").merge();
  review.getRange("A1").values = [["三日试行复盘"]];
  review.getRange("A3:F7").values = [["日期", "目标做到", "主要任务完成", "边界执行", "情绪恢复", "明天只调整一步"], ["第1天", "□ 是  □ 否", "□", "□", "□", ""], ["第2天", "□ 是  □ 否", "□", "□", "□", ""], ["第3天", "□ 是  □ 否", "□", "□", "□", ""], ["三日小结", "", "", "", "", ""]];
  review.getRange("A1:F1").format = { fill: FOREST, font: { name: "Noto Sans SC", size: 20, color: "#FFFFFF" } };
  review.getRange("A1:F1").format.rowHeight = 38;
  review.getRange("A3:F3").format = { fill: CORAL, font: { name: "Noto Sans SC", size: 10, color: "#FFFFFF", bold: true }, horizontalAlignment: "center", verticalAlignment: "center", wrapText: true };
  review.getRange("A4:F7").format = { font: { name: "Noto Sans SC", size: 10, color: INK }, verticalAlignment: "center", wrapText: true, borders: { preset: "inside", style: "thin", color: "#BFCBC4" } };
  [90, 120, 110, 110, 110, 250].forEach((width, index) => { review.getRangeByIndexes(0, index, 8, 1).format.columnWidthPx = width; });
  review.getRange("A4:F6").format.rowHeight = 38;
  review.getRange("A7:F7").format.rowHeight = 64;

  for (const sheetName of ["每日时间表", "三日复盘"]) {
    const preview = await workbook.render({ sheetName, autoCrop: "all", scale: 1.5, format: "png" });
    const name = sheetName === "每日时间表" ? "xlsx-preview-schedule.png" : "xlsx-preview-review.png";
    await fs.writeFile(path.join(outputDir, name), new Uint8Array(await preview.arrayBuffer()));
  }
  const filename = "songrong-schedule.xlsx";
  const file = await SpreadsheetFile.exportXlsx(workbook);
  await file.save(path.join(outputDir, filename));
  await fs.rm(path.join(outputDir, `${filename}.inspect.ndjson`), { force: true });
  return filename;
}

async function renderVisuals(data, outputDir, modules, chromePath) {
  const template = path.join(skillDir, "assets", "songrong-visual-system.html");
  const htmlById = buildHtml(data);
  const browser = await modules.chromium.launch({ headless: true, executablePath: chromePath || undefined });
  const page = await browser.newPage({ viewport: { width: 1280, height: 900 } });
  await page.goto(pathToFileURL(template).href, { waitUntil: "networkidle" });
  await page.evaluate((content) => {
    for (const [id, html] of Object.entries(content)) document.getElementById(id).innerHTML = html;
  }, htmlById);

  const expectedText = {
    "xhs-01-cover": data.cover_title_lines,
    "xhs-06-schedule": [data.schedule_card[0].task, data.schedule_card.at(-1).owner],
    "xhs-07-profile": [data.profile_highlights[0].title],
    "a4-communication": [data.issue, data.communication_sheet.responsibilities],
    "a4-schedule": [data.schedule[0].task, data.schedule[0].reviewer],
    "a4-review": ["晚间复盘单", "第 3 天"],
    "a4-profile": [Object.values(data.profile)[0]],
  };
  const qa = await page.evaluate(({ ids, expected }) => {
    const layoutIssues = [];
    const missingText = [];
    for (const id of ids) {
      const root = document.getElementById(id);
      const bounds = root.getBoundingClientRect();
      for (const node of root.querySelectorAll("*")) {
        const rect = node.getBoundingClientRect();
        if (rect.width === 0 || rect.height === 0) continue;
        if (rect.left < bounds.left - 1 || rect.top < bounds.top - 1 || rect.right > bounds.right + 1 || rect.bottom > bounds.bottom + 1) {
          layoutIssues.push({ id, tag: node.tagName, className: node.className });
        }
      }
      for (const phrase of expected[id] || []) {
        if (!root.innerText.includes(phrase)) missingText.push({ id, phrase });
      }
    }
    return { layoutIssues, missingText };
  }, { ids: Object.keys(htmlById), expected: expectedText });
  if (qa.layoutIssues.length || qa.missingText.length) {
    await browser.close();
    throw new Error(`Visual QA failed: ${JSON.stringify(qa)}`);
  }

  const posterIds = ["xhs-01-cover", "xhs-02-understand", "xhs-03-say", "xhs-04-sop", "xhs-05-dialogue", "xhs-06-schedule", "xhs-07-profile"];
  const cardFiles = [];
  for (const [index, id] of posterIds.entries()) {
    const filename = `card-${String(index + 1).padStart(2, "0")}.png`;
    await page.locator(`#${id}`).screenshot({ path: path.join(outputDir, filename) });
    cardFiles.push(filename);
  }
  await page.emulateMedia({ media: "print" });
  const pdfFilename = "songrong-annexes-a4.pdf";
  await page.pdf({ path: path.join(outputDir, pdfFilename), printBackground: true, preferCSSPageSize: true });
  await browser.close();
  const pdf = await modules.PDFDocument.load(await fs.readFile(path.join(outputDir, pdfFilename)));
  return { ...qa, cardFiles, pdfFilename, pdfPages: pdf.getPageCount() };
}

async function main() {
  const args = parseArgs(process.argv.slice(2));
  const inputPath = path.resolve(args.input);
  const outputDir = path.resolve(args.output);
  const data = JSON.parse(await fs.readFile(inputPath, "utf8"));
  validateInput(data);
  await fs.mkdir(outputDir, { recursive: true });
  const modules = await loadModules(args["node-modules"]);
  if (!modules.chromium || !modules.Workbook || !modules.SpreadsheetFile || !modules.PDFDocument) {
    throw new Error("Required rendering modules are unavailable");
  }
  const visual = await renderVisuals(data, outputDir, modules, args.chrome);
  if (visual.pdfPages !== 4) throw new Error(`Expected 4 PDF pages, received ${visual.pdfPages}`);
  const workbookFilename = await buildWorkbook(data, outputDir, modules);
  const manifest = {
    status: "passed",
    case_id: safeId(data.case_id),
    visual_system: "songrong-symbiosis-path",
    generated_at: new Date().toISOString(),
    cards: visual.cardFiles.map((filename) => ({ filename, width: 1080, height: 1440 })),
    pdf_pages: visual.pdfPages,
    layout_issues: visual.layoutIssues,
    missing_text: visual.missingText,
    files: { print_pdf: visual.pdfFilename, schedule_xlsx: workbookFilename },
  };
  await fs.writeFile(path.join(outputDir, "manifest.json"), JSON.stringify(manifest, null, 2));
  process.stdout.write(`${JSON.stringify(manifest)}\n`);
}

main().catch((error) => {
  console.error(error.stack || error.message || error);
  process.exitCode = 1;
});
