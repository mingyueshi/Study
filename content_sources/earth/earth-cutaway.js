/* 3D 剖面的网格与观察操作。圈层半径和说明由专题数据提供。 */
(function (root) {
  'use strict';
  const segments = 64;

  function cutSurface(geometry) {
    const uv = geometry.getAttribute('uv');
    const indices = geometry.index.array;
    const retained = [];
    // 去掉经度 0° 至 90° 的球面，保留两条切边上的顶点。
    for (let i = 0; i < indices.length; i += 3) {
      const triangle = [indices[i], indices[i + 1], indices[i + 2]];
      if (triangle.some(vertex => uv.getX(vertex) < .5 || uv.getX(vertex) > .75)) {
        retained.push(...triangle);
      }
    }
    geometry.setIndex(retained);
    return geometry;
  }

  function sectionGeometry(T, {inner, outer}, alongZ) {
    const positions = [];
    const indices = [];
    for (let i = 0; i <= segments; i++) {
      const angle = Math.PI * (i / segments - .5);
      for (const radius of [inner, outer]) {
        const horizontal = radius * Math.cos(angle);
        const vertical = radius * Math.sin(angle);
        positions.push(alongZ ? 0 : horizontal, vertical, alongZ ? horizontal : 0);
      }
      if (i === segments) break;
      const a = i * 2, b = a + 1, c = a + 2, d = a + 3;
      indices.push(...(alongZ ? [a, d, b] : [a, b, d]));
      if (inner) indices.push(...(alongZ ? [a, c, d] : [a, d, c]));
    }
    const geometry = new T.BufferGeometry();
    geometry.setAttribute('position', new T.Float32BufferAttribute(positions, 3));
    geometry.setIndex(indices);
    geometry.computeVertexNormals();
    return geometry;
  }

  function create({viewport, canvas, buttons, layers, select, availability}) {
    const T = root.GMThree, world = root.GMWorld3DGeometry;
    if (!T || !world) return null;

    let renderer;
    try {
      const context = canvas.getContext('webgl2', {antialias:true, alpha:true});
      if (!context) return null;
      renderer = new T.WebGLRenderer({canvas, context, antialias:true, alpha:true});
    } catch {
      return null;
    }

    const scene = new T.Scene();
    const camera = new T.OrthographicCamera(-1, 1, 1, -1, .1, 20);
    camera.position.set(2.5, 1.6, 5.4);
    const controls = new T.OrbitControls(camera, canvas);
    controls.enablePan = false;
    controls.rotateSpeed = .65;
    controls.minZoom = .75;
    controls.maxZoom = 1.65;
    controls.minPolarAngle = .08;
    controls.maxPolarAngle = Math.PI - .08;
    controls.update();
    controls.saveState();

    scene.add(new T.AmbientLight('#ffffff', 1.05));
    const light = new T.DirectionalLight('#fff4dc', 1.8);
    light.position.set(-3, 4, 6);
    camera.add(light);
    scene.add(camera);

    const surfaceMaterial = new T.MeshLambertMaterial({color:'#5493b8', emissive:'#184f84', emissiveIntensity:.22});
    const surface = new T.Mesh(cutSurface(world.sphere(T, 128, segments)), surfaceMaterial);
    surface.userData.layer = layers[0].id;
    scene.add(surface);

    const faces = layers.map(layer => {
      const material = new T.MeshLambertMaterial({color:layer.color, emissive:layer.color});
      const meshes = [false, true].map(alongZ => {
        const mesh = new T.Mesh(new T.BufferGeometry(), material);
        mesh.userData.layer = layer.id;
        scene.add(mesh);
        return {mesh, alongZ};
      });
      return {material, meshes};
    });
    const targets = [surface, ...faces.flatMap(face => face.meshes.map(({mesh}) => mesh))];
    let radii, frame = 0, lost = false;

    function requestRender() {
      if (lost || frame || !viewport.clientWidth) return;
      frame = requestAnimationFrame(() => {
        frame = 0;
        if (!lost && viewport.clientWidth) renderer.render(scene, camera);
      });
    }

    function resize() {
      const width = viewport.clientWidth, height = viewport.clientHeight;
      if (lost || !width || !height) return;
      const aspect = width / height;
      const halfHeight = 1.12 * Math.max(1, 1 / aspect);
      camera.left = -halfHeight * aspect;
      camera.right = halfHeight * aspect;
      camera.top = halfHeight;
      camera.bottom = -halfHeight;
      camera.updateProjectionMatrix();
      renderer.setDrawingBufferSize(width, height, Math.min(window.devicePixelRatio || 1, 2));
      requestRender();
    }

    function setLayers(nextRadii, selected) {
      const changed = !radii || radii[0].inner !== nextRadii[0].inner;
      radii = nextRadii;
      faces.forEach(({material, meshes}, i) => {
        material.emissiveIntensity = radii[i].id === selected ? .48 : 0;
        if (changed) for (const {mesh, alongZ} of meshes) {
          mesh.geometry.dispose();
          mesh.geometry = sectionGeometry(T, radii[i], alongZ);
        }
      });
      requestRender();
    }

    if (root.EARTH_SURFACE_TEXTURE) {
      const image = new Image();
      image.onload = () => {
        const texture = new T.CanvasTexture(image);
        texture.colorSpace = T.SRGBColorSpace;
        surfaceMaterial.map = texture;
        surfaceMaterial.color.set('#ffffff');
        surfaceMaterial.needsUpdate = true;
        requestRender();
      };
      image.src = root.EARTH_SURFACE_TEXTURE;
    }

    const zoomIn = buttons.querySelector('[data-camera="in"]');
    const zoomOut = buttons.querySelector('[data-camera="out"]');
    function cameraChanged() {
      zoomIn.disabled = camera.zoom >= controls.maxZoom;
      zoomOut.disabled = camera.zoom <= controls.minZoom;
      requestRender();
    }
    function zoom(factor) {
      camera.zoom = Math.max(controls.minZoom, Math.min(controls.maxZoom, camera.zoom * factor));
      camera.updateProjectionMatrix();
      controls.update();
      cameraChanged();
    }
    const actions = {in:() => zoom(1.15), out:() => zoom(1 / 1.15), reset:() => controls.reset()};
    buttons.addEventListener('click', event => {
      const button = event.target.closest('[data-camera]');
      if (button) actions[button.dataset.camera]();
    });
    controls.addEventListener('change', cameraChanged);
    // 保留页面滚轮滚动，模型仍支持触摸捏合和缩放按钮。
    canvas.addEventListener('wheel', event => event.stopImmediatePropagation(), {capture:true});

    const raycaster = new T.Raycaster();
    let tap;
    canvas.addEventListener('pointerdown', event => {
      tap = event.isPrimary && event.button === 0 ? {id:event.pointerId, x:event.clientX, y:event.clientY} : null;
    });
    const moved = event => tap && Math.hypot(event.clientX - tap.x, event.clientY - tap.y) > 6;
    canvas.addEventListener('pointermove', event => { if (moved(event)) tap = null; });
    canvas.addEventListener('pointercancel', () => { tap = null; });
    canvas.addEventListener('pointerup', event => {
      const click = !lost && tap?.id === event.pointerId && !moved(event);
      tap = null;
      if (!click) return;
      const rect = canvas.getBoundingClientRect();
      const point = new T.Vector2((event.clientX - rect.left) / rect.width * 2 - 1,
        1 - (event.clientY - rect.top) / rect.height * 2);
      raycaster.setFromCamera(point, camera);
      const hit = raycaster.intersectObjects(targets, false)[0];
      if (hit) select(hit.object.userData.layer);
    });

    const turn = new T.Vector3();
    const angles = {ArrowLeft:1, ArrowRight:-1, ArrowUp:1, ArrowDown:-1};
    const keyActions = {'+':actions.in, '=':actions.in, '-':actions.out, Home:actions.reset};
    canvas.addEventListener('keydown', event => {
      if (Object.hasOwn(keyActions, event.key)) keyActions[event.key]();
      else if (Object.hasOwn(angles, event.key)) {
        if (event.key === 'ArrowLeft' || event.key === 'ArrowRight') turn.set(0, 1, 0);
        else turn.set(1, 0, 0).applyQuaternion(camera.quaternion);
        camera.position.applyAxisAngle(turn, angles[event.key] * Math.PI / 12);
        controls.update();
      } else return;
      event.preventDefault();
    });

    canvas.addEventListener('webglcontextlost', event => {
      event.preventDefault();
      lost = true;
      tap = null;
      availability(false);
    });
    canvas.addEventListener('webglcontextrestored', () => {
      lost = false;
      availability(true);
    });
    new ResizeObserver(resize).observe(viewport);
    return {setLayers, resize};
  }

  const cutaway = {create, cutSurface, sectionGeometry};
  if (typeof module === 'object' && module.exports) module.exports = cutaway;
  else root.EarthCutaway = cutaway;
})(typeof window === 'undefined' ? globalThis : window);
