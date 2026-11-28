/* 世界遗产地球仪：复用 geo-map 的 three-map vendor 与世界边界数据，
   纹理绘制与点击交互按 world-3d.js 同式移植（Path2D 边界 + CanvasTexture + raycast）。
   数据由视图经 json_script 注入（#heritage-globe-data），与 sites.json 单源。 */
(() => {
  'use strict';
  const root = document.querySelector('[data-heritage-globe]');
  const canvas = root && root.querySelector('.heritage-globe-canvas');
  const panel = root && root.querySelector('[data-globe-panel]');
  const dataNode = document.getElementById('heritage-globe-data');
  const T = window.GMThree, G = window.GMWorld3DGeometry;
  const countries = (window.GEO_WORLD_GEO && window.GEO_WORLD_GEO.countries) || [];
  const esc = text => String(text).replace(/[&<>"]/g, ch => ({'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;'}[ch]));
  const KIND_COLORS = {culture: '#d98324', nature: '#3c7d4e', mixed: '#2d6f9e'};
  const KIND_LABELS = {culture: '文化遗产', nature: '自然遗产', mixed: '双重遗产'};
  if (!root || !canvas || !panel || !dataNode || !T || !G || !countries.length || typeof Path2D !== 'function') {
    if (panel) panel.innerHTML = '<p>当前浏览器无法显示 3D 地球仪，可回到名录页继续浏览。</p>';
    return;
  }
  let sites;
  try {
    sites = JSON.parse(dataNode.textContent);
    if (!Array.isArray(sites) || !sites.length) throw new Error('empty');
  } catch (error) {
    panel.innerHTML = '<p>遗产数据没有加载出来，请刷新页面重试。</p>';
    return;
  }

  /* —— 边界纹理：与 world-3d.js 同式的等距圆柱绘制 —— */
  const paths = new Map(), tex = document.createElement('canvas');
  tex.width = 3072; tex.height = 1536;
  const ctx = tex.getContext('2d');
  const px = ([lon, lat]) => [(lon + 180) / 360 * tex.width, (90 - lat) / 180 * tex.height];
  for (const country of countries) {
    const path = new Path2D();
    for (const ring of country.rings) {
      const continuous = G.unwrap(ring);
      for (const shift of [-360, 0, 360]) {
        continuous.forEach(([lon, lat], i) => {
          const [x, y] = px([lon + shift, lat]);
          if (i) path.lineTo(x, y); else path.moveTo(x, y);
        });
        path.closePath();
      }
    }
    paths.set(country.name, path);
  }
  function paint(showBorders) {
    if (!ctx || !paths.size) return;
    ctx.fillStyle = '#80cce1';
    ctx.fillRect(0, 0, tex.width, tex.height);
    if (showBorders) {
      for (const country of countries) {
        ctx.fillStyle = '#e5d5aa';
        ctx.fill(paths.get(country.name), 'evenodd');
        ctx.strokeStyle = '#536b665f';
        ctx.lineWidth = 1.25;
        ctx.stroke(paths.get(country.name));
      }
    }
  }
  paint(true);

  /* —— 三维场景 —— */
  let renderer, scene, camera, controls, texture, globe, selectedMesh = null, disposed = false, lost = false;
  let visible = true, spinOn = false, bordersOn = true, frameQueued = false;
  const pointMeshes = [];
  const render = () => { frameQueued = true; };
  function buildScene() {
    renderer = new T.WebGLRenderer({canvas, alpha: true, antialias: true});
    renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
    scene = new T.Scene();
    camera = new T.OrthographicCamera(-2.2, 2.2, 1.3, -1.3, .1, 30);
    camera.position.set(...G.xyz([105, 30], 5));
    camera.lookAt(0, 0, 0);
    scene.add(new T.AmbientLight('#ffffff', 1.2));
    texture = new T.CanvasTexture(tex);
    texture.colorSpace = T.SRGBColorSpace;
    texture.anisotropy = renderer.capabilities.getMaxAnisotropy();
    const sphereGeometry = G.sphere(T, 240, 120);
    globe = new T.Mesh(sphereGeometry, new T.MeshLambertMaterial({map: texture}));
    scene.add(globe);
    const dotGeometry = G.sphere(T, 16, 10);
    for (const site of sites) {
      const color = KIND_COLORS[site.kind] || '#d98324';
      const mesh = new T.Mesh(dotGeometry, new T.MeshBasicMaterial({color}));
      mesh.position.set(...G.xyz([site.lng, site.lat], 1.014));
      mesh.scale.setScalar(site.detail ? .019 : .014);
      mesh.userData.site = site;
      scene.add(mesh);
      pointMeshes.push(mesh);
    }
    controls = new T.OrbitControls(camera, canvas);
    controls.enablePan = false;
    controls.enableDamping = false;
    controls.minZoom = .8;
    controls.maxZoom = 3.2;
    controls.rotateSpeed = .65;
    controls.autoRotateSpeed = .5;
    controls.addEventListener('change', render);
    controls.addEventListener('start', () => setSpin(false));
    resize();
  }

  function resize() {
    if (!renderer || disposed || lost) return;
    const rect = canvas.getBoundingClientRect();
    if (!rect.width || !rect.height) return;
    /* 让半径约 1.15 的球在任一方向都完整可见：把短边撑到 1.45。 */
    const aspect = rect.width / rect.height;
    if (aspect >= 1) {
      camera.top = 1.45; camera.bottom = -1.45;
      camera.left = -1.45 * aspect; camera.right = 1.45 * aspect;
    } else {
      camera.left = -1.45; camera.right = 1.45;
      camera.top = 1.45 / aspect; camera.bottom = -1.45 / aspect;
    }
    camera.updateProjectionMatrix();
    renderer.setSize(rect.width, rect.height, false);
    render();
  }
  new ResizeObserver(resize).observe(canvas.parentElement || canvas);

  function loop() {
    if (disposed || lost) return;
    requestAnimationFrame(loop);
    if (!frameQueued && !(spinOn && controls && visible && rotationAllowed())) return;
    frameQueued = false;
    if (spinOn && controls) controls.update();
    if (renderer && scene && camera && visible) renderer.render(scene, camera);
  }

  /* —— 选择与档案卡 —— */
  function siteCard(site) {
    panel.innerHTML = '';
    const card = document.createElement('article');
    card.className = 'heritage-globe-card';
    const emoji = document.createElement('p');
    emoji.className = 'heritage-globe-card-emoji';
    emoji.setAttribute('aria-hidden', 'true');
    emoji.textContent = site.emoji || '🌐';
    const kind = document.createElement('p');
    kind.className = `heritage-card-kind heritage-kind-${site.kind}`;
    kind.textContent = `${KIND_LABELS[site.kind] || ''} · ${site.country}`;
    const title = document.createElement('h3');
    title.textContent = site.name;
    const blurb = document.createElement('p');
    blurb.textContent = site.blurb || '';
    card.append(emoji, kind, title, blurb);
    const link = document.createElement('a');
    link.className = 'heritage-globe-link';
    link.href = `/heritages/sites/${site.id}/`;
    link.textContent = '读全文 →';
    card.append(link);
    panel.append(card);
  }
  function select(site, {focus = true, address = false} = {}) {
    if (selectedMesh) selectedMesh.scale.setScalar(selectedMesh.userData.site.detail ? .019 : .014);
    selectedMesh = pointMeshes.find(mesh => mesh.userData.site.id === site.id) || null;
    if (selectedMesh) selectedMesh.scale.multiplyScalar(1.5);
    siteCard(site);
    if (focus && camera && controls) {
      camera.position.set(...G.xyz([site.lng, site.lat], 5));
      camera.up.set(0, 1, 0);
      camera.lookAt(0, 0, 0);
      controls.update();
    }
    if (address) history.replaceState(null, '', `?site=${encodeURIComponent(site.id)}`);
    render();
  }
  const nearestSite = point => {
    let best = null, bestAngle = 7 * Math.PI / 180;
    for (const mesh of pointMeshes) {
      const angle = G.angle(point, [mesh.userData.site.lng, mesh.userData.site.lat]);
      if (angle < bestAngle) { bestAngle = angle; best = mesh.userData.site; }
    }
    return best;
  };

  /* —— 点击拾取：与 world-3d.js 同式的拖拽阈值 + raycast —— */
  const raycaster = new T.Raycaster();
  let pointer = null;
  canvas.addEventListener('pointerdown', event => {
    pointer = event.isPrimary && event.button === 0 ? {x: event.clientX, y: event.clientY, id: event.pointerId, moved: false} : null;
  });
  canvas.addEventListener('pointermove', event => {
    if (pointer && event.pointerId === pointer.id && Math.hypot(event.clientX - pointer.x, event.clientY - pointer.y) > 6) pointer.moved = true;
  });
  canvas.addEventListener('pointercancel', () => { pointer = null; });
  canvas.addEventListener('pointerup', event => {
    const start = pointer; pointer = null;
    if (lost || !start || start.moved || start.id !== event.pointerId || Math.hypot(event.clientX - start.x, event.clientY - start.y) > 6) return;
    const rect = canvas.getBoundingClientRect();
    raycaster.setFromCamera(new T.Vector2((event.clientX - rect.left) / rect.width * 2 - 1, 1 - (event.clientY - rect.top) / rect.height * 2), camera);
    const hit = raycaster.intersectObject(globe)[0];
    if (!hit) return;
    const site = nearestSite(G.lonLat(hit.point));
    if (site) select(site, {address: true});
    else panel.innerHTML = '<p>这一带没有遗产圆点，转动地球再找找。</p>';
  });

  /* —— 工具按钮 —— */
  const spinButton = root.querySelector('[data-globe-spin]');
  const layerButton = root.querySelector('[data-globe-layer]');
  function setSpin(on) {
    spinOn = on && rotationAllowed();
    if (controls) controls.autoRotate = spinOn;
    if (spinButton) {
      spinButton.setAttribute('aria-pressed', String(spinOn));
      spinButton.textContent = spinOn ? '⏸ 暂停转动' : '◐ 自动转';
    }
    render();
  }
  function rotationAllowed() {
    return !disposed && !lost && !document.hidden
      && !window.matchMedia('(prefers-reduced-motion: reduce)').matches
      && (!window.StudyEffects || window.StudyEffects.motion === 'full');
  }
  if (spinButton) spinButton.addEventListener('click', () => setSpin(!spinOn));
  if (layerButton) layerButton.addEventListener('click', () => {
    bordersOn = !bordersOn;
    layerButton.setAttribute('aria-pressed', String(bordersOn));
    paint(bordersOn);
    if (texture) texture.needsUpdate = true;
    render();
  });

  /* —— 键盘：方向键转球，加号减号缩放 —— */
  canvas.tabIndex = 0;
  function zoom(gain) {
    if (!camera) return;
    camera.zoom = Math.max(.8, Math.min(3.2, camera.zoom * gain));
    camera.updateProjectionMatrix();
    render();
  }
  canvas.addEventListener('keydown', event => {
    if (lost) return;
    if (['+', '=', '-', '_'].includes(event.key)) {
      event.preventDefault();
      zoom(['+', '='].includes(event.key) ? 1.15 : 1 / 1.15);
    } else if (['ArrowLeft', 'ArrowRight', 'ArrowUp', 'ArrowDown'].includes(event.key)) {
      event.preventDefault();
      const [lon, lat] = G.lonLat(camera.position);
      camera.position.set(...G.xyz([G.wrap(lon + (event.key === 'ArrowLeft' ? -10 : event.key === 'ArrowRight' ? 10 : 0)),
        Math.max(-89.9, Math.min(89.9, lat + (event.key === 'ArrowUp' ? 10 : event.key === 'ArrowDown' ? -10 : 0)))], 5));
      camera.lookAt(0, 0, 0);
      render();
    }
  });

  canvas.addEventListener('webglcontextlost', event => {
    event.preventDefault();
    lost = true;
    panel.innerHTML = '<p>3D 显示已中断，请刷新页面重试。</p>';
  });
  new IntersectionObserver(entries => {
    visible = entries[0].isIntersecting;
    if (visible) render();
  }).observe(canvas);

  /* —— 启动：深链接 ?site= 优先 —— */
  try {
    buildScene();
  } catch (error) {
    panel.innerHTML = `<p>当前浏览器无法显示 3D 地球仪，可回到名录页继续浏览。<small>${esc(error && error.message || error)}</small></p>`;
    if (window.console) console.error('heritages globe:', error);
    return;
  }
  const siteById = new Map(sites.map(site => [site.id, site]));
  const requested = new URLSearchParams(location.search).get('site');
  const initial = requested && siteById.get(requested);
  if (initial) select(initial, {focus: true});
  loop();
  document.addEventListener('visibilitychange', () => { if (!document.hidden) render(); });
  document.addEventListener('study:effects-change', () => { if (!rotationAllowed()) setSpin(false); });
  window.matchMedia('(prefers-reduced-motion: reduce)').addEventListener('change', () => { if (!rotationAllowed()) setSpin(false); });
})();
