import fs from "node:fs/promises";
import path from "node:path";
import { createRequire } from "node:module";
import { fileURLToPath, pathToFileURL } from "node:url";

const scriptDir = path.dirname(fileURLToPath(import.meta.url));

function parseArgs(argv) {
  const args = {};
  for (let index = 0; index < argv.length; index += 2) {
    const key = argv[index];
    const value = argv[index + 1];
    if (!key?.startsWith("--") || value === undefined) {
      throw new Error("Usage: render-launch-cards.mjs --node-modules DIR [--chrome PATH]");
    }
    args[key.slice(2)] = value;
  }
  if (!args["node-modules"]) throw new Error("Missing --node-modules");
  return args;
}

async function loadChromium(nodeModules) {
  const runtimeRequire = createRequire(path.join(path.resolve(nodeModules), "package.json"));
  const module = await import(pathToFileURL(runtimeRequire.resolve("playwright")).href);
  return module.chromium || module.default?.chromium;
}

function validateContent(content) {
  for (const [slug, group] of Object.entries(content)) {
    if (!Array.isArray(group.cards) || group.cards.length === 0) throw new Error(`${slug} has no cards`);
    group.cards.forEach((card, index) => {
      if (!card.title || !card.eyebrow || !card.footer) throw new Error(`${slug} card ${index + 1} is incomplete`);
      if (card.blocks && card.blocks.length > 3) throw new Error(`${slug} card ${index + 1} has too many blocks`);
    });
  }
}

const args = parseArgs(process.argv.slice(2));
const content = JSON.parse(await fs.readFile(path.join(scriptDir, "launch-card-content.json"), "utf8"));
validateContent(content);

const chromium = await loadChromium(args["node-modules"]);
const browser = await chromium.launch({
  headless: true,
  executablePath: args.chrome || undefined,
});
const page = await browser.newPage({ viewport: { width: 1080, height: 1440 }, deviceScaleFactor: 1 });
await page.goto(pathToFileURL(path.join(scriptDir, "assets/songrong-launch-cards.html")).href);

const report = {};
for (const [slug, group] of Object.entries(content)) {
  const output = path.join(scriptDir, slug, "images");
  await fs.mkdir(output, { recursive: true });
  report[slug] = [];
  for (let index = 0; index < group.cards.length; index += 1) {
    const card = group.cards[index];
    await page.evaluate(({ cardData, series, pageIndex, total }) => {
      const root = document.querySelector(".card");
      root.className = `card ${cardData.variant || ""}`.trim();
      if (cardData.quote) root.classList.add("has-quote");
      document.querySelector("#series").textContent = series;
      document.querySelector("#eyebrow").textContent = cardData.eyebrow;
      document.querySelector("#title").textContent = cardData.title;
      document.querySelector("#footer").textContent = cardData.footer;
      document.querySelector("#page-number").textContent = `${String(pageIndex).padStart(2, "0")} / ${String(total).padStart(2, "0")}`;
      const contentNode = document.querySelector("#content");
      contentNode.replaceChildren();
      if (cardData.subtitle) {
        const subtitle = document.createElement("p");
        subtitle.className = "subtitle";
        subtitle.textContent = cardData.subtitle;
        contentNode.append(subtitle);
      }
      if (cardData.blocks) {
        cardData.blocks.forEach((text, blockIndex) => {
          const block = document.createElement("div");
          block.className = "block";
          const number = document.createElement("span");
          number.className = "block-index";
          number.textContent = String(blockIndex + 1).padStart(2, "0");
          const body = document.createElement("p");
          body.className = "block-text";
          body.textContent = text;
          block.append(number, body);
          contentNode.append(block);
        });
      }
      if (cardData.quote) {
        const quote = document.createElement("blockquote");
        quote.className = "quote";
        quote.textContent = cardData.quote;
        contentNode.append(quote);
      }
    }, { cardData: card, series: group.series, pageIndex: index + 1, total: group.cards.length });
    await page.evaluate(() => document.fonts.ready);
    const issues = await page.evaluate(() => {
      const root = document.querySelector(".card");
      const nodes = [...root.querySelectorAll("*")];
      return {
        overflow: root.scrollHeight > root.clientHeight || root.scrollWidth > root.clientWidth,
        outside: nodes.some((node) => {
          const box = node.getBoundingClientRect();
          return box.left < 0 || box.top < 0 || box.right > 1080 || box.bottom > 1440;
        }),
        missing: ["#eyebrow", "#title", "#footer"].some((selector) => !document.querySelector(selector).textContent.trim()),
      };
    });
    const filename = `${String(index + 1).padStart(2, "0")}.png`;
    await page.screenshot({ path: path.join(output, filename) });
    report[slug].push({ filename, width: 1080, height: 1440, ...issues });
  }
}

await browser.close();
await fs.writeFile(path.join(scriptDir, "render-report.json"), `${JSON.stringify(report, null, 2)}\n`);
const issues = Object.values(report).flat().filter((item) => item.overflow || item.outside || item.missing);
if (issues.length) throw new Error(`Layout validation failed: ${JSON.stringify(issues)}`);
console.log(`Rendered ${Object.values(report).flat().length} Songrong launch cards.`);
