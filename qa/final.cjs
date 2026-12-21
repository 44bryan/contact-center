const { chromium } = require("playwright")
const fs = require("node:fs")
const dir = process.argv[2] || "after"
const paths = "/ /inbox /calls /contacts /tickets /ai/agents /ai/playground /ai/providers /ai/governance /knowledge /appointments /services /webchat /automation /reports /costs /users /audit /health /backups /settings /account".split(" ")
const findings = {results: [], errors: [], accessibility: []}

async function inspect(page, path, width) {
  const summary = await page.evaluate(async () => {
    const result = await axe.run({
      runOnly: {type: "tag", values: ["wcag2a","wcag2aa","wcag21a","wcag21aa","wcag22aa"]}
    })
    return {
      passed: result.passes.length,
      incomplete: result.incomplete.map(v => v.id),
      violations: result.violations.map(v => ({
        rule: v.id, count: v.nodes.length, target: v.nodes[0].target, detail: v.nodes[0].failureSummary
      }))
    }
  })
  findings.accessibility.push({path, width, ...summary})
  if (summary.violations.length) console.log(path, width, summary.violations)
}

async function sweep(page) {
  page.on("pageerror", e => findings.errors.push([page.url(), e.message]))
  page.on("response", r => {
    if (r.status() >= 400) findings.errors.push([r.url().split("?")[0], r.status()])
  })
  fs.mkdirSync(dir, {recursive: true})
  // Keep application events and suppress reloads from the dev server during the run.
  await page.routeWebSocket("**/*", ws => {
    if (ws.url().includes("/ws")) ws.connectToServer()
    else ws.close()
  })
  await page.goto("http://127.0.0.1:5173")
  await page.waitForSelector("input[type=email]")
  await page.addScriptTag({path: require.resolve("axe-core/axe.min.js")})
  for (const width of [390, 1440]) {
    await page.setViewportSize({width, height: 900})
    await page.screenshot({path: dir + "/login" + width + ".png"})
    await inspect(page, "login", width)
  }
  await page.fill("input[type=email]", "admin@micei.local")
  await page.fill("input[type=password]", process.env.QA_PASS || "ChangeMe-Demo-2026")
  await page.press("input[type=password]", "Enter")
  await page.waitForSelector("input[type=email]", {state: "hidden"})
  await page.waitForSelector("main")
  for (const path of paths) {
    await page.evaluate(path => {
      history.pushState({}, "", path)
      dispatchEvent(new PopStateEvent("popstate"))
    }, path)
    await page.waitForTimeout(430)
    const name = path.slice(1).replace("/", "-") || "dashboard"
    for (const width of [1440,1920,1280,1024,768,390]) {
      await page.setViewportSize({width, height: 900})
      await page.waitForTimeout(width === 1440 ? 270 : 80)
      if ([1440,390].includes(width)) {
        await page.screenshot({path: dir + "/" + name + width + ".png", animations: "disabled"})
        await inspect(page, path, width)
      }
      const data = await page.evaluate(() => [
        location.pathname, document.documentElement.scrollWidth,
        document.querySelector("main")?.innerText.slice(0,40)
      ])
      findings.results.push({path,width,data})
      if (data[0] !== path || data[1] > width || !data[2]) findings.errors.push([path,width,data])
    }
    fs.writeFileSync(dir + "/results.json", JSON.stringify(findings,null,2))
  }
  console.log(findings.results.length, findings.accessibility.length, findings.errors)
  if (findings.errors.length || findings.accessibility.some(a => a.violations.length)) process.exitCode = 1
}

async function run() {
  const browser = await chromium.launch({channel: process.env.BROWSER || "chrome", args: ["--disable-gpu","--disable-background-networking"]})
  try {
    await sweep(await browser.newPage({viewport: {width:1440, height:900}}))
  } finally {
    await browser.close()
  }
}
run()
