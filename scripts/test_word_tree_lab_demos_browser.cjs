/* 游客只读。按家谱和编排源分别核对字母对照、朗读及前后步。 */
const assert = require('node:assert/strict');
const playwright = require(process.env.PLAYWRIGHT_MODULE || 'playwright');
const groups = require('../content_sources/word-lab-demos.json').groups;
const trees = require('../content_sources/word-pedigrees.json').trees;
const baseURL = process.argv[2] || 'http://127.0.0.1:8012';
const engine = process.argv[3] || 'chromium';
const lab = '/words/tree/?root=lab';

async function verify(page, group, reduced) {
  const base = group.base;
  await page.goto(lab + '&base=' + base + '&demo=' + base + '#lab-demo');
  const rows = await page.evaluate(() => {
    const demo = document.querySelector('[data-lab-demo]');
    const get = key => demo.querySelector('[data-demo-' + key + ']');
    const rows = [];
    for (const frame of demo.querySelectorAll('[data-demo-frame]')) {
      if (rows.length) get('next').click();
      if (frame.hidden || demo.querySelectorAll('[data-demo-frame]:not([hidden])').length !== 1) throw Error('分步展示');
      const word = frame.querySelector('[data-demo-word]');
      const parent = frame.querySelector('[data-demo-before]');
      const animated = word.getAnimations({subtree: true}).some(a => a.effect.getTiming().duration >= 400);
      frame.querySelector('[data-demo-say]').click();
      for (const el of [document.documentElement, demo, frame, word, parent].filter(Boolean)) {
        if (el.scrollWidth > el.clientWidth + 2) throw Error('横向溢出 ' + el.className);
      }
      rows.push([word.textContent, frame.querySelector('.lab-ipa').textContent, parent?.textContent || '',
        frame.dataset.demoKind, window.spoken.at(-1).text, animated]);
    }
    if (!get('next').disabled) throw Error('末帧');
    get('prev').click();
    if (get('next').disabled) throw Error('上一步');
    get('reset').click();
    if (!get('prev').disabled || get('frame').hidden) throw Error('从头看');
    return rows;
  });
  const tree = trees.find(item => item.id === base);
  const expected = [{word: base, kind: 'base'}, ...group.steps].map(({word, kind}) => {
    const node = tree.nodes.find(item => item.en === word);
    return [word, node.ipa, node.parent, kind, node.speech || node.en, !reduced && word !== base];
  });
  assert.deepEqual(rows, expected, base);
}

(async () => {
  const browser = await playwright[engine].launch();
  try {
    for (const viewport of [{width: 1080, height: 1920}, {width: 1920, height: 1080}]) {
      const reduced = viewport.width === 1080;
      const page = await browser.newPage({baseURL, viewport, reducedMotion: reduced ? 'reduce' : 'no-preference'});
      const errors = [];
      page.on('pageerror', error => errors.push(error.message));
      await page.addInitScript(() => {
        window.spoken = [];
        window.SpeechSynthesisUtterance = class { constructor(text) { this.text = text; } };
        Object.defineProperty(window, 'speechSynthesis', {value: {
          speak: utterance => window.spoken.push(utterance), cancel() {}, getVoices: () => [],
        }});
      });
      await page.goto(lab);
      assert.equal(await page.locator('[data-demo-link]').count(), 30);
      await page.locator('#lab-base').selectOption('know');
      await page.locator('[data-demo-open]').press('Enter');
      await page.locator('[data-lab-demo=know]').waitFor();
      await page.locator('[data-demo-next]').press('Enter');
      assert.equal(await page.locator('[data-demo-word]:visible').textContent(), 'knew');
      await page.locator('[data-demo-say=knew]').click();
      await page.evaluate(() => window.spoken.at(-1).onerror());
      assert.match(await page.locator('[data-demo-status]').innerText(), /暂时无法朗读/);
      await page.locator('#lab-base').selectOption('beauty');
      assert.ok(await page.locator('[data-lab-demo]').isHidden());
      assert.match(await page.locator('[data-demo-open]').getAttribute('href'), /demo=beauty/);
      await page.locator('[data-demo-link=know]').click();
      await page.locator('[data-lab-demo=know]').waitFor();
      assert.equal(await page.locator('#lab-base').inputValue(), 'know');
      for (const group of groups) await verify(page, group, reduced);
      await page.goto(lab + '&base=strong&change=strengthen');
      assert.deepEqual((await page.locator('[data-lab-word]').allTextContents()).map(word => word.trim()), ['strong', 'strength', 'strengthen']);
      assert.deepEqual(errors, []);
      await page.close();
      console.log(engine, viewport.width, '30 组字母演示、分步、朗读及词基切换通过');
    }
    const plain = await browser.newPage({baseURL, javaScriptEnabled: false});
    await plain.goto(lab + '&base=know&demo=know#lab-demo');
    assert.deepEqual(await plain.locator('[data-demo-word]:visible').allTextContents(), ['know', 'knew', 'known']);
    assert.ok(await plain.locator('[data-demo-controls]').isHidden());
    console.log(engine, '无脚本阅读通过');
  } finally {
    await browser.close();
  }
})().catch(error => { console.error(error); process.exitCode = 1; });
