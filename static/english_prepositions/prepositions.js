/* 时空指南共用点读、苏苏的两段互动、时间层次与易混对照。 */
'use strict';

(() => {
  const root = document.querySelector('[data-prep]');
  if (!root) return;

  /* 点读：朗读中的按钮高亮，失败时在所在一节提示。 */
  const UNAVAILABLE = '暂时无法点读，请检查设备是否有可用的英语语音。';
  let playing;
  function stopSpeech() {
    if (!playing) return;
    playing.button.removeAttribute('data-playing');
    playing = null;
    window.speechSynthesis?.cancel();
  }

  function say(button) {
    const feedback = button.closest('[data-prep-unit], .prep-section')?.querySelector('[data-prep-audio]');
    if (playing) playing.button.removeAttribute('data-playing');
    const playback = {button};
    playing = playback;
    if (feedback) feedback.textContent = '';
    button.setAttribute('data-playing', '');

    function finish(message = '') {
      if (playing !== playback) return;
      button.removeAttribute('data-playing');
      if (feedback) feedback.textContent = message;
      playing = null;
    }
    if (!window.SpeechKit) {
      finish(UNAVAILABLE);
      return;
    }
    window.SpeechKit.speak(button.dataset.prepSay, {
      lang: 'en-US', rate: .85,
      onend: () => finish(),
      onerror: ({error}) => finish(['canceled', 'interrupted'].includes(error) ? '' : UNAVAILABLE),
    });
  }

  /* 盒内和箱盖上的落点不同。 */
  const CAT_AT = {box: [107, 150], lid: [107, 116], table: [244, 126], door: [404, 204]};
  const scene = root.querySelector('[data-prep-scene]');
  const cat = scene.querySelector('[data-prep-cat]');
  const sceneLabel = scene.querySelector('title');
  const spots = [...root.querySelectorAll('[data-prep-spot]')];
  function showSpot(spot) {
    const current = spots.find((button) => button.dataset.prepSpot === spot);
    if (!current) return;
    cat.style.visibility = 'visible';
    scene.classList.toggle('is-closed', spot === 'lid');
    cat.style.transform = `translate(${CAT_AT[spot][0]}px, ${CAT_AT[spot][1]}px)`;
    sceneLabel.textContent = current.querySelector('.prep-zh').textContent;
    spots.forEach((button) => button.setAttribute('aria-pressed', String(button === current)));
  }

  // 观察、看图和听指令共用同一套图片与例句。每轮四个位置各出现一次。
  const room = root.querySelector('#observe');
  const part = (name) => room.querySelector('[data-cat-' + name + ']');
  const modes = [...room.querySelectorAll('[data-cat-mode]')];
  const intro = part('intro').textContent;
  let mode = 'learn';
  let round = [];
  let step = 0;

  function startMode(next) {
    stopSpeech();
    mode = next;
    modes.forEach((b) => b.setAttribute('aria-pressed', String(b.dataset.catMode === mode)));
    const observe = mode === 'learn';
    const listen = mode === 'listen';
    room.querySelector('[data-prep-spots]').hidden = !observe;
    part('takeaway').hidden = !observe;
    part('task').hidden = observe;
    part('targets').hidden = !listen;
    part('look').hidden = listen;
    part('listen').hidden = !listen;
    part('intro').textContent = observe ? intro : listen
      ? '听一听，再点图下的位置，把苏苏放到那里。' : '看苏苏在哪儿，选一个词补全句子。';
    room.querySelector('[data-prep-audio]').textContent = '';
    if (observe) {
      showSpot('box');
      return;
    }
    round = [...spots];
    for (let i = round.length - 1; i > 0; i--) {
      const j = Math.floor(Math.random() * (i + 1));
      [round[i], round[j]] = [round[j], round[i]];
    }
    step = 0;
    askCat();
  }

  function askCat() {
    stopSpeech();
    const item = round[step].dataset;
    part('step').textContent = '第 ' + (step + 1) + ' / ' + round.length + ' 题';
    part('script').closest('details').open = false;
    part('script').textContent = item.instruction;
    part('question').textContent = item.question;
    part('feedback').textContent = '';
    part('solved').hidden = true;
    part('sound').dataset.prepSay = item.instruction;
    part('read').dataset.prepSay = item.prepSay;
    room.querySelectorAll('[data-cat-target], [data-cat-word]').forEach((b) => {
      b.removeAttribute('aria-disabled');
      b.removeAttribute('aria-pressed');
    });
    if (mode === 'listen') {
      scene.classList.remove('is-closed');
      sceneLabel.textContent = '空房间里有纸箱、桌子和门，听指令把猫放到对应位置。';
      cat.style.visibility = 'hidden';
      say(part('sound'));
    } else {
      showSpot(item.prepSpot);
    }
  }

  function checkCat(button) {
    if (!part('solved').hidden) return;
    const item = round[step].dataset;
    const listen = mode === 'listen';
    if (listen) showSpot(button.dataset.catTarget);
    const correct = listen ? button.dataset.catTarget === item.prepSpot : button.dataset.catWord === item.word;
    if (!correct) {
      part('feedback').textContent = '再试一次。' + item.hint;
      return;
    }
    button.setAttribute('aria-pressed', 'true');
    room.querySelectorAll('[data-cat-target], [data-cat-word]').forEach((b) => b.setAttribute('aria-disabled', 'true'));
    part('question').textContent = item.prepSay;
    part('feedback').textContent = (listen ? item.prepSay + ' ' : '选对了！') + item.hint;
    part('solved').hidden = false;
    part('next').textContent = step === round.length - 1 ? '再玩一轮' : '下一题';
  }
  part('modes').hidden = false;
  room.addEventListener('click', (event) => {
    const button = event.target.closest('button');
    if (!button) return;
    if (button.hasAttribute('data-cat-mode')) startMode(button.dataset.catMode);
    if (button.hasAttribute('data-cat-target') || button.hasAttribute('data-cat-word')) checkCat(button);
    if (button.hasAttribute('data-cat-next')) {
      if (++step === round.length) startMode(mode);
      else askCat();
      (mode === 'listen' ? part('sound') : room.querySelector('[data-cat-word]')).focus();
    }
  });

  // 行程的最后一步留给孩子自主复述，提示和整段点读都沿用前五步的答案。
  const trip = root.querySelector('#journey');
  const stops = [...trip.querySelectorAll('[data-stop], [data-trip-retell]')];
  const markers = [...trip.querySelectorAll('.prep-route li')];
  let station = 0;
  function visit(index, focus = true) {
    if (focus) stopSpeech();
    station = index;
    markers.forEach((marker, i) => {
      if (i === station) marker.setAttribute('aria-current', 'step');
      else marker.removeAttribute('aria-current');
      marker.classList.toggle('is-done', i < station);
      stops[i].hidden = i !== station;
    });
    const stop = stops[index];
    if (stop.hasAttribute('data-stop')) {
      stop.querySelector('[data-trip-choices]').hidden = false;
      stop.querySelector('[data-trip-blank]').textContent = '___';
      stop.querySelector('[data-trip-explain]').hidden = true;
      stop.querySelector('[data-trip-feedback]').textContent = '';
      stop.querySelector('[data-trip-next]').hidden = false;
    } else {
      stop.querySelector('details').open = false;
      stop.querySelector('[data-trip-reset]').hidden = false;
    }
    trip.querySelector('[data-prep-audio]').textContent = '';
    if (focus) {
      stop.querySelector('h3').focus({preventScroll: true});
      trip.querySelector('.prep-trip').scrollIntoView({block: 'nearest'});
    }
  }
  trip.addEventListener('click', (event) => {
    const button = event.target.closest('button');
    if (!button) return;
    if (button.hasAttribute('data-trip-next')) visit(station + 1);
    if (button.hasAttribute('data-trip-reset')) visit(0);
    if (!button.hasAttribute('data-trip-pick')) return;
    const stop = stops[station];
    const correct = button.dataset.tripPick === stop.dataset.key;
    stop.querySelector('[data-trip-feedback]').textContent = correct
      ? (stop.dataset.key ? '说对了！' : '对，这里不填。') : stop.dataset.hint;
    if (correct) {
      stop.querySelector('[data-trip-choices]').hidden = true;
      stop.querySelector('[data-trip-blank]').textContent = stop.dataset.key;
      stop.querySelector('[data-trip-explain]').hidden = false;
      stop.querySelector('[data-trip-next]').focus();
    }
  });
  visit(0, false);

  // 十组共用一块阅读空间。支持目录、从练习回看、浏览器前进后退和直接打开旧链接。
  const pairMenu = root.querySelector('.prep-pair-menu');
  const pairs = [...root.querySelectorAll('.prep-pair')];
  const allPairs = pairMenu.querySelector('[data-pairs-all]');
  let selected = pairs[0].id;
  function compare(id, expanded = false) {
    selected = id;
    pairs.forEach((pair) => { pair.hidden = !expanded && pair.id !== id; });
    root.querySelectorAll('[data-pair-group]').forEach((h) => { h.hidden = !expanded; });
    pairMenu.querySelectorAll('a').forEach((link) => {
      if (!expanded && link.hash === '#' + id) link.setAttribute('aria-current', 'true');
      else link.removeAttribute('aria-current');
    });
    allPairs.setAttribute('aria-pressed', String(expanded));
    allPairs.textContent = expanded ? '只看一组' : '全部展开';
  }
  function reveal(hash) {
    const id = hash.slice(1);
    if (pairs.some(pair => pair.id === id)) compare(id);
    if (id.startsWith('credit-')) root.querySelector('.prep-references').open = true;
  }
  compare(selected);
  reveal(location.hash);
  pairMenu.hidden = false;
  pairMenu.addEventListener('click', event => {
    const link = event.target.closest('a');
    if (!link || event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return;
    event.preventDefault();
    // 切换对照时把按钮留在眼前，来自其他章节的深链接则直接定位到卡片。
    history.replaceState(history.state, '', link.hash);
    reveal(link.hash);
  });
  allPairs.addEventListener('click', () => compare(selected, allPairs.getAttribute('aria-pressed') !== 'true'));
  root.addEventListener('click', event => {
    const link = event.target.closest('a[href^="#"]');
    if (link && !event.defaultPrevented && !event.metaKey && !event.ctrlKey && !event.shiftKey) reveal(link.hash);
  });
  window.addEventListener('hashchange', () => {
    reveal(location.hash);
    if (/^#(pair-|credit-)/.test(location.hash)) document.getElementById(location.hash.slice(1))?.scrollIntoView();
  });

  /* 嵌套图：服务端已把第一层标为当前；有脚本时只列当前一层的说法。 */
  const levelButtons = [...root.querySelectorAll('[data-prep-level]')];
  const frames = [...root.querySelectorAll('[data-prep-frame]')];
  const levelPanels = [...root.querySelectorAll('[data-prep-level-panel]')];
  function showLevel(id) {
    levelButtons.forEach((button) => button.setAttribute('aria-pressed', String(button.dataset.prepLevel === id)));
    frames.forEach((frame) => frame.classList.toggle('is-current', frame.dataset.prepFrame === id));
    levelPanels.forEach((panel) => { panel.hidden = panel.dataset.prepLevelPanel !== id; });
  }

  root.addEventListener('click', (event) => {
    const button = event.target.closest('button');
    if (button && button.hasAttribute('data-prep-say')) say(button);
    if (button && button.hasAttribute('data-prep-spot')) showSpot(button.dataset.prepSpot);
    if (button && button.hasAttribute('data-prep-level')) showLevel(button.dataset.prepLevel);
    const label = event.target.closest('[data-prep-frame-label]');
    if (label) showLevel(label.dataset.prepFrameLabel);
  });

  window.addEventListener('pagehide', stopSpeech);

  showLevel(levelButtons[0].dataset.prepLevel);
  root.querySelector('[data-prep-levels]').hidden = false;
  root.querySelector('[data-prep-level-panels]').dataset.live = '';
})();
