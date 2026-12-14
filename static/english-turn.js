/* 口头练习只改变本页的展示。切换条件仍由各专题生成例句、读音与深链接。 */
'use strict';

(() => {
  const stage = document.querySelector('[data-turn-stage]');
  if (!stage) return;
  const kind = stage.dataset.turnStage;
  const form = stage.querySelector('form');
  const get = name => stage.querySelector('[data-' + name + ']');
  const panel = get('turn-panel');
  const reveal = get('turn-reveal');
  const next = get('turn-next');
  const switches = stage.querySelectorAll('[data-turn-mode]');
  const role = get('turn-role');
  const cue = get('turn-cue');
  const source = get('turn-source');
  const pick = items => items[Math.floor(Math.random() * items.length)];
  let mode = 'study';
  let adult = false;

  // 放在结果前，保留原控件顺序和「比一比」的观察图。
  get('turn-answer').before(panel);
  get('turn-switch').hidden = false;

  function cover(hidden) {
    stage.toggleAttribute('data-turn-covered', hidden);
    reveal.setAttribute('aria-expanded', String(!hidden));
    reveal.textContent = hidden ? '揭晓例句' : '再说一次';
  }

  function showPrompt() {
    const player = '轮到' + (adult ? '家长' : '孩子') + (mode === 'order' ? '当店员' : '说');
    if (role.textContent !== player) role.textContent = player;
    if (mode === 'order') {
      order.selection();
      return;
    }
    let question;
    if (kind === 'comparison') {
      const remaining = Number(form.elements.count.value) - form.querySelectorAll('[name="item"]:checked').length;
      reveal.disabled = remaining > 0;
      question = remaining > 0 ? '再选 ' + remaining + ' 样物品，凑齐后比一比。'
        : form.querySelector('[name="direction"]:checked + span').textContent + '，用英语说出结果。';
    } else if (kind === 'lab') {
      const example = stage.querySelector('[data-lab-example]:not([hidden]) [data-lab-mode]:not([hidden])');
      const original = example.querySelector('.lab-original span');
      source.hidden = !original;
      source.textContent = original ? original.textContent : '';
      const translation = example.querySelector('.lab-translation').textContent;
      question = original ? '换成' + (form.elements.mode.value === 'question' ? '问句' : '否定句') + '「' + translation + '」'
        : '用英语说「' + translation + '」';
    } else if (kind === 'timeline') {
      question = '用英语说「' + get('timeline-current').querySelector('.timeline-translation').textContent + '」';
    } else {
      const customer = stage.querySelector('[data-shop-line="customer"] .shop-dialogue-cn');
      question = '当顾客，用英语点单「' + customer.textContent + '」';
    }
    cue.textContent = question;
  }

  function draw() {
    // 一次更新整组选择，避免逐项切换时播报中间结果。确保新题不同于上一题。
    const names = [...new Set(Array.from(form.querySelectorAll('[type="radio"]'), input => input.name))];
    const previous = names.map(name => form.elements[name].value);
    const first = Array.from(form.elements[names[0]]);
    for (const name of names) pick(form.elements[name]).checked = true;
    if (names.every((name, index) => form.elements[name].value === previous[index])) {
      pick(first.filter(input => !input.checked)).checked = true;
    }
    if (kind === 'comparison') {
      const choices = Array.from(form.querySelectorAll('[type="checkbox"]'));
      for (const input of choices) input.checked = false;
      for (let i = 0; i < Number(form.elements.count.value); i++) {
        pick(choices.filter(input => !input.checked)).checked = true;
      }
    }
    form.dispatchEvent(new Event('change', {bubbles: true}));
  }

  function setMode(value) {
    if (mode === value) return;
    stopAudio();
    mode = value;
    adult = false;
    for (const button of switches) button.setAttribute('aria-pressed', String(button.dataset.turnMode === mode));
    panel.hidden = mode === 'study';
    stage.toggleAttribute('data-turn-active', !panel.hidden);
    cover(!panel.hidden);
    if (panel.hidden) return;
    const listening = mode === 'order';
    reveal.hidden = listening;
    next.textContent = listening ? '换一单' : '抽一题';
    if (order) order.toggle(listening);
    showPrompt();
    panel.scrollIntoView({block: 'nearest'});
  }

  for (const button of switches) button.addEventListener('click', () => setMode(button.dataset.turnMode));
  function exit() {
    const button = stage.querySelector('[data-turn-mode="' + mode + '"]');
    setMode('study');
    button.focus();
  }
  get('turn-exit').addEventListener('click', exit);
  stage.addEventListener('keydown', event => {
    if (mode !== 'study' && event.key === 'Escape' && !event.defaultPrevented) {
      event.preventDefault();
      exit();
    }
  });
  // 目录锚点包括已遮住的对照区。点目录或沿浏览器历史返回时先恢复普通阅读。
  function follow(hash) {
    if (mode !== 'study' && hash.startsWith('#') && hash !== '#' + stage.id) setMode('study');
  }
  stage.closest('article').addEventListener('click', event => {
    const link = event.target.closest('a[href^="#"]');
    if (link) follow(link.hash);
  });
  window.addEventListener('hashchange', () => follow(location.hash));
  get('turn-swap').addEventListener('click', () => {
    stopAudio();
    adult = !adult;
    cover(true);
    if (mode === 'order') order.draw();
    showPrompt();
  });
  next.addEventListener('click', () => {
    stopAudio();
    if (mode === 'order') {
      cover(true);
      order.draw();
      showPrompt();
    } else draw();
  });
  reveal.addEventListener('click', () => {
    stopAudio();
    const covered = stage.hasAttribute('data-turn-covered');
    cover(!covered);
    if (covered) {
      const line = stage.querySelector('.timeline-sentence, .ec-result-en, .shop-dialogue-en, [data-lab-example]:not([hidden]) [data-lab-mode]:not([hidden]) .lab-sentence');
      line?.scrollIntoView({block: 'nearest'});
    }
  });
  // 在各页更新 live 区域以前遮住上一题，防止读屏器读出新答案。
  form.addEventListener('change', () => {
    if (mode !== 'study') cover(true);
  }, true);
  form.addEventListener('change', () => {
    if (mode !== 'study') showPrompt();
  });

  let playId = 0;
  function stopAudio() {
    playId++;
    stage.removeAttribute('data-order-playing');
    window.TTS?.stopSequence();
  }

  function shopOrders() {
    const products = JSON.parse(document.getElementById('english-shop-products').textContent);
    const tickets = Object.values(products).flatMap(product => Object.values(product.dialogues)
      .map(line => ({product: product.id, quantity: line.quantity, sentence: line.customer.en})));
    const listen = get('order-listen');
    const text = get('order-text');
    const line = document.getElementById('order-line');
    const check = get('order-check');
    const feedback = get('order-feedback');
    const status = get('order-status');
    let ticket, ready = false, delivered = false, count = 0;

    function showText(visible) {
      text.setAttribute('aria-expanded', String(visible));
      text.textContent = visible ? '收起文字' : '看文字';
      line.hidden = !visible;
      line.textContent = visible ? ticket.sentence : '';
      if (visible) enableCheck();
    }
    function enableCheck() {
      ready = true;
      check.disabled = !stage.hasAttribute('data-turn-covered');
    }
    function draw() {
      ticket = pick(tickets.filter(item => item !== ticket &&
        (item.product !== form.elements.product.value || item.quantity !== form.elements.quantity.value)));
      ready = delivered = false;
      listen.textContent = '听订单';
      showText(false);
      status.textContent = '';
    }
    function selection() {
      cue.textContent = '听订单，选商品和数量。';
      get('order-count').textContent = '已配好 ' + count + ' 单';
      check.disabled = !ready;
      feedback.textContent = '';
    }
    function toggle(active) {
      get('order').hidden = check.hidden = feedback.hidden = !active;
      if (active) {
        count = 0;
        draw();
      }
    }
    text.addEventListener('click', () => showText(line.hidden));
    stage.addEventListener('click', event => {
      if (stage.hasAttribute('data-order-playing') && event.target.closest('[data-shop-say]')) stopAudio();
    });
    listen.addEventListener('click', () => {
      stopAudio();
      const id = playId;
      status.textContent = '';
      stage.setAttribute('data-order-playing', '');
      const failed = () => {
        if (id !== playId) return;
        stage.removeAttribute('data-order-playing');
        status.textContent = '暂时无法朗读，先看英文订单，也可以请家长读。';
        showText(true);
      };
      if (!window.TTS) return failed();
      window.TTS.speak(ticket.sentence, {
        lang: 'en-US', rate: 0.82,
        onend: () => {
          if (id !== playId) return;
          stage.removeAttribute('data-order-playing');
          listen.textContent = '再听一次';
          enableCheck();
        },
        onerror: failed,
      });
    });
    check.addEventListener('click', () => {
      const product = form.elements.product.value === ticket.product;
      const quantity = form.elements.quantity.value === ticket.quantity;
      if (!product || !quantity) {
        feedback.textContent = !product && !quantity ? '再听一次，留意买什么、要多少。'
          : product ? '商品找对了，再听听要多少。' : '数量对了，再听听要拿什么。';
        return;
      }
      stopAudio();
      if (!delivered) count++;
      delivered = true;
      showPrompt();
      check.disabled = true;
      cover(false);
      feedback.textContent = '配齐了！用店员的那句话确认一下吧。';
      stage.querySelector('[data-shop-line="clerk"]').scrollIntoView({block: 'nearest'});
    });
    return {toggle, draw, selection};
  }
  const order = kind === 'shop' ? shopOrders() : null;
  window.addEventListener('pagehide', stopAudio);
})();
