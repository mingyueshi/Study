const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const course = require('../great-works.json');

function text(value) {
  assert.equal(typeof value, 'string');
  assert.ok(value.trim().length);
}

assert.equal(course.schema_version, 3);
text(course.title);
text(course.intro);
const drawings = fs.readFileSync(path.join(__dirname, '../../static/study_topics/great-works.svg'), 'utf8');
assert.deepEqual(course.works.map(work => work.id), [
  'great-wall', 'grand-canal', 'dujiangyan', 'zhaozhou-bridge', 'forbidden-city', 'hzmb',
]);
assert.equal(course.trails.length, 2);
for (const trail of course.trails) {
  text(trail.name);
  text(trail.question);
  assert.equal(trail.ids.length, 3);
}
assert.deepEqual(course.trails.flatMap(t => t.ids).sort(), course.works.map(w => w.id).sort());
const svgIds = new Set();
const IMAGE_PREFIXES = [
  'https://thumb.wikimedia.org/wikipedia/commons/thumb/',
  'https://upload.wikimedia.org/wikipedia/commons/',
];
for (const work of course.works) {
  const lab = work.lab;
  for (const key of ['title', 'goal', 'question', 'reason', 'swap', 'paper', 'limit']) text(lab[key]);
  for (const key of ['roles', 'hints', 'choices']) {
    assert.equal(lab[key].length, 2);
    lab[key].forEach(text);
    assert.notEqual(lab[key][0], lab[key][1]);
  }
  assert.ok([0, 1].includes(lab.answer));
  assert.ok(lab.actions.length >= 2);
  const keys = new Set();
  for (const [key, label] of lab.actions) {
    assert.match(key, /^[a-z]+$/);
    assert.ok(!keys.has(key));
    keys.add(key);
    text(label);
  }
  const scene = fs.readFileSync(path.join(__dirname, '../../templates/study_topics/works', work.id + '.html'), 'utf8');
  assert.doesNotMatch(scene, /<(?:script|foreignObject|image)\b|https?:\/\//i);
  for (const [, id] of scene.matchAll(/\bid="([^"]+)"/g)) {
    assert.ok(!svgIds.has(id), '总览中的重复 SVG ID ' + id);
    svgIds.add(id);
  }
  const model = require('../../static/study_topics/works/' + work.id + '.js');
  const state = model.initial();
  assert.equal(model.describe(state).solved, false);
  for (const key of keys) {
    const view = model.describe(model.step(state, key));
    text(view.message);
    assert.ok(view.readings.length);
    view.readings.forEach(text);
    for (const action of [...view.pressed || [], ...view.disabled || [], ...Object.keys(view.labels || {})]) {
      assert.ok(keys.has(action), work.id + ' 未登记的按钮 ' + action);
    }
  }
  for (const key of ['name', 'place', 'period', 'question', 'setting', 'solution', 'tradeoff', 'caption', 'task', 'answer']) text(work[key]);
  assert.ok(drawings.includes('<symbol id="' + work.id + '"'));
  assert.equal(work.clues.length, 3);
  for (const clue of work.clues) {
    text(clue.label);
    text(clue.text);
    assert.ok(Number.isInteger(clue.x) && clue.x >= 12 && clue.x <= 348);
    assert.ok(Number.isInteger(clue.y) && clue.y >= 12 && clue.y <= 148);
  }
  assert.ok(work.sources.length);
  for (const source of work.sources) { text(source.label); assert.equal(new URL(source.url).protocol, 'https:'); }
  text(work.related.label);
  assert.match(work.related.route, /^[a-z-]+$/);
  assert.match(work.related.suffix, /^[?#][a-z0-9=-]+$/);
  // 实景照片与图库：维基共享 960px 缩略图，出处指向文件页，入库前逐一验证可达。
  text(work.image);
  assert.ok(IMAGE_PREFIXES.some(prefix => work.image.startsWith(prefix)));
  assert.doesNotMatch(work.image, /\?/);
  assert.ok(work.gallery.length >= 3 && work.gallery.length <= 5);
  for (const item of work.gallery) {
    for (const key of ['src', 'caption', 'page']) text(item[key]);
    assert.ok(IMAGE_PREFIXES.some(prefix => item.src.startsWith(prefix)));
    assert.doesNotMatch(item.src, /\?/);
    assert.equal(new URL(item.page).hostname, 'commons.wikimedia.org');
    assert.match(item.page, /^https:\/\/commons\.wikimedia\.org\/wiki\//);
  }
  // 数字与事实：3-4 条单行短句。
  assert.ok(work.facts.length >= 3 && work.facts.length <= 4);
  for (const fact of work.facts) { text(fact); assert.doesNotMatch(fact, /[\r\n"]/); }
  // 延伸资料：1-4 条外部链接（域名白名单由视图运行时校验）。
  assert.ok(work.resources.length >= 1 && work.resources.length <= 4);
  for (const item of work.resources) {
    for (const key of ['label', 'url', 'note']) text(item[key]);
    assert.equal(new URL(item.url).protocol, 'https:');
  }
}
