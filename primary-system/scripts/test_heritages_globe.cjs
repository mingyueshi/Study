/* 世界文化遗产地球仪前端回归：geo-map 共享数据/几何与专题 JS、sites.json 的契约。
   用「字符串读入 + vm 跑全局」的既有安全模板（同 scripts/test_world_3d.cjs）；
   vendor 用最小桩加载（富桩会走进浏览器专属分支），专题 JS 用无 DOM 桩验证早退。 */
const {test} = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');

const base = path.join(__dirname, '../static/study_topics/geo-map');
const appDir = path.join(__dirname, '../static/heritages');
const dataPath = path.join(__dirname, '../heritages/data/sites.json');

const context = vm.createContext({console, AbortController, URLSearchParams});
context.window = context;
for (const file of ['assets/vendor/three-map.js', 'world-geo.js', 'world-3d-geometry.js']) {
  vm.runInContext(fs.readFileSync(path.join(base, file), 'utf8'), context);
}
const G = context.GMWorld3DGeometry;
const data = JSON.parse(fs.readFileSync(dataPath, 'utf8'));
const sites = data.sites;

test('geo-map 共享层暴露地球仪所需的三件套', () => {
  assert.equal(typeof context.GMThree.WebGLRenderer, 'function');
  assert.equal(typeof context.GMThree.OrbitControls, 'function');
  assert.ok(context.GEO_WORLD_GEO.countries.length >= 150);
  assert.equal(typeof G.sphere, 'function');
  assert.equal(typeof G.unwrap, 'function');
});

test('73 处遗产的坐标经球面换算可往返，误差在容忍范围内', () => {
  assert.equal(sites.length, 73);
  for (const site of sites) {
    const point = G.xyz([site.lng, site.lat]);
    const [lon, lat] = G.lonLat({x: point[0], y: point[1], z: point[2]});
    assert.ok(Math.abs(lon - site.lng) < 1e-6 && Math.abs(lat - site.lat) < 1e-6, site.id);
  }
});

test('等距圆柱纹理坐标把经纬度投进画布，东西边界无缝', () => {
  const width = 3072, height = 1536;
  const px = ([lon, lat]) => [(lon + 180) / 360 * width, (90 - lat) / 180 * height];
  for (const site of sites) {
    const [x, y] = px([site.lng, site.lat]);
    assert.ok(x >= 0 && x <= width && y >= 0 && y <= height, site.id);
  }
  assert.equal(px([-180, 0])[0], 0);
  assert.equal(px([180, 0])[0], width);
});

test('专题 JS 在无 DOM 桩里安全早退，不抛错', () => {
  const stub = {querySelector: () => null, getElementById: () => null};
  for (const file of ['heritages-globe.js', 'heritages-quiz.js']) {
    const own = vm.createContext({console, document: stub, window: stub, URLSearchParams});
    vm.runInContext(fs.readFileSync(path.join(appDir, file), 'utf8'), own);
  }
});

test('竞猜题池与线索不泄露名字，kind 齐备', () => {
  const featured = sites.filter(site => site.depth === 'featured');
  assert.ok(featured.length >= 24);
  const kinds = new Set(sites.map(site => site.kind));
  for (const kind of ['culture', 'nature', 'mixed']) assert.ok(kinds.has(kind));
  for (const site of featured) {
    assert.ok(site.emoji && site.clue && site.clue.length >= 10, site.id);
    assert.ok(!site.clue.includes(site.name), `线索泄露：${site.id}`);
    assert.ok(site.points.length >= 3 && site.protect.length >= 8, site.id);
  }
});

test('中国遗产坐标全部落在中国域，跨国遗产除外', () => {
  for (const site of sites) {
    if (site.country === '中国') {
      assert.ok(site.lat >= 15 && site.lat <= 55 && site.lng >= 70 && site.lng <= 140, site.id);
    }
  }
});
