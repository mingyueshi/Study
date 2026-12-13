/* 六项工程共用的讲解、预测和本机自评。模型与课程数据分别由当前档案提供。 */
(() => {
  'use strict';
  const page = document.querySelector('.works-page');
  const lab = page.querySelector('.works-lab');
  const find = selector => page.querySelector(selector);
  const toggle = (btn, on) => btn.setAttribute('aria-pressed', String(on));

  function photos() {
    const switcher = find('[data-photo-toggle]');
    const empty = find('[data-gallery-empty]');
    const update = image => {
      image.closest('.works-media').classList.toggle('is-off', !image.naturalWidth);
      if (empty) empty.hidden = !!find('.works-gallery .works-media:not(.is-off)');
      if (switcher) {
        const available = find('.works-card .works-media:not(.is-off)');
        switcher.disabled = !available;
        if (!available) {
          page.classList.remove('show-photos');
          toggle(switcher, false);
          switcher.textContent = '实景暂不可用';
        }
      }
    };
    page.querySelectorAll('.works-media img').forEach(image => {
      image.addEventListener('error', () => update(image));
      image.addEventListener('load', () => update(image));
      if (image.complete) update(image);
    });
    if (switcher) {
      switcher.hidden = false;
      switcher.onclick = () => {
        const enabled = page.classList.toggle('show-photos');
        if (enabled) page.querySelectorAll('.works-cover img').forEach(image => { image.loading = 'eager'; });
        toggle(switcher, enabled);
        switcher.textContent = enabled ? '切回插画' : '切换实景（需联网）';
      };
    }
  }

  function progress() {
    const marks = [...page.querySelectorAll('[data-mark]')];
    const ids = new Set(marks.map(el => el.dataset.mark));
    const key = id => 'great-works:explained:v1:' + page.dataset.reader + ':' + id;
    const noted = new Set();
    const button = find('[data-mastered]');
    function display() {
      marks.forEach(el => { el.hidden = !noted.has(el.dataset.mark); });
      const count = find('[data-count]');
      count.hidden = false;
      count.textContent = '我能讲清 ' + noted.size + ' / ' + ids.size + ' 项 · 本机自评';
      if (button) {
        const done = noted.has(lab.dataset.work);
        toggle(button, done);
        button.textContent = done ? '✓ 已讲清 · 撤销' : '我能讲清了';
      }
    }
    function load() {
      try {
        for (const id of ids) {
          if (localStorage.getItem(key(id)) === '1') noted.add(id);
          else noted.delete(id);
        }
      } catch { /* 禁用存储也可以在本页自评。 */ }
      display();
    }
    load();
    window.addEventListener('pageshow', event => { if (event.persisted) load(); });
    window.addEventListener('storage', event => {
      if (!event.key || event.key.startsWith('great-works:explained:')) load();
    });
    if (!button) return;
    button.onclick = () => {
      const id = lab.dataset.work;
      const done = !noted.has(id);
      if (done) noted.add(id);
      else noted.delete(id);
      display();
      const note = find('[data-saved]');
      note.hidden = false;
      try {
        if (done) localStorage.setItem(key(id), '1');
        else localStorage.removeItem(key(id));
        note.textContent = done ? '已记在这个浏览器的工程目录中。' : '已撤销这一站的自评。';
      } catch {
        note.textContent = '浏览器无法保存，这次自评只在当前页生效。';
      }
    };
  }

  function predictions(data) {
    const panel = find('#works-guesses');
    const open = find('[data-guess]');
    const turn = find('[data-turn]');
    const choices = find('[data-choices]');
    const retry = find('[data-retry]');
    const pass = find('[data-pass]');
    const reveal = find('[data-reveal]');
    const reason = find('[data-reason]');
    const guesses = [];
    open.onclick = () => {
      panel.hidden = !panel.hidden;
      open.setAttribute('aria-expanded', String(!panel.hidden));
      open.textContent = panel.hidden ? (guesses.length ? '查看猜想' : '一起猜') : '收起猜想';
    };
    function reset() {
      guesses.length = 0;
      turn.textContent = '孩子先选一个，家长先不看。';
      choices.hidden = false;
      reason.hidden = retry.hidden = reveal.hidden = pass.hidden = true;
    }
    reset();
    retry.onclick = () => {
      reset();
      choices.firstElementChild.focus();
    };
    pass.onclick = () => {
      pass.hidden = true;
      choices.hidden = false;
      turn.textContent = '家长选一个，先别问孩子选了哪一项。';
      choices.firstElementChild.focus();
    };
    choices.querySelectorAll('button').forEach(button => {
      button.onclick = () => {
        guesses.push(Number(button.dataset.choice));
        choices.hidden = true;
        retry.hidden = false;
        if (guesses.length === 1) {
          turn.textContent = '已藏好孩子的猜想。现在把屏幕交给家长。';
          pass.hidden = false;
          pass.focus({preventScroll: true});
        } else {
          turn.textContent = '两个人都选好了。操作模型后再揭晓吧！';
          reveal.hidden = false;
          reveal.focus({preventScroll: true});
        }
      };
    });
    reveal.onclick = () => {
      turn.textContent = '孩子猜「' + data.choices[guesses[0]] + '」，家长猜「' +
        data.choices[guesses[1]] + '」。模型支持「' + data.choices[data.answer] + '」。';
      reason.hidden = false;
      reveal.hidden = true;
      turn.focus();
    };
    return reset;
  }

  function presentation(svg) {
    const dialog = find('dialog');
    const home = lab.parentNode;
    const button = find('[data-focus]');
    const marker = find('[data-pointer]');
    const clear = find('[data-clear-pointer]');
    const freeze = find('[data-freeze]');
    const still = find('.works-still');
    const image = still.querySelector('img');
    // 把独立图存为当前页的静态快照，避免两份内联 SVG 互相引用同名图案和裁剪路径。
    freeze.onclick = () => {
      const capture = still.hidden;
      if (capture) {
        const copy = svg.cloneNode(true);
        copy.setAttribute('font-family', 'system-ui, sans-serif');
        image.src = 'data:image/svg+xml;charset=utf-8,' + encodeURIComponent(new XMLSerializer().serializeToString(copy));
        still.querySelector('figcaption').textContent = '刚才 · ' +
          [...find('[data-readings]').children].map(el => el.textContent).join('，');
      } else {
        image.removeAttribute('src');
      }
      still.hidden = find('.works-live').hidden = !capture;
      toggle(freeze, capture);
      freeze.textContent = capture ? '结束对照' : '留图对照';
    };
    if (!dialog.showModal) button.hidden = true;
    clear.onclick = () => {
      marker.setAttribute('visibility', 'hidden');
      clear.hidden = true;
    };
    svg.addEventListener('click', event => {
      const matrix = svg.getScreenCTM();
      if (!matrix) return;
      const p = new DOMPoint(event.clientX, event.clientY).matrixTransform(matrix.inverse());
      marker.setAttribute('transform', 'translate(' + p.x + ' ' + p.y + ')');
      marker.setAttribute('visibility', 'visible');
      clear.hidden = false;
    });
    button.onclick = () => {
      if (dialog.open) return dialog.close();
      dialog.append(lab);
      button.textContent = '退出讲解';
      button.removeAttribute('aria-haspopup');
      dialog.showModal();
      dialog.scrollTop = 0;
      button.focus({preventScroll: true});
    };
    dialog.addEventListener('close', () => {
      home.append(lab);
      button.textContent = '放大讲解';
      button.setAttribute('aria-haspopup', 'dialog');
      button.focus({preventScroll: true});
    });
  }

  function experiment(model) {
    const data = JSON.parse(find('#works-lab-data').textContent);
    const scene = find('.works-scene');
    const undo = find('[data-undo]');
    const steps = [];
    const actions = [...lab.querySelectorAll('[data-action]')];
    const hint = find('[data-hint]');
    const tip = find('[data-tip]');
    const swap = find('[data-swap]');
    const resetGuess = predictions(data);
    let state = model.initial();
    let swapped = false;
    let hintIndex = 0;

    function render() {
      const view = model.describe(state);
      model.draw(scene, state);
      find('[data-readings]').replaceChildren(...view.readings.map(text => {
        const reading = document.createElement('span');
        reading.textContent = text;
        return reading;
      }));
      find('#model-name').textContent = data.title + '。' + view.readings.join('，');
      find('[data-feedback]').textContent = view.message;
      find('[data-success]').hidden = !view.solved;
      undo.disabled = !steps.length;
      for (const [i, button] of actions.entries()) {
        const key = button.dataset.action;
        button.textContent = view.labels?.[key] || data.actions[i][1];
        button.disabled = !!view.disabled?.includes(key);
        if (view.pressed) toggle(button, view.pressed.includes(key));
      }
    }
    function roles() {
      const [a, b] = data.roles;
      find('[data-roles]').textContent = '家长当' + (swapped ? b : a) + '，孩子当' + (swapped ? a : b);
      find('[data-goal]').textContent = swapped ? data.swap : data.goal;
      find('[data-discuss]').textContent = swapped ? data.goal : data.swap;
      toggle(swap, swapped);
      swap.textContent = swapped ? '换回角色' : '交换角色';
    }
    swap.onclick = () => { swapped = !swapped; roles(); };
    hint.onclick = () => {
      tip.hidden = hintIndex === data.hints.length;
      tip.textContent = data.hints[hintIndex] || '';
      hintIndex = tip.hidden ? 0 : hintIndex + 1;
      hint.textContent = tip.hidden ? '给点提示' : hintIndex === data.hints.length ? '收起提示' : '再给点提示';
    };
    actions.forEach(btn => {
      btn.onclick = () => {
        const next = model.step(state, btn.dataset.action);
        if (next === state) return;
        steps.push(state);
        if (steps.length > 100) steps.shift();
        state = next;
        render();
      };
    });
    undo.onclick = () => {
      if (steps.length) state = steps.pop();
      render();
    };
    find('[data-reset]').onclick = () => {
      state = model.initial();
      steps.length = 0;
      swapped = false;
      roles();
      resetGuess();
      find('[data-guess]').textContent = find('#works-guesses').hidden ? '一起猜' : '收起猜想';
      hintIndex = 0;
      tip.hidden = true;
      hint.textContent = '给点提示';
      find('[data-clear-pointer]').click();
      if (!find('.works-still').hidden) find('[data-freeze]').click();
      render();
    };
    presentation(scene);
    render();
    find('[data-fallback]').hidden = true;
    lab.querySelectorAll('[data-interactive]').forEach(el => { el.hidden = false; });
  }

  photos();
  progress();
  if (lab && window.WorksModel) experiment(window.WorksModel);
})();
