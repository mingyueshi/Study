/* ============================================================
   乐学堂 · 物质实验室 —— 图示库（化学启蒙专属）
   - 纯 SVG 插图，离线可用，打印友好
   - pH 调色卡与反应观察表为内置互动组件
   - 分段观察（溶解/过滤/燃烧）复用 sci-process 播放器
   - 数据里用 fig: 'matter-xxx' / 'process-xxx' 引用
   ============================================================ */
'use strict';

const MatterFigures = (() => {
  const familyData = () => typeof window !== 'undefined' ? window.MatterFamilyData : require('./matter-family-data.js');
  const elementData = () => typeof window !== 'undefined' ? window.MatterElementsData : require('./matter-elements-data.js');
  const INK = '#34384d';
  const MUT = '#73788b';
  const LINE = '#dfe5f0';
  const BLUE = '#4d96ff';
  const RED = '#e25563';
  const GOLD = '#e6b23c';
  const GREEN = '#2fbf71';
  const TEAL = '#157d73';
  const PURPLE = '#8b65c9';
  const ORANGE = '#d97745';
  const SKY = '#2f9bd6';
  const PINK = '#e0526d';

  /* ---------- 小工具 ---------- */
  const txt = (x, y, s, opt = {}) =>
    `<text x="${x}" y="${y}" fill="${opt.fill || INK}" font-size="${opt.fs || 14}"` +
    ` font-weight="${opt.fw || 700}" text-anchor="${opt.anchor || 'middle'}"` +
    (opt.cls ? ` class="${opt.cls}"` : '') + `>${s}</text>`;
  const arrow = (d, color = MUT, width = 3) =>
    `<path d="${d}" fill="none" stroke="${color}" stroke-width="${width}" marker-end="url(#mfig-arrow)"/>`;
  const card = (x, y, w, h, fill, stroke) =>
    `<rect x="${x}" y="${y}" width="${w}" height="${h}" rx="14" fill="${fill}" stroke="${stroke || 'none'}" stroke-width="2"/>`;
  const DEFS = `<defs><marker id="mfig-arrow" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6.5" markerHeight="6.5" orient="auto-start-reverse"><path d="M0,0 L10,5 L0,10 z" fill="${MUT}"/></marker></defs>`;

  /* ---------- 横幅 ---------- */
  const banner = (emoji, name, color) => {
    const light = color + '26';
    return `<svg class="fig-svg" viewBox="0 0 640 110" role="img" aria-label="${name}横幅">` +
      `<rect width="640" height="110" rx="16" fill="${light}"/>` +
      `<circle cx="590" cy="24" r="34" fill="${color}" opacity=".18"/>` +
      `<circle cx="60" cy="88" r="26" fill="${color}" opacity=".14"/>` +
      `<circle cx="530" cy="86" r="10" fill="${color}" opacity=".2" class="mt-float"/>` +
      `<circle cx="118" cy="30" r="7" fill="${color}" opacity=".22" class="mt-float mt-d2"/>` +
      `<text x="56" y="72" font-size="52">${emoji}</text>` +
      txt(124, 66, name, {fill: color, fs: 30, fw: 900, anchor: 'start'}) + '</svg>';
  };
  const bannerMu1 = () => banner('🌡️', '三态进阶 · 六条变化路', SKY);
  const bannerMu2 = () => banner('🧂', '溶解分离 · 把东西请回来', TEAL);
  const bannerMu3 = () => banner('🥬', '酸碱显色 · 让颜色当裁判', PURPLE);
  const bannerMu4 = () => banner('⚗️', '反应观察 · 新物质出现了吗', ORANGE);
  const bannerMu5 = () => banner('🔬', '元素探秘 · 原子和元素', PINK);

  /* ================= 第一实验室 ================= */

  /* 状态变化的六条路 */
  const sixChanges = () => {
    const box = (x, emoji, label) => card(x, 150, 120, 70, '#fff', LINE) +
      `<text x="${x + 60}" y="186" font-size="26" text-anchor="middle">${emoji}</text>` +
      txt(x + 60, 210, label);
    return `<svg class="fig-svg" viewBox="0 0 640 340" role="img" aria-label="固液气三态之间的六条变化路">` + DEFS +
      box(40, '🧊', '固态（冰）') + box(260, '💧', '液态（水）') + box(480, '💨', '气态（水蒸气）') +
      arrow('M100 152Q160 106 258 148', ORANGE) + txt(178, 102, '熔化 · 吸热', {fill: ORANGE, fs: 13}) +
      arrow('M258 222Q160 268 102 224', SKY) + txt(178, 284, '凝固 · 放热', {fill: SKY, fs: 13}) +
      arrow('M380 150Q440 104 478 146', ORANGE) + txt(430, 100, '汽化 · 吸热', {fill: ORANGE, fs: 13}) +
      arrow('M478 224Q440 272 382 226', SKY) + txt(430, 288, '液化 · 放热', {fill: SKY, fs: 13}) +
      arrow('M92 146Q300 26 490 146', ORANGE) + txt(292, 40, '升华 · 吸热（不经过液态）', {fill: ORANGE, fs: 13.5}) +
      arrow('M486 230Q300 316 96 230', SKY) + txt(292, 322, '凝华 · 放热（不经过液态）', {fill: SKY, fs: 13.5}) +
      '</svg>';
  };

  /* 谁吸热谁放热 */
  const heatFlow = () => {
    const step = (y, emoji, label) => card(60, y, 150, 62, '#fff', LINE) +
      `<text x="90" y="${y + 40}" font-size="24" text-anchor="middle">${emoji}</text>` +
      txt(112, y + 36, label, {anchor: 'start'});
    const tag = (x, y, s, color) => `<rect x="${x}" y="${y}" width="120" height="30" rx="15" fill="${color}1c"/>` +
      txt(x + 60, y + 21, s, {fill: color, fs: 13});
    return `<svg class="fig-svg" viewBox="0 0 640 340" role="img" aria-label="固液气阶梯：往上吸热，往下放热">` + DEFS +
      step(258, '🧊', '固态（冰）') + step(148, '💧', '液态（水）') + step(38, '💨', '气态（水汽）') +
      arrow('M135 256Q92 200 132 214', ORANGE, 3.5) + arrow('M135 146Q92 90 132 104', ORANGE, 3.5) +
      arrow('M135 212Q92 268 132 254', SKY, 3.5) + arrow('M135 102Q92 148 132 146', SKY, 3.5) +
      txt(40, 130, '吸', {fill: ORANGE, fs: 16}) + txt(40, 240, '放', {fill: SKY, fs: 16}) +
      tag(320, 60, '汽化 · 吸热', ORANGE) + tag(320, 108, '熔化 · 吸热', ORANGE) + tag(320, 156, '升华 · 吸热', ORANGE) +
      tag(320, 204, '液化 · 放热', SKY) + tag(320, 252, '凝固 · 放热', SKY) + tag(320, 300, '凝华 · 放热', SKY) +
      txt(470, 92, '温度不变也吸热：', {anchor: 'start', fs: 13.5}) +
      txt(470, 114, '标准气压下纯冰约 0 ℃', {anchor: 'start', fs: 13.5, fill: MUT}) +
      txt(470, 136, '熔化时继续吸热', {anchor: 'start', fs: 13.5, fill: MUT}) +
      txt(470, 172, '雪融化时', {anchor: 'start', fs: 13.5}) +
      txt(470, 194, '雪从周围吸热', {anchor: 'start', fs: 13.5, fill: MUT}) +
      txt(470, 230, '出汗吹风更凉——', {anchor: 'start', fs: 13.5}) +
      txt(470, 252, '蒸发带走热量', {anchor: 'start', fs: 13.5, fill: MUT}) +
      '</svg>';
  };

  /* 蒸发和沸腾 */
  const evapBoil = () => {
    const beaker = (x, waterTop) => `<path d="M${x} 100V270H${x + 150}V100" fill="none" stroke="#7d93a8" stroke-width="5"/>` +
      `<rect x="${x + 4}" y="${waterTop}" width="142" height="${270 - waterTop - 2}" fill="#bfe3f7"/>` +
      `<line x1="${x + 4}" y1="${waterTop}" x2="${x + 146}" y2="${waterTop}" stroke="#7fb6d8" stroke-width="3"/>`;
    const vapor = x => `<g fill="#9fc9de" opacity=".8"><circle cx="${x + 40}" cy="78" r="5"/><circle cx="${x + 76}" cy="62" r="6"/><circle cx="${x + 110}" cy="76" r="5"/></g>`;
    const bubble = (x, y, r) => `<circle cx="${x}" cy="${y}" r="${r}" fill="none" stroke="#7fb6d8" stroke-width="2.5"/>`;
    return `<svg class="fig-svg" viewBox="0 0 640 340" role="img" aria-label="蒸发与沸腾的比较">` + DEFS +
      beaker(80, 160) + vapor(80) +
      txt(155, 92, '水蒸气不可见', {fs: 12.5, fill: MUT}) +
      txt(155, 128, '蒸发', {fs: 18, fill: TEAL}) + txt(155, 152, '约 30℃', {fs: 13, fill: MUT}) +
      txt(155, 300, '只发生在液体表面', {fs: 13.5}) + txt(155, 322, '不用等到沸点', {fs: 13.5, fill: MUT}) +
      beaker(410, 160) + vapor(410) +
      bubble(470, 240, 8) + bubble(505, 220, 10) + bubble(535, 245, 7) + bubble(488, 195, 9) + bubble(520, 175, 7) +
      txt(485, 128, '沸腾', {fs: 18, fill: ORANGE}) + txt(485, 152, '标准气压下约 100 ℃', {fs: 13, fill: MUT}) +
      txt(485, 300, '内部和表面一起翻滚', {fs: 13.5}) + txt(485, 322, '要达到沸点才持续', {fs: 13.5, fill: MUT}) +
      txt(320, 40, '同样是汽化，两条不同的路', {fs: 16}) +
      txt(320, 64, '高原水不到 100℃ 就开——气压低，沸点低', {fs: 13, fill: MUT}) +
      '</svg>';
  };

  /* 生活现象对号入座 */
  const lifeStates = () => {
    const item = (x, y, emoji, title, route, color) => card(x, y, 290, 120, '#fff', LINE) +
      `<text x="${x + 34}" y="${y + 52}" font-size="30">${emoji}</text>` +
      txt(x + 66, y + 48, title, {anchor: 'start', fs: 16}) +
      `<rect x="${x + 20}" y="${y + 72}" width="250" height="32" rx="16" fill="${color}1c"/>` +
      txt(x + 145, y + 93, route, {fill: color, fs: 13});
    return `<svg class="fig-svg" viewBox="0 0 640 340" role="img" aria-label="四个生活现象的状态变化归属">` +
      item(20, 26, '❄️', '冬夜窗上的冰花', '水蒸气 → 小冰晶 · 凝华', SKY) +
      item(330, 26, '🌫️', '清晨的雾和露水', '水蒸气 → 小水滴 · 液化', TEAL) +
      item(20, 186, '🧊', '干冰舞台「烟雾」', '干冰升华 + 水汽液化', PURPLE) +
      item(330, 186, '🥤', '冰瓶外壁的水珠', '空气水汽遇冷 · 液化', SKY) +
      '</svg>';
  };

  /* ================= 第二实验室 ================= */

  /* 溶质、溶剂与溶液 */
  const solutions = () => {
    const cup = (x, color, emoji, label) => `<path d="M${x} 120V210H${x + 120}V120" fill="none" stroke="#7d93a8" stroke-width="5"/>` +
      `<rect x="${x + 4}" y="150" width="112" height="56" fill="${color}"/>` +
      `<text x="${x + 60}" y="186" font-size="24" text-anchor="middle">${emoji}</text>` +
      txt(x + 60, 238, label, {fs: 14});
    return `<svg class="fig-svg" viewBox="0 0 640 340" role="img" aria-label="少量盐溶于水，油和水静置后分层">` + DEFS +
      cup(50, '#f3f6f9', '🧂', '食盐（溶质）') + cup(250, '#a5d5ee', '💧', '水（溶剂）') + cup(460, '#c2dfee', '🥛', '盐水（溶液）') +
      arrow('M176 166H240', MUT) + arrow('M376 166H448', MUT) +
      txt(170, 270, '＋', {fs: 20}) + txt(414, 270, '＝', {fs: 20}) +
      txt(320, 300, '这里的盐水均匀，条件不变时食盐不会自己沉底', {fs: 14.5}) +
      `<rect x="90" y="304" width="460" height="28" rx="14" fill="#fdeaea"/>` +
      txt(320, 323, '对比油和水，静置一段时间后能看见两层', {fs: 13, fill: '#a4453f'}) +
      '</svg>';
  };

  /* 蒸发结晶 */
  const evaporate = () => `<svg class="fig-svg" viewBox="0 0 640 340" role="img" aria-label="模拟盐水中的水分蒸发，食盐结晶">` + DEFS +
    `<path d="M220 150h200l-24 96q-2 14-18 14H262q-16 0-18-14Z" fill="#e8edf4" stroke="#7d93a8" stroke-width="4"/>` +
    `<rect x="248" y="168" width="144" height="66" fill="#c2dfee"/>` +
    `<circle cx="290" cy="226" r="6" fill="#fff" stroke="#9fb0c0" stroke-width="2"/>` +
    `<circle cx="318" cy="230" r="5" fill="#fff" stroke="#9fb0c0" stroke-width="2"/>` +
    `<circle cx="346" cy="224" r="6" fill="#fff" stroke="#9fb0c0" stroke-width="2"/>` +
    `<path d="M296 156q-8 -14 0 -26q8 -12 0 -24M340 156q-8 -14 0 -26q8 -12 0 -24" fill="none" stroke="#9fc9de" stroke-width="3"/>` +
    txt(320, 88, '水蒸气跑掉了', {fs: 13, fill: MUT}) +
    txt(320, 316, '屏幕模拟 · 水分逐渐减少，饱和后继续蒸发会析出盐晶体', {fs: 13.5}) +
    txt(90, 190, '盐水', {fs: 15}) + txt(90, 220, '水分蒸发', {fs: 13, fill: MUT}) +
    txt(540, 190, '晶体', {fs: 15, fill: TEAL}) + txt(540, 220, '留下', {fs: 13, fill: MUT}) +
    arrow('M128 176H212', MUT) + arrow('M430 176H506', TEAL) +
    '</svg>';

  /* ================= 第三实验室 ================= */

  /* 生活中的酸和碱 */
  const acidBaseLife = () => {
    const chip = (x, y, emoji, label) => `<rect x="${x}" y="${y}" width="250" height="44" rx="12" fill="#fff" stroke="${LINE}"/>` +
      `<text x="${x + 24}" y="${y + 30}" font-size="20" text-anchor="middle">${emoji}</text>` +
      txt(x + 130, y + 29, label, {fs: 13.5, anchor: 'middle'});
    return `<svg class="fig-svg" viewBox="0 0 640 340" role="img" aria-label="生活里的酸性和碱性物品">` +
      `<rect x="20" y="20" width="290" height="300" rx="16" fill="#fdecec"/>` +
      `<rect x="330" y="20" width="290" height="300" rx="16" fill="#e8f1fd"/>` +
      txt(165, 54, '酸性 🍋', {fill: RED, fs: 17}) + txt(475, 54, '碱性 🧼', {fill: BLUE, fs: 17}) +
      chip(40, 74, '🍋', '柠檬汁 · pH 约 2') + chip(40, 126, '🍶', '白醋 · pH 约 3') + chip(40, 178, '🥛', '酸奶 · 乳酸') +
      chip(350, 74, '🥄', '小苏打水 · 偏碱性') + chip(350, 126, '🧼', '肥皂水 · pH 约 9～10') + chip(350, 178, '🧽', '有些清洁剂碱性很强') +
      txt(165, 260, '图中数值仅为示例', {fs: 13, fill: '#a4453f'}) +
      txt(165, 286, '浓度不同，读数会变化', {fs: 13, fill: '#a4453f'}) +
      txt(475, 260, '只看屏幕上的资料', {fs: 13, fill: '#2b5f8f'}) +
      txt(475, 286, '不要接触或混合清洁剂', {fs: 13, fill: '#2b5f8f'}) +
      txt(320, 336, '只看模拟结果，不尝、不摸、不凑近闻', {fs: 14}) +
      '</svg>';
  };

  /* 指示剂 */
  const indicator = () => {
    const cupShow = (x, color, title, sub, emoji) => `<path d="M${x} 110V230H${x + 150}V110" fill="none" stroke="#7d93a8" stroke-width="5"/>` +
      `<rect x="${x + 4}" y="146" width="142" height="80" fill="${color}"/>` +
      `<text x="${x + 75}" y="196" font-size="26" text-anchor="middle">${emoji}</text>` +
      txt(x + 75, 262, title, {fs: 15.5}) + txt(x + 75, 288, sub, {fs: 13, fill: MUT});
    return `<svg class="fig-svg" viewBox="0 0 640 340" role="img" aria-label="紫甘蓝汁遇酸变红、中性紫色、遇碱蓝绿">` +
      txt(320, 44, '紫甘蓝汁裁判的三种哨声', {fs: 17}) +
      cupShow(50, '#d3626b', '遇酸 → 变红', '柠檬汁、白醋', '🔴') +
      cupShow(245, '#a67cc8', '中性 → 保持紫', '纯水（约 25 ℃）', '🟣') +
      cupShow(440, '#4fae9e', '偏碱 → 蓝或绿', '肥皂水、小苏打水', '🟢') +
      txt(320, 318, '换用石蕊，变色范围也会改变', {fs: 14}) +
      txt(320, 336, '颜色只能大致判断酸碱范围，精确读数要靠仪器', {fs: 13, fill: MUT}) +
      '</svg>';
  };

  /* 中和反应 */
  const neutralize = () => {
    const drop = (x, color) => `<circle cx="${x}" cy="120" r="34" fill="${color}"/>`;
    return `<svg class="fig-svg" viewBox="0 0 640 340" role="img" aria-label="酸与碱反应的一个例子，结果还取决于种类和用量">` + DEFS +
      drop(140, '#f2b7bc') + drop(500, '#a9c8ea') +
      txt(140, 126, '酸', {fs: 18, fill: '#a4453f'}) + txt(500, 126, '碱', {fs: 18, fill: '#2b5f8f'}) +
      arrow('M186 120H262', MUT) + arrow('M454 120H378', MUT) +
      card(288, 78, 66, 84, '#d9ecd4', GREEN) +
      txt(321, 116, '盐', {fs: 16}) + txt(321, 140, '＋水', {fs: 13}) +
      txt(320, 208, '图中只展示一种情况，酸和碱反应生成盐和水', {fs: 15}) +
      `<rect x="60" y="236" width="520" height="84" rx="14" fill="#f4f8fd"/>` +
      txt(90, 266, '相同体积的两杯溶液，中和后一定是中性吗？', {anchor: 'start', fs: 13.5}) +
      txt(90, 292, '还要看溶质的种类、浓度和能反应的量，实际结果需要测量。', {anchor: 'start', fs: 13.5, fill: MUT}) +
      txt(90, 312, '只观察屏幕模拟，不自行混合。', {anchor: 'start', fs: 13.5, fill: MUT}) +
      '</svg>';
  };

  /* ================= 第四实验室 ================= */

  /* 物理变化 vs 化学变化 */
  const changeCompare = () => {
    const row = (x, y, emoji, text) => `<text x="${x + 16}" y="${y + 14}" font-size="15">${emoji}</text>` +
      txt(x + 40, y + 18, text, {anchor: 'start', fs: 13});
    return `<svg class="fig-svg" viewBox="0 0 640 340" role="img" aria-label="物理变化与化学变化的比较">` +
      `<rect x="20" y="20" width="290" height="300" rx="16" fill="#eef7f3"/>` +
      `<rect x="330" y="20" width="290" height="300" rx="16" fill="#fdf1ea"/>` +
      txt(165, 56, '物理变化', {fill: TEAL, fs: 18}) + txt(475, 56, '化学变化', {fill: ORANGE, fs: 18}) +
      txt(165, 84, '没有新物质', {fs: 13, fill: MUT}) + txt(475, 84, '诞生了新物质', {fs: 13, fill: MUT}) +
      row(30, 110, '🧊', '冰化成水——还是水') + row(30, 146, '🍬', '糖溶进水——还在水里') + row(30, 182, '📄', '纸折成飞机——还是纸') + row(30, 218, '⚡', '灯丝发光发热——没变新物质') +
      row(340, 110, '⚙️', '铁生锈——变成铁锈') + row(340, 146, '🔥', '蜡充分燃烧生成二氧化碳和水') + row(340, 182, '🍶', '醋＋小苏打——冒出二氧化碳') + row(340, 218, '🍬', '苹果切面变褐——生成新物质') +
      `<rect x="40" y="248" width="250" height="30" rx="15" fill="#dcefe6"/>` +
      txt(165, 268, '形态、位置、状态在变', {fs: 12.5, fill: TEAL}) +
      `<rect x="350" y="248" width="250" height="30" rx="15" fill="#fbe3d3"/>` +
      txt(475, 268, '生成了与原来不同的物质', {fs: 12.5, fill: '#a4502b'}) +
      txt(320, 312, '判断标准只有一个：有没有新物质诞生', {fs: 14.5}) +
      txt(320, 332, '只看屏幕模拟 · 蜡熔化是物理变化，蜡燃烧是化学变化', {fs: 12.5, fill: MUT}) +
      '</svg>';
  };

  /* 醋与小苏打 */
  const vinegarSoda = () => `<svg class="fig-svg" viewBox="0 0 640 340" role="img" aria-label="模拟醋与小苏打反应冒出气泡">` + DEFS +
    `<path d="M120 90V270H300V90" fill="none" stroke="#7d93a8" stroke-width="5"/>` +
    `<rect x="124" y="170" width="172" height="96" fill="#e9e4c2"/>` +
    `<g fill="#fff" stroke="#c9c39a" stroke-width="2">` +
    '<circle cx="160" cy="240" r="8"/><circle cx="196" cy="230" r="11"/><circle cx="234" cy="242" r="8"/><circle cx="266" cy="228" r="9"/><circle cx="178" cy="210" r="7"/><circle cx="214" cy="204" r="9"/><circle cx="248" cy="212" r="6"/></g>' +
    `<path d="M330 60h150l-20 34h-110Z" fill="#e9e4c2" stroke="#b0a884" stroke-width="2"/>` +
    arrow('M405 96Q400 130 380 168', MUT) +
    txt(405, 48, '白醋（酸）', {fs: 14}) +
    txt(210, 76, '小苏打', {fs: 14}) +
    txt(210, 300, '观察到气泡', {fs: 14.5, fill: '#a4453f'}) +
    txt(210, 322, '反应生成了二氧化碳', {fs: 13, fill: MUT}) +
    `<rect x="380" y="150" width="220" height="120" rx="14" fill="#fff" stroke="${LINE}"/>` +
    txt(490, 180, '屏幕模拟', {anchor: 'middle', fs: 14, fill: ORANGE}) +
    txt(396, 206, '· 只观察，不动手混合', {anchor: 'start', fs: 13}) +
    txt(396, 228, '· 气体从敞口杯逸出', {anchor: 'start', fs: 13}) +
    txt(396, 250, '· 气体种类要另找证据', {anchor: 'start', fs: 13}) +
    '</svg>';

  /* 铁生锈 */
  const rust = () => {
    const tube = (x, fill, label, sub, rusty, color) => `<rect x="${x}" y="80" width="90" height="170" rx="14" fill="${fill}" stroke="#7d93a8" stroke-width="3"/>` +
      (rusty ? `<circle cx="${x + 30}" cy="${140 + rusty * 18}" r="7" fill="#b06a3b"/><circle cx="${x + 58}" cy="${150 + rusty * 14}" r="6" fill="#b06a3b"/><circle cx="${x + 44}" cy="${126 + rusty * 16}" r="5" fill="#c97a45"/>` : '') +
      `<rect x="${x + 12}" y="228" width="20" height="10" rx="3" fill="#8a939e"/>` +
      txt(x + 45, 62, label, {fs: 13.5, fill: color}) + txt(x + 45, 278, sub, {fs: 12.5, fill: MUT});
    return `<svg class="fig-svg" viewBox="0 0 640 340" role="img" aria-label="三支试管比较铁钉生锈条件">` +
      txt(320, 40, '模拟三枚相同铁钉在不同环境中的变化', {fs: 16}) +
      tube(70, '#f3ede2', '① 干燥空气', '短时间内锈斑不明显', 0, TEAL) +
      tube(280, '#cfe8f5', '② 清水浸泡', '可能长出锈点', 2, ORANGE) +
      tube(490, '#dbe9f7', '③ 盐水浸泡', '通常更快出现锈斑', 4, '#a4453f') +
      `<rect x="60" y="296" width="520" height="36" rx="14" fill="#fdeaea"/>` +
      txt(320, 320, '防锈＝拆条件：刷漆、涂油、保持干燥；铁锈疏松，保护不了里面的铁', {fs: 13, fill: '#a4453f'}) +
      '</svg>';
  };

  /* ================= 第五实验室 ================= */

  /* 东西由什么组成 */
  const madeOf = () => `<svg class="fig-svg" viewBox="0 0 640 340" role="img" aria-label="水分子由两个氢原子和一个氧原子组成">` + DEFS +
    card(40, 110, 170, 120, '#e8f4fb', '#bfdcf0') +
    txt(125, 160, '一杯水', {fs: 16}) + txt(125, 190, 'H₂O', {fs: 20, fill: SKY}) +
    arrow('M216 170H276', MUT) +
    `<circle cx="340" cy="170" r="34" fill="#e25563"/>` + txt(340, 176, 'O', {fs: 18, fill: '#fff'}) +
    `<circle cx="294" cy="134.4" r="20" fill="#fff" stroke="#8497a9" stroke-width="2.5"/>` + txt(294, 140, 'H', {fs: 13}) +
    `<circle cx="386" cy="134.4" r="20" fill="#fff" stroke="#8497a9" stroke-width="2.5"/>` + txt(386, 140, 'H', {fs: 13}) +
    txt(340, 232, '1 个水分子', {fs: 14}) +
    txt(340, 258, '2 个氢原子 ＋ 1 个氧原子', {fs: 13, fill: MUT}) +
    `<rect x="470" y="110" width="150" height="120" rx="14" fill="#fdf1ea"/>` +
    txt(545, 146, '元素是原子的种类', {fs: 14.5, fill: ORANGE}) +
    txt(545, 174, '100 多种元素', {fs: 13}) +
    txt(545, 198, '搭出千万种物质', {fs: 13}) +
    txt(320, 314, '化学反应前后，原子的组合变化了，元素的种类不变', {fs: 14}) +
    '</svg>';

  /* 元素符号卡 */
  const symbols = () => {
    const cell = (x, sym, zh, no, latin) => card(x, 100, 92, 110, '#fff', LINE) +
      txt(x + 46, 124, String(no), {fs: 12, fill: MUT, anchor: 'middle'}) +
      txt(x + 46, 162, sym, {fs: 26, fw: 900}) +
      txt(x + 46, 190, zh, {fs: 14}) +
      txt(x + 46, 204, latin, {fs: 9.5, fill: MUT});
    return `<svg class="fig-svg" viewBox="0 0 640 340" role="img" aria-label="六个常见元素符号卡">` +
      cell(28, 'H', '氢', 1, 'hydrogen') + cell(130, 'O', '氧', 8, 'oxygen') + cell(232, 'C', '碳', 6, 'carbon') +
      cell(334, 'Fe', '铁', 26, 'ferrum') + cell(436, 'Na', '钠', 11, 'natrium') + cell(538, 'Au', '金', 79, 'aurum') +
      txt(320, 60, '元素符号的第一个字母大写，若有第二个字母则小写', {fs: 14.5}) +
      txt(320, 248, '有些元素的符号来自拉丁文：钠 Na、钾 K、铁 Fe、金 Au、银 Ag', {fs: 13, fill: MUT}) +
      txt(320, 288, '符号是化学的「拼音」：水 H₂O、二氧化碳 CO₂、食盐 NaCl', {fs: 13.5}) +
      txt(320, 318, 'Fe 表示铁，F 表示氟', {fs: 12.5, fill: MUT}) +
      '</svg>';
  };

  /* 与互动版使用相同的元素摘录和列号。摘录缺失时只显示读图提示。 */
  const periodicMini = () => {
    const columns = [1,2,13,14,15,16,17,18];
    const x = group => 78 + 66*columns.indexOf(group) + (group > 2 ? 15 : 0);
    const y = period => 86 + 63*(period-1);
    const rows = elementData()?.elements.filter(row=>row[0]<=18);
    if (!rows) return processFallback('周期表的读法','横行看周期，竖列看族。元素按原子序数递增排列。');
    const cells = rows.map(([number,symbol,name,period,group]) =>
      `<g data-periodic-number="${number}" transform="translate(${x(group)} ${y(period)})">` +
      card(0,0,61,57,'#e7f4ef','#b9ddd4') +
      txt(11,18,String(number),{fs:12}) + txt(34,25,symbol,{fs:19,fill:TEAL}) +
      txt(30,48,name,{fs:15}) + '</g>').join('');
    return `<svg class="fig-svg" viewBox="0 0 640 340" role="img" aria-label="前十八种元素的周期表，省去第 3 到 12 族的空列">` +
      txt(320,35,'横行看周期，竖列看族',{fs:18}) + txt(41,74,'族 →') +
      columns.map(g=>txt(x(g)+30,74,g)).join('') +
      [1,2,3].map(p=>txt(41,y(p)+33,p)).join('') + cells +
      txt(320,301,'这里只画前 18 种元素，省去第 3 到 12 族的空列。') +
      txt(320,325,'格子里的数字是原子序数，等于原子核里的质子数。',{fill:MUT}) + '</svg>';
  };

  /* 元素资料入口（HTML 组件） */
  const elementLink = () => `<div class="mt-element-link">` +
    `<p class="mt-element-lead">「查元素周期表」资料库躺着 118 种元素的档案卡：符号、中文名、分类、密度都在。</p>` +
    `<div class="mt-element-cards">` +
    [['1', 'H', '氢', '宇宙里最多的元素'], ['26', 'Fe', '铁', '地球核心的主要成分'], ['8', 'O', '氧', '地壳里含量最多']]
    .map(([no, sym, zh, note]) => `<span class="mt-element-card"><b>${sym}</b><em>${zh}</em><i>序数 ${no}</i><u>${note}</u></span>`).join('') +
    `</div>` +
    `<a class="fig-btn" href="/science/elements/">打开查元素周期表 ↗</a>` +
    `<p class="mt-element-note">资料卡是卡片列表，不是周期表位置图；想看格子布局，对照前一课的迷你周期表。</p>` +
    `</div>`;

  /* ---------- pH 调色卡 ---------- */
  const PH_COLORS = ['#8c1f2f','#a52638','#bb3751','#cc5277','#db7fa2','#bf72a7','#a57abc',
    '#8761ba','#716dc0','#4587c4','#339c92','#4ba577','#8ab956','#b6c340','#d1d349'];
  function phStrip(samples, current, fixed) {
    const colors = PH_COLORS.slice();
    for (const sample of Object.values(samples)) colors[sample.ph] = sample.color;
    const cells = colors.map((color,i) => {
      const marker = i === current.ph ? ' mt-now' : '';
      const pin = i === fixed?.ph ? ' mt-fixed' : '';
      return `<span class="mt-ph-step${marker}${pin}" data-ph-step="${i}">
        <i style="background:${color}"></i>${i}</span>`;
    }).join('');
    return `<div class="mt-ph-scale" aria-hidden="true">${cells}</div>
      <div class="mt-ph-axis"><span>← 偏酸</span><span>7 中性</span><span>偏碱 →</span></div>`;
  }

  function phCup(sample, caption) {
    return `<div class="mt-ph-cup">
      <svg viewBox="0 0 112 98" aria-hidden="true" data-reading-preserve>
        <ellipse cx="56" cy="88" rx="48" ry="7" fill="#47638e" opacity=".12"/>
        <path d="M15 13L24 79Q25 91 56 91T88 79L97 13" fill="#ecf6fb" stroke="#61849b" stroke-width="3"/>
        <ellipse cx="56" cy="13" rx="41" ry="8" fill="#fff" stroke="#61849b" stroke-width="3"/>
        <path d="M21 43L27 78Q28 87 56 87T85 78L91 43Z" fill="${sample.color}"/>
        <ellipse cx="56" cy="43" rx="35" ry="7" fill="${sample.color}" stroke="#374660" stroke-opacity=".25"/>
        <path d="M31 29L36 75" stroke="#fff" stroke-opacity=".58" stroke-linecap="round" stroke-width="6"/>
        <path d="M89 31h-9m7 8h-5m4 8h-9m8 8h-5m4 8h-9" stroke="#374660" stroke-width="2"/>
      </svg>
      <div><span>${caption}</span><b>${sample.name} · pH ≈ ${sample.ph}</b>
        <span>${sample.text} · ${sample.shade}</span></div>
    </div>`;
  }

  function phReadout(current, fixed) {
    const cups = (fixed ? phCup(fixed,'固定杯 ◆') : '') + phCup(current,'当前杯 ▼');
    let message = '固定这杯，再选另一种样品，比比两杯的位置和颜色。';
    if (fixed) {
      const diff = current.ph - fixed.ph;
      message = diff === 0 ? '两杯读数一样。换一个样品，固定杯会留在原位。' :
        `当前杯的 pH 比固定杯${diff>0?'高':'低'} ${Math.abs(diff)} 格。试着分别说出两杯和 7 的关系。`;
    }
    return `${cups}<div class="mt-ph-compare">${message}</div>`;
  }

  function phApply(fig, id) {
    const samples = familyData()?.samples;
    if (!samples?.water) return;
    const selected = Object.hasOwn(samples,id) ? id : 'water';
    const current = samples[selected], fixed = samples[fig.dataset.phFixed];
    fig.dataset.phPick = selected;
    fig.querySelector('[data-ph-strip]').innerHTML = phStrip(samples,current,fixed);
    fig.querySelectorAll('[data-ph-sample]').forEach(button =>
      button.setAttribute('aria-pressed', String(button.dataset.phSample === selected)));
    const pin = fig.querySelector('[data-ph-pin]');
    pin.setAttribute('aria-pressed',String(!!fixed));
    pin.textContent = fixed ? '取消固定' : '固定这一杯';
    fig.querySelector('[data-ph-readout]').innerHTML = phReadout(current,fixed);
  }

  function phCard() {
    const samples = familyData()?.samples;
    if (!samples?.water) return '<p>约 25 ℃ 的水溶液，pH 小于 7 偏酸，大于 7 偏碱。样品资料暂未载入。</p>';
    return `<div class="mt-ph" data-mt-ph>
      <p><strong>两杯比一比</strong>　看看紫甘蓝指示剂的模拟颜色。只看屏幕，不接触、不混合清洁剂。</p>
      <div class="fig-ctrl mt-ph-samples">
        ${Object.entries(samples).map(([id,sample]) => `<button type="button" class="fig-btn" data-ph-sample="${id}" aria-pressed="${id==='water'}">${sample.name}</button>`).join('')}
        <button type="button" class="fig-btn" data-ph-pin aria-pressed="false">固定这一杯</button>
      </div>
      <div data-ph-strip>${phStrip(samples,samples.water)}</div>
      <div class="mt-ph-readout" data-ph-readout role="status">${phReadout(samples.water)}</div>
      <p class="mt-ph-note">约 25 ℃ 的水溶液示例。0 到 14 是常用范围。配方和浓度会改变读数，不能靠屏幕颜色精确测量 pH。</p>
    </div>`;
  }

  /* ---------- 反应观察表。沿用旧行号、选项和字段，观察与解释分开储存。 ---------- */
  const REACTION_ROWS = [
    {id:'soda-vinegar', name:'醋和小苏打', scene:'屏幕上的敞口杯',
      options:[{id:'bubbles',label:'冒气泡'}, {id:'color',label:'变色'}, {id:'nothing',label:'没动静'}],
      answer:'bubbles', reveal:'液体里出现许多气泡，气泡向上升到液面。',
      why:'醋酸和小苏打反应，生成了二氧化碳。仅凭气泡的外观还不能确认气体的种类。'},
    {id:'nail-rust', name:'铁钉的变化', scene:'接触水和空气几天后',
      options:[{id:'rust',label:'长锈点'}, {id:'shiny',label:'依然闪亮'}, {id:'melt',label:'钉子变小'}],
      answer:'rust', reveal:'原本灰亮的铁钉上出现了红棕色的斑点。',
      why:'铁与氧气、水等发生反应，形成了铁锈。温度和湿度等会影响生锈速度。'},
    {id:'candle-burn', name:'罩里的蜡烛', scene:'只有屏幕模拟，不点火',
      options:[{id:'forever',label:'一直烧下去'}, {id:'out',label:'一会儿就灭'}, {id:'explode',label:'啪地炸开'}],
      answer:'out', reveal:'透明罩中的火焰逐渐变小，过了一会儿熄灭了。',
      why:'这个模型中，罩内的氧气得不到补充，逐渐不足以维持燃烧。火熄灭时仍可能有氧气剩下。'},
  ];
  const REACTION_KEY = 'matter_reactions_v1';
  let memory = {};
  let memoryOnly = false;
  const asText = value => typeof value === 'string' ? value : '';
  const escapeText = value => asText(value).replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;');

  function loadReactions() {
    if (memoryOnly) return memory;
    try {
      const raw = localStorage.getItem(REACTION_KEY);
      const saved = raw === null ? {} : JSON.parse(raw);
      if (!saved || typeof saved !== 'object' || Array.isArray(saved)) throw Error('无效的观察表');
      const rows = {};
      for (const row of REACTION_ROWS) {
        const record = saved[row.id];
        if (!record) continue;
        const guess = row.options.some(o=>o.id===record.guess) ? record.guess : '';
        rows[row.id] = {guess, seen:!!guess && record.seen===true,
          note:asText(record.note), reason:asText(record.reason)};
      }
      memory = rows;
    } catch {
      // 不用空表覆盖无法读取的原数据。切换课程再回来，仍可查看本页记录。
      memoryOnly = true;
    }
    return memory;
  }

  function saveReactions(state) {
    memory = state;
    if (!memoryOnly) {
      try { localStorage.setItem(REACTION_KEY, JSON.stringify(state)); }
      catch { memoryOnly = true; }
    }
  }

  // 每组只有在揭晓后才构建现象图和解释，避免把答案藏在读屏文本中。
  function reactionPicture(id) {
    let image;
    if (id==='soda-vinegar') {
      image = `<path d="M31 17V91Q31 98 38 98H128Q135 98 135 91V17" fill="#fff" stroke="#608699" stroke-width="4"/>
        <path d="M35 50Q60 45 88 50T131 50V94H35Z" fill="#93cfe0"/>
        <g stroke="#337a91" stroke-width="2" fill="white">${[[49,78,6],[70,67,8],[91,80,4],[114,69,7],[51,49,8],[72,40,5],[98,56,6],[116,33,8],[83,23,6],[56,17,4]].map(([x,y,r])=>
        `<circle cx="${x}" cy="${y}" r="${r}"/>`).join('')}</g>`;
    } else if (id==='nail-rust') {
      image = [0,1].map(i=>`<g transform="translate(${i*90+28} 13) rotate(18 15 41)">
         <path d="M6 7H23V70L15 84L6 70Z" stroke="#374b5e" stroke-width="2" fill="#aabac5"/>
         <rect width="29" height="10" rx="3" stroke="#374b5e" stroke-width="2" fill="#889eab"/>
         <path d="M11 14V68" stroke="#fff" stroke-width="3" opacity=".6"/>
         ${i ? '<path d="M7 25l5-5 6 7-4 8H7ZM15 40l7-3v12l-6 2ZM8 57l5-2 6 7-3 7-9-5Z" fill="#ac4b21"/>' : ''}
         </g>`).join('');
    } else {
      image = [0,1].map(i=>`<g transform="translate(${i*90+10} 10)">
        <path d="M2 88V30a27 27 0 0 1 54 0V88M0 88H59" fill="#deeff9" stroke="#58748a" stroke-width="3"/>
        <path d="M29 50v12" stroke="#4f4750" stroke-width="3"/>
        <rect x="16" y="58" width="26" height="27" rx="4" fill="#c85f67"/>
        <path d="M21 62v17" stroke="#ffb7ae" stroke-width="3"/>
        ${i ? '' : '<path d="M29 51Q10 47 30 22Q50 47 29 51Z" fill="#e8762c"/><circle cx="29" cy="43" r="6" fill="#ffe889"/>'}
      </g>`).join('');
    }
    if (id!=='soda-vinegar') image += '<path d="M71 54h20m-8-8 8 8-8 8" fill="none" stroke="#456077" stroke-width="3"/>';
    return `<svg viewBox="0 0 168 110" aria-hidden="true" data-reading-preserve>
      <rect width="168" height="110" rx="14" fill="#f1f8fb"/>${image}</svg>`;
  }

  function reactionResult(row,record) {
    if (!record.seen) return '';
    const hit = record.guess===row.answer;
    return `<div class="mt-reveal ${hit?'mt-reveal-hit':'mt-reveal-miss'}">
      ${reactionPicture(row.id)}
      <div><b>${hit?'猜对了！':'和猜想不同，再看一看。'}</b> ${row.reveal}
      <details><summary>写好后，看看参考解释</summary>${row.why}</details></div></div>`;
  }

  const reactionFields = {observe:'note',reason:'reason'};
  function reactionRow(row,state) {
    const record = state[row.id] || {};
    const field = (action,title,placeholder) => {
      const text = escapeText(record[reactionFields[action]]);
      return `<td><label class="mt-observe-label">${title}
        <textarea data-mt-act="${action}" data-row="${row.id}" rows="3" placeholder="${placeholder}">${text}</textarea>
      </label><div class="mt-written"><b>${title}</b><span data-mt-print="${action}">${text}</span></div></td>`;
    };
    return `<tr data-reaction-row="${row.id}">
      <th scope="row"><b>${row.name}</b><span class="mt-row-safety">${row.scene}</span></th>
      <td><div class="mt-guess" role="group" aria-label="${row.name}会怎样">
        ${row.options.map(option=>`<button type="button" class="fig-btn mt-guess-btn" data-mt-act="guess" data-row="${row.id}" data-opt="${option.id}" aria-pressed="${option.id===record.guess}">${option.label}</button>`).join('')}
        <button type="button" class="fig-btn" data-mt-act="reveal" data-row="${row.id}" ${record.guess?'':'disabled'}>${record.seen?'再看一遍':'揭示参考现象'}</button>
      </div><div data-mt-result role="status">${reactionResult(row,record)}</div></td>
      ${field('observe','我的观察','画面里看到了什么？')}
      ${field('reason','我来解释','我想，可能是因为……')}
    </tr>`;
  }

  function reactionProgress(state) {
    const seen = REACTION_ROWS.filter(row=>state[row.id]?.seen).length;
    const written = REACTION_ROWS.filter(row=>state[row.id]?.note?.trim() && state[row.id]?.reason?.trim()).length;
    const status = memoryOnly ? '存储不可用，记录仅在本页保留，刷新后会丢失。' : '记录保存在本浏览器。';
    return `已揭晓 ${seen} / ${REACTION_ROWS.length} 组 · 两栏都写了 ${written} 组 · ${status}`;
  }

  function reactionTable(state) {
    return `<p><strong>反应观察表</strong>　只做屏幕模拟。孩子猜现象，家长点揭示。一起分清“看到了什么”和“为什么”。</p>
      <p class="mt-rec-count" role="status">${reactionProgress(state)}</p>
      <table class="mt-reaction-table" aria-label="三组反应观察表">
        <thead><tr><th>模拟情境</th><th>我猜会看到</th><th>我的观察</th><th>我来解释</th></tr></thead>
        <tbody>${REACTION_ROWS.map(row=>reactionRow(row,state)).join('')}</tbody>
      </table>`;
  }

  function reactionApply(fig) {
    fig.querySelector('[data-mt-reactions]').innerHTML = reactionTable(loadReactions());
  }

  // 只更新本行变化的片段，不替换按钮和输入框，保留键盘焦点和输入法组词。
  function reactionAction(fig,control) {
    const row = REACTION_ROWS.find(item=>item.id===control.dataset.row);
    if (!row) return;
    const {mtAct,opt} = control.dataset;
    const state = loadReactions();
    const record = state[row.id] || {guess:'',seen:false,note:'',reason:''};
    if (mtAct==='guess' && row.options.some(item=>item.id===opt)) {
      if (record.guess!==opt) record.seen = false;
      record.guess = opt;
    } else if (mtAct==='reveal' && record.guess) {
      record.seen = true;
    } else if (Object.hasOwn(reactionFields,mtAct)) {
      record[reactionFields[mtAct]] = control.value;
    } else return;
    state[row.id] = record;
    saveReactions(state);
    const selector = `[data-reaction-row="${row.id}"]`;
    const progress = fig.querySelector('.mt-rec-count');
    const message = reactionProgress(state);
    if (progress.textContent!==message) progress.textContent = message;
    if (Object.hasOwn(reactionFields,mtAct)) {
      fig.querySelector(`${selector} [data-mt-print="${mtAct}"]`).textContent = control.value;
      return;
    }
    fig.querySelectorAll(`${selector} [data-mt-act="guess"]`).forEach(b=>
      b.setAttribute('aria-pressed',String(b.dataset.opt===record.guess)));
    const reveal = fig.querySelector(`${selector} [data-mt-act="reveal"]`);
    reveal.disabled = !record.guess;
    reveal.textContent = record.seen ? '再看一遍' : '揭示参考现象';
    fig.querySelector(`${selector} [data-mt-result]`).innerHTML = reactionResult(row,record);
  }

  /* ---------- 分段观察：复用 sci-process 播放器，缺播放器时退回静态示意 ---------- */
  const processFallback = (title, hint) => `<svg class="fig-svg" viewBox="0 0 640 350" role="img" aria-label="${title}静态示意">` +
    `<rect x="8" y="8" width="624" height="334" rx="16" fill="#eef7fd"/>` +
    txt(320, 168, title, {fs: 17}) + txt(320, 200, hint, {fs: 13, fill: MUT}) + '</svg>';
  const processDissolve = () => {
    if (typeof window !== 'undefined') {
      const interactive = window.SciProcess?.html('dissolve');
      if (interactive) return interactive;
    }
    return processFallback('溶解分段观察', '模拟少量食盐溶于水，盐分散开并均匀分布');
  };
  const processFilter = () => {
    if (typeof window !== 'undefined') {
      const interactive = window.SciProcess?.html('filter');
      if (interactive) return interactive;
    }
    return processFallback('过滤分段观察', '模拟滤纸拦住大沙粒，水和已溶解的盐一起通过');
  };
  const processBurn = () => {
    if (typeof window !== 'undefined') {
      const interactive = window.SciProcess?.html('burn');
      if (interactive) return interactive;
    }
    return processFallback('燃烧条件与灭火', '屏幕模拟 · 观察可燃物、氧气和温度的作用，不操作明火');
  };

  /* ---------- 注册表 ---------- */
  const REG = {
    'mt-bn-mu1': bannerMu1, 'mt-bn-mu2': bannerMu2, 'mt-bn-mu3': bannerMu3,
    'mt-bn-mu4': bannerMu4, 'mt-bn-mu5': bannerMu5,
    'matter-six-changes': sixChanges, 'matter-heat-flow': heatFlow,
    'matter-evap-boil': evapBoil, 'matter-life-states': lifeStates,
    'matter-solutions': solutions, 'matter-evaporate': evaporate,
    'matter-acid-base-life': acidBaseLife, 'matter-indicator': indicator,
    'matter-neutralize': neutralize, 'matter-change-compare': changeCompare,
    'matter-vinegar-soda': vinegarSoda, 'matter-rust': rust,
    'matter-made-of': madeOf, 'matter-symbols': symbols,
    'matter-periodic-mini': periodicMini, 'matter-element-link': elementLink,
    'matter-ph-card': phCard, 'matter-reaction-table': () =>
      `<div data-mt-reactions>${reactionTable(loadReactions())}</div>`,
    'process-dissolve': processDissolve, 'process-filter': processFilter, 'process-burn': processBurn,
  };

  const DEFAULT_CAPS = {
    'matter-six-changes': '看起点和终点，给六种变化起名字。',
    'matter-heat-flow': '冰熔化需要吸热，水凝固会放热。',
    'matter-evap-boil': '蒸发在表面进行，沸腾时液体内部也不断产生气泡。',
    'matter-life-states': '看水珠和冰花，找出液化和凝华。',
    'matter-solutions': '少量盐溶于水，油和水静置后会分层。',
    'matter-evaporate': '屏幕模拟水分减少，观察晶体出现。',
    'matter-acid-base-life': '只看模拟结果，不尝、不摸、不凑近闻。',
    'matter-indicator': '紫甘蓝汁的颜色可以提示酸碱性。',
    'matter-neutralize': '中和后的酸碱性还要看物质种类和参与反应的量。',
    'matter-change-compare': '有没有产生新物质，是区分物理变化和化学变化的关键。',
    'matter-vinegar-soda': '屏幕模拟醋和小苏打反应产生气泡。',
    'matter-rust': '观察水和氧气对铁生锈的影响。',
    'matter-made-of': '数数一个水分子里有几个原子、几种元素。',
    'matter-symbols': '第一个字母大写，若有第二个字母则小写。',
    'matter-periodic-mini': '横行是周期，竖列是族。',
    'matter-element-link': '去资料库里查一查 118 种元素。',
    'matter-ph-card': '家长报一个样品名，孩子先猜它在纯水的哪一边。',
    'matter-reaction-table': '先猜再看。让家长读一遍你的记录，找出哪些是观察，哪些是解释。',
    'process-dissolve': '分段观察少量食盐溶于水。',
    'process-filter': '分段观察普通滤纸能拦住哪些东西。',
    'process-burn': '只观察屏幕上的燃烧条件，不操作明火。',
    'mt-bn-mu1': '', 'mt-bn-mu2': '', 'mt-bn-mu3': '', 'mt-bn-mu4': '', 'mt-bn-mu5': '',
  };

  function figHTML(id, cap) {
    const fn = REG[id];
    if (!fn) return '';
    const capText = cap || DEFAULT_CAPS[id] || '';
    const content = fn();
    const body = content.includes(DEFS) ? content.replaceAll('mfig-arrow', id+'-arrow') : content;
    return `<figure class="fig" data-fig="${id}">${body}${capText ? `<figcaption class="fig-cap">${capText}</figcaption>` : ''}</figure>`;
  }

  /* ---------- 互动组件的委托事件与初始化 ---------- */
  function bindDelegates(doc) {
    doc.addEventListener('click', e => {
      const button = e.target.closest('button[data-ph-sample],button[data-ph-pin],button[data-mt-act]');
      if (!button || button.disabled) return;
      const fig = button.closest('.fig');
      if (!fig) return;
      if (button.dataset.phSample) phApply(fig, button.dataset.phSample);
      else if (button.dataset.phPin !== undefined) {
        if (fig.dataset.phFixed) delete fig.dataset.phFixed;
        else fig.dataset.phFixed = fig.dataset.phPick || 'water';
        phApply(fig,fig.dataset.phPick);
      } else if (['guess', 'reveal'].includes(button.dataset.mtAct)) reactionAction(fig, button);
    });
    doc.addEventListener('input', e => {
      if (!e.target.matches?.('textarea[data-mt-act="observe"],textarea[data-mt-act="reason"]')) return;
      const fig = e.target.closest('.fig');
      if (fig) reactionAction(fig,e.target);
    });
  }

  if (typeof document !== 'undefined') {
    bindDelegates(document);
    const initIn = root => {
      root.querySelectorAll('.fig').forEach(fig => {
        window.SciProcess?.mount(fig);
        window.MatterMix?.mount(fig);
        const id = fig.dataset.fig;
        if ((id === 'matter-ph-card' || id === 'matter-reaction-table') && !fig.dataset.init) {
          if (id === 'matter-ph-card') phApply(fig, 'water');
          else reactionApply(fig);
          fig.dataset.init = '1';
        }
      });
      /* 混合实验台单独渲染（不在 .fig 里）：根节点就是它时也直接挂载。 */
      if (root.matches?.('[data-matter-mix]')) window.MatterMix?.mount(root);
      root.querySelectorAll('[data-matter-mix]').forEach(section => window.MatterMix?.mount(section));
    };
    const mo = new MutationObserver(muts => {
      window.SciProcess?.prune();
      window.MatterMix?.prune();
      muts.forEach(m => m.addedNodes.forEach(n => {
        if (n.nodeType === 1) {
          if (n.matches && n.matches('.fig')) initIn(n.parentElement || document);
          else if (n.querySelectorAll) initIn(n);
        }
      }));
    });
    mo.observe(document.body, {childList: true, subtree: true});
    document.addEventListener('DOMContentLoaded', () => initIn(document));
  }

  return {
    figHTML,
    get FIG_IDS() { return Object.keys(REG); },
    has(id) { return Object.prototype.hasOwnProperty.call(REG, id); },
  };
})();

if (typeof module !== 'undefined' && module.exports) {
  module.exports = MatterFigures;
}
if (typeof window !== 'undefined') {
  window.MatterFigures = MatterFigures;
}
