// Run with Playwright on a freshly unpacked course, passing the unpacked root as argv[2].
const assert = require('node:assert/strict');
const path = require('node:path');
const fs = require('node:fs');
const {pathToFileURL} = require('node:url');
const {chromium} = require('playwright');

async function main() {
  if (!process.argv[2]) throw Error('请传入包含 book/ 的解压目录');
  const root = path.resolve(process.argv[2]);
  const home = pathToFileURL(path.join(root, 'book/index.html')).href;
  const browser = await chromium.launch({executablePath: process.env.CHROME_BIN || undefined});
  try {
    const ctx = await browser.newContext({offline: true, viewport: {width: 375, height: 820}});
    const page = await ctx.newPage();
    const errors = [];
    page.on('pageerror', e => errors.push(e.message));
    page.on('requestfailed', r => errors.push(r.url()));
    const lab = page.locator('.evidence-lab');
    const feedback = lab.getByRole('status', {includeHidden:true});
    async function enter(chapter, section) {
      await page.goto(home);
      await page.locator('main a[href="chapter-' + chapter + '/index.html#section-' + section + '"]').click();
      assert(await page.locator('#section-' + section).count() === 1);
      assert(await lab.isVisible());
    }
    async function expectFeedback(part) {
      assert((await feedback.innerText()).includes(part), await feedback.innerText());
    }
    async function switchTo(which) {
      await lab.getByRole('combobox').selectOption(String(which));
      assert.equal(await feedback.textContent(), '');
    }
    async function calculate(value, response) {
      await lab.getByRole('spinbutton').fill(String(value));
      await lab.getByRole('button', {name:'核对计算'}).click();
      await expectFeedback(response);
    }
    await enter('01', 2);
    const click = name => lab.getByRole('button', {name, exact:true}).click();
    await click('第 3 行');
    await expectFeedback('发出了请求');
    await click('第 4 行');
    await expectFeedback('对。');
    await switchTo(1);
    await click('第 4 行');
    await expectFeedback('另一层');
    await click('第 6 行');
    await expectFeedback('对。');
    await switchTo(2);
    await click('第 1 行');
    await expectFeedback('会话历史');
    await click('本轮没有这条记录');
    await expectFeedback('对。');

    await enter('12', 1);
    await calculate(304, '起点移到第二行');
    for (const [i, millis] of [37, 25, 90].entries()) {
      await switchTo(i);
      await calculate(millis, '对。');
    }
    await enter('21', 2);
    assert.equal(await lab.locator('tbody tr').count(), 2);
    await calculate(68.16, '每秒词元数');
    await calculate(64.4, '对。');
    await switchTo(1);
    await calculate(64.4, 'baseline');
    await calculate(-0.4, '对。');
    await page.emulateMedia({media:'print'});
    assert.equal(await lab.isVisible(), false);
    assert((await page.locator('main').innerText()).includes('25.256'));
    await page.emulateMedia({media:'screen'});

    await page.goto(home);
    await page.locator('a[href="tryout/index.html"]').click();
    const answers = page.locator('details.answer');
    assert.equal(await answers.count(), 3);
    assert.equal(await page.locator('details[open]').count(), 0);
    for (const [i, expected] of ['call-3', '7073', '97.90'].entries()) {
      await answers.nth(i).locator('summary').click();
      assert((await answers.nth(i).innerText()).includes(expected));
    }
    for (const a of await page.locator('main a').evaluateAll(nodes => nodes.map(n => n.href))) {
      const url = new URL(a);
      assert.equal(url.protocol, 'file:');
      assert(fs.existsSync(require('node:url').fileURLToPath(url)));
    }
    assert.deepEqual(errors, []);
    console.log('断网复核通过：目录跳转、8 组互动条件、错误反馈、纸笔备用题和独立试读单。');
  } finally {
    await browser.close();
  }
}
main().catch(error => { console.error(error); process.exitCode = 1; });
