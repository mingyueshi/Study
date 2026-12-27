/* 同一张图的各项练习分别保留本页进度，不改词卡的掌握标记。 */
(() => {
  'use strict';
  const root = document.querySelector('.mm');
  if (!root) return;
  const $ = selector => root.querySelector(selector);
  const maps = JSON.parse(document.getElementById('mind-maps-data').textContent);
  const map = maps.find(item => item.id === root.dataset.map);
  const nodes = map.nodes;
  const byId = new Map(nodes.map(item => [item.id, item]));
  const cards = [...root.querySelectorAll('.mm-branch')];
  const dialog = $('.mm-dialog');
  const board = $('.mm-board');
  const bank = $('.mm-bank');
  const prompt = $('#mm-question');
  const message = $('#mm-message');
  const quiz = $('.mm-quiz');
  const listen = $('.mm-listen');
  const listenToggle = $('.mm-listen-toggle');
  const partnerModes = $('.mm-partner-modes');
  const connect = $('.mm-connect');
  const connectToggle = $('.mm-connect-toggle');
  const coverToggle = $('.mm-cover-toggle');
  const photoToggle = $('.mm-photo-toggle');
  const spellToggle = $('.mm-spell-toggle');
  const photosOnly = () => mode === 'recall' && photoToggle?.querySelector('input').checked;
  const spelling = () => mode === 'quiz' && spellToggle?.querySelector('input').checked && !round.question?.showChoices;
  const choosing = () => mode === 'quiz' || mode === 'partner';
  const listening = () => mode === 'listen' || mode === 'audioPartner';
  const talk = $('.mm-talk');
  const rounds = {};
  const school = map.id === 'school';
  const builder = () => mode === 'talk' && school;
  let mode = 'look';
  let detail;
  let round;
  let speech = 0;

  function stopAudio() {
    speech++;
    window.TTS?.stopSequence();
    root.querySelectorAll('.mm-speech').forEach(el => { el.hidden = true; });
  }

  // 用共用的发音人、音量和语速。失败时在当前练习或对话框内提示，仍可看文字作答。
  root.addEventListener('click', event => {
    const trigger = event.target.closest('[data-say]');
    if (!trigger) return;
    event.stopPropagation(); // 由这里传入失败处理，避免页面级点读委托再读一遍。
    readEnglish(trigger.dataset.say);
  });

  function readEnglish(text) {
    stopAudio();
    const id = speech;
    const status = $(dialog.open ? '.mm-dialog .mm-speech' : '.mm-sheet .mm-speech');
    const fail = () => {
      if (id !== speech) return;
      status.textContent = listening() && !round.revealed
        ? '暂时无法点读。可以点“中文提示”继续，或在朗读设置中选择其他发音人。'
        : '暂时无法点读。可以先看英文跟读，或在朗读设置中选择其他发音人。';
      status.hidden = false;
    };
    if (!window.TTS) return fail();
    window.TTS.speak(text, {lang: 'en-US', onerror: fail});
  }

  function element(tag, text, className) {
    const el = document.createElement(tag);
    if (text) el.textContent = text;
    if (className) el.className = className;
    return el;
  }

  function button(label, handler, className) {
    const el = element('button', label, className);
    el.type = 'button';
    if (handler) el.addEventListener('click', handler);
    return el;
  }

  function sayButton(text) {
    const el = button('', null, 'mm-audio');
    el.setAttribute('aria-label', '朗读 ' + text);
    el.dataset.say = text;
    el.append($('.mm-hub svg').cloneNode(true));
    return el;
  }

  function credit(container, photo) {
    container.replaceChildren();
    const links = [[photo.author, photo.url]];
    if (photo.author_url) links.push([photo.author_url, photo.author_url]);
    links.push([photo.license, photo.license_url]);
    for (const [name, url] of links) {
      const a = element('a', name);
      a.href = url;
      a.target = '_blank';
      a.rel = 'noopener noreferrer';
      container.append(container.childNodes.length ? ' · ' : '摄影 ', a);
    }
  }

  // 曲线和节点使用同一块画布；按真实排版计算端点，缩放、切换侧栏和字号后仍然相连。
  function drawLines() {
    const print = $('.mm-paper').clientWidth > 0;
    const target = print ? $('.mm-paper') : board;
    if (!target.clientWidth) return;
    const svg = target.querySelector('.mm-lines');
    const rect = target.getBoundingClientRect();
    const hub = $(print ? '.mm-paper-hub' : '.mm-hub').getBoundingClientRect();
    const center = (hub.top + hub.height / 2 - rect.top) * 1000 / rect.height;
    const fragment = document.createDocumentFragment();
    const vertical = !print && getComputedStyle(board).getPropertyValue('--stack').trim() === '1';
    const branches = print ? target.querySelectorAll('article') : cards;
    branches.forEach((card, index) => {
      const box = card.getBoundingClientRect();
      const left = box.left < hub.left;
      const x = ((vertical ? box.left : left ? box.right : box.left) - rect.left) * 1000 / rect.width;
      const y = (box.top + box.height / 2 - rect.top) * 1000 / rect.height;
      const path = document.createElementNS('http://www.w3.org/2000/svg', 'path');
      const mid = (500 + x) / 2;
      const spine = x * 0.34;
      path.setAttribute('d', vertical
        ? `M500 ${center} H${spine} V${y} H${x}`
        : `M500 ${center} C${mid} ${center} ${mid} ${y} ${x} ${y}`);
      path.style.stroke = getComputedStyle(cards[index]).getPropertyValue('--twig');
      fragment.append(path);
    });
    svg.replaceChildren(fragment);
  }
  const resize = new ResizeObserver(drawLines);
  resize.observe(board);
  resize.observe($('.mm-paper'));
  window.matchMedia('print').addEventListener('change', drawLines);

  function linkNode(id) {
    const url = new URL(location.href);
    url.searchParams.set('map', map.id);
    if (id) url.searchParams.set('node', id);
    else url.searchParams.delete('node');
    history.replaceState(null, '', url);
  }

  function openDetail(node) {
    stopAudio();
    detail = node;
    const learning = mode === 'look';
    if (learning) linkNode(node.id);
    const photo = $('.mm-dialog img');
    photo.src = node.photo.src;
    photo.alt = node.photo.alt;
    credit($('.mm-dialog figcaption'), node.photo);
    $('#mm-term').textContent = node.en;
    const speaker = dialog.querySelector('.mm-pair button');
    speaker.dataset.say = node.en;
    speaker.setAttribute('aria-label', '朗读 ' + node.en);
    $('.mm-meaning').textContent = '/' + node.ipa + '/　' + node.zh;
    $('.mm-example').dataset.say = node.sentence;
    $('.mm-example span').textContent = node.sentence;
    $('.mm-example small').textContent = node.translation;
    $('.mm-note').textContent = node.note;
    $('.mm-browse').hidden = !learning;
    $('.mm-rate').hidden = learning;
    $('.mm-browse span').textContent = (nodes.indexOf(node) + 1) + ' / ' + nodes.length;
    if (!dialog.open) dialog.showModal();
    dialog.scrollTop = 0;
  }

  function step(delta) {
    openDetail(nodes[(nodes.indexOf(detail) + delta + nodes.length) % nodes.length]);
  }
  $('[data-prev]').addEventListener('click', () => step(-1));
  $('[data-next]').addEventListener('click', () => step(1));
  dialog.addEventListener('keydown', event => {
    if (mode !== 'look') return;
    if (event.key === 'ArrowLeft') step(-1);
    if (event.key === 'ArrowRight') step(1);
  });
  dialog.addEventListener('close', () => {
    stopAudio();
    if (mode === 'look') linkNode('');
  });
  dialog.addEventListener('click', event => {
    if (event.target !== dialog) return;
    const box = dialog.getBoundingClientRect();
    if (event.clientX < box.left || event.clientX > box.right ||
        event.clientY < box.top || event.clientY > box.bottom) dialog.close();
  });

  function shuffle(items) {
    const copy = [...items];
    for (let i = copy.length - 1; i > 0; i--) {
      const j = Math.floor(Math.random() * (i + 1));
      [copy[i], copy[j]] = [copy[j], copy[i]];
    }
    return copy;
  }

  const instructions = {
    look: map.question,
    recall: '看图说英语，再点照片核对。',
    fit: '把英文放回对应的照片旁。',
    listen: map.listen_prompt || '听一个单词，选出对应的照片。',
    partner: map.id === 'join' ? '先找英文搭档，再把两个短词拼成新词。' : '看照片，按提示找出它的英文搭档。',
    audioPartner: map.audio_partner_prompt,
    connect: '先选左图，再选右图连成一对。',
    quiz: '看照片，选出符合中文意思的部分，补全句子。',
    talk: school ? '选一个人、一种动作、一样物品和一个地点。' : '看照片和中文，试着说出完整的一句话。',
  };

  function newRound(items) {
    const state = {done: new Set(), again: new Set(), chosen: null, revealed: false};
    if (mode === 'connect') {
      const half = nodes.length / 2;
      state.pool = shuffle(items ?? nodes.slice(0, half));
      // 即使只重练一对，右边也要从全部照片中挑选。
      state.targets = shuffle(nodes.slice(half));
      state.covered = false;
      state.misses = new Map();
    } else {
      state.pool = shuffle(items ?? nodes);
    }
    return state;
  }

  function focusExercise() {
    const first = mode === 'recall' ? $('.mm-branch.is-blank .mm-card')
      : listening() ? listen.querySelector('[data-replay]')
      : mode === 'connect' ? connect.querySelector('div:first-child button[aria-pressed]')
      : choosing() ? quiz.querySelector('.mm-spell input, .mm-options button:enabled')
      : mode === 'fit' ? bank.querySelector('button') : talk.querySelector('button');
    first.focus({preventScroll: true});
    first.scrollIntoView({block: 'nearest', behavior: 'instant'});
  }

  function restart(items) {
    stopAudio();
    round = rounds[mode] = newRound(items);
    paint();
    focusExercise();
  }

  function change(next) {
    stopAudio();
    mode = next;
    if (next === 'fit' && listenToggle?.querySelector('input').checked) mode = 'listen';
    if (next === 'partner') {
      if (partnerModes) mode = partnerModes.querySelector('input:checked').value;
      else if (connectToggle?.querySelector('input').checked) mode = 'connect';
    }
    root.dataset.mode = mode;
    if (mode !== 'look' && !builder() && !rounds[mode]) rounds[mode] = newRound();
    round = rounds[mode];
    root.querySelectorAll('.mm-modes button').forEach(el => {
      el.setAttribute('aria-pressed', String(el.dataset.mode === next));
    });
    $('.mm-search').hidden = mode !== 'look';
    $('.mm-more').hidden = mode !== 'look';
    $('.mm-instruction').hidden = mode !== 'look';
    $('.mm-field').hidden = !['look', 'recall', 'fit'].includes(mode);
    $('.mm-exercise').hidden = mode === 'look' || builder();
    $('.mm-progress').hidden = mode === 'look' || builder();
    $('.mm-credits').hidden = mode !== 'look' && mode !== 'connect';
    paint();
  }

  function paint() {
    const complete = round && round.done.size === round.pool.length;
    if (photoToggle) photoToggle.hidden = mode !== 'recall' || Boolean(complete);
    if (listenToggle) listenToggle.hidden = mode !== 'fit' && mode !== 'listen';
    if (partnerModes) partnerModes.hidden = !['partner', 'audioPartner', 'connect'].includes(mode);
    else if (connectToggle) connectToggle.hidden = mode !== 'partner' && mode !== 'connect';
    if (coverToggle) {
      coverToggle.hidden = mode !== 'connect' || complete;
      if (mode === 'connect') coverToggle.querySelector('input').checked = round.covered;
    }
    if (spellToggle) spellToggle.hidden = mode !== 'quiz' || complete || round.revealed;
    prompt.textContent = spelling() && !complete
      ? '看照片和中文，拼出缺少的单词。' : instructions[mode];
    $('.mm-finish').hidden = !complete;
    bank.hidden = mode !== 'fit' || complete;
    quiz.hidden = !choosing() || Boolean(complete);
    talk.hidden = mode !== 'talk' || Boolean(complete);
    message.textContent = '';
    if (round) {
      const pairs = mode === 'connect';
      $('#mm-count').textContent = '已完成 ' + round.done.size + ' / ' + round.pool.length + (pairs ? ' 对' : '');
      if (complete) {
        const n = round.again.size;
        message.textContent = n ? '这一轮完成了！还有 ' + n + (pairs ? ' 对' : ' 个分支') + '可以再练一遍。' : '这一轮完成了！';
        $('[data-retry]').hidden = !n;
        $('[data-retry]').textContent = '再练这 ' + n + (pairs ? ' 对' : ' 个');
      } else if (mode === 'recall') {
        message.textContent = photosOnly() ? map.photo_prompt : '先自己想一想。需要线索时，点分支旁的问号。';
      } else if (mode === 'fit') {
        message.textContent = '先选英文，再点照片。也可以直接拖过去。';
      }
    }
    if (!$('.mm-field').hidden) cards.forEach(paintCard);
    if (!bank.hidden) drawBank();
    if (connect) {
      connect.hidden = mode !== 'connect';
      if (!connect.hidden) drawConnections(complete);
    }
    if (listen) {
      listen.hidden = !listening() || complete;
      if (!listen.hidden) {
        listen.setAttribute('aria-label', mode === 'audioPartner' ? '听音配对' : '听音找图');
        listenForWord();
      }
    }
    if (!quiz.hidden) {
      quiz.setAttribute('aria-label', mode === 'partner' ? '找搭档' : '看图补句');
      if (mode === 'partner') findPartner();
      else fillSentence();
    }
    if (!talk.hidden) {
      if (builder()) buildSchool();
      else speakSentence();
    }
  }

  photoToggle?.addEventListener('change', paint);
  listenToggle?.addEventListener('change', () => change('fit'));
  (partnerModes || connectToggle)?.addEventListener('change', () => change('partner'));
  coverToggle?.addEventListener('change', event => {
    stopAudio();
    round.covered = event.target.checked;
    paint();
  });
  spellToggle?.addEventListener('change', () => {
    if (round.question) round.question.showChoices = false;
    paint();
    focusExercise();
  });

  function paintCard(card, index) {
    const node = nodes[index];
    const outside = Boolean(round && !round.pool.includes(node));
    const done = Boolean(round?.done.has(node.id));
    const hidden = mode !== 'look' && !(done || outside);
    card.classList.toggle('is-lit', done);
    card.classList.toggle('is-resting', outside);
    card.classList.toggle('is-blank', hidden);
    const photoOnly = Boolean(hidden && photosOnly());
    card.classList.toggle('is-photo', photoOnly);
    card.querySelector('.mm-copy').hidden = photoOnly;
    card.querySelector('.mm-card').disabled = done || outside;
    card.querySelector('.mm-card').setAttribute('aria-haspopup', mode === 'fit' ? 'false' : 'dialog');
    card.querySelector('strong').textContent = hidden ? '···' : node.en;
    const audio = card.querySelector('.mm-audio');
    audio.hidden = hidden || outside;
    const hint = card.querySelector('.mm-hint');
    hint.hidden = !hidden || mode !== 'recall';
    hint.setAttribute('aria-label', photoOnly ? '提示 · 第 ' + (index + 1) + ' 张照片' : '提示 · ' + node.zh);
    card.querySelector('.mm-group').textContent = done ? '✓ ' + node.group : node.group;
  }

  function finishItem(node, later) {
    if (!round.pool.includes(node) || round.done.has(node.id)) return;
    stopAudio();
    if (later) round.again.add(node);
    round.done.add(node.id);
    round.revealed = false;
    round.chosen = null;
    round.question = null;
    paint();
    if (round.done.size === round.pool.length) {
      $('.mm-finish button:not([hidden])').focus();
      window.StudyEffects?.celebrate({key: 'map-' + map.id + '-' + mode, target: message});
    } else {
      if (mode === 'fit') message.textContent = '配对成功！' + node.en + ' · ' + node.zh;
      focusExercise();
    }
  }

  $('.mm-rate').addEventListener('click', event => {
    const choice = event.target.closest('button');
    if (!choice) return;
    dialog.close();
    finishItem(detail, choice.dataset.rate === 'later');
  });

  function choose(node) {
    round.chosen = node;
    for (const chip of bank.children) chip.setAttribute('aria-pressed', String(chip.dataset.word === node.id));
    message.textContent = '“' + node.en + '” 应该放在哪里？';
  }

  function drawBank() {
    bank.replaceChildren();
    for (const node of round.pool) {
      if (round.done.has(node.id)) continue;
      const chip = button(node.en, () => choose(node));
      chip.lang = 'en';
      chip.dataset.word = node.id;
      chip.draggable = true;
      chip.setAttribute('aria-pressed', String(round.chosen === node));
      chip.addEventListener('dragstart', event => {
        choose(node);
        event.dataTransfer.setData('application/x-word-map', node.id);
        event.dataTransfer.effectAllowed = 'move';
      });
      bank.append(chip);
    }
  }

  function match(node) {
    if (!round.chosen) {
      message.textContent = '先从上面的词条中选一个英文。';
      bank.querySelector('button')?.focus();
    } else if (round.chosen === node) {
      finishItem(node, false);
    } else {
      round.again.add(round.chosen);
      message.textContent = '再试试。' + round.chosen.hint;
    }
  }

  cards.forEach((card, index) => {
    const node = nodes[index];
    const hint = button('?', () => {
      round.again.add(node);
      message.textContent = node.zh + ' · ' + node.hint;
      message.scrollIntoView({block: 'nearest'});
    }, 'mm-hint');
    card.append(hint);
    const open = card.querySelector('.mm-card');
    open.addEventListener('click', () => mode === 'fit' ? match(node) : openDetail(node));
    card.addEventListener('dragover', event => {
      if (mode !== 'fit' || open.disabled || !event.dataTransfer.types.includes('application/x-word-map')) return;
      event.preventDefault();
      card.classList.add('is-target');
    });
    card.addEventListener('dragleave', event => {
      if (!card.contains(event.relatedTarget)) card.classList.remove('is-target');
    });
    card.addEventListener('drop', event => {
      card.classList.remove('is-target');
      if (mode !== 'fit' || open.disabled || event.dataTransfer.getData('application/x-word-map') !== round.chosen?.id) return;
      event.preventDefault();
      match(node);
    });
  });

  function practicePhoto(node) {
    const figure = element('figure');
    const image = element('img');
    image.src = node.photo.src;
    image.alt = node.photo.alt;
    const caption = element('figcaption');
    credit(caption, node.photo);
    figure.append(image, caption);
    return figure;
  }

  function pickPhoto(node, left) {
    stopAudio();
    if (left) {
      round.chosen = round.chosen === node ? null : node;
    } else {
      const source = round.chosen;
      if (source.partner.id === node.id) return finishItem(source, false);
      round.again.add(source);
      if (!round.misses.has(source)) round.misses.set(source, new Set());
      round.misses.get(source).add(node);
    }
    drawConnections(false);
    if (round.chosen) {
      connect.lastElementChild.querySelector('button:enabled:not([data-say])').focus();
    } else {
      connect.querySelector('[data-choice="' + node.id + '"]').focus();
    }
  }

  function drawConnections(complete) {
    const {pool, targets, chosen, done, misses, covered} = round;
    const lines = connect.querySelector('.mm-lines');
    const wrong = misses.get(chosen);
    if (!complete) {
      const guide = covered ? '先选左图，再凭记忆选右边的字母。想再看一眼，可以取消勾选。'
        : coverToggle ? '记住右边四张照片的位置，试试勾选“盖住右图”。' : map.photo_prompt;
      message.textContent = !chosen ? guide
        : wrong ? '再看一看。' + chosen.partner.prompt : chosen.partner.prompt;
    }
    function tile(node, left) {
      const source = left ? node : byId.get(node.partner.id);
      const paired = done.has(source.id);
      const index = pool.indexOf(source);
      const item = button('', paired ? null : () => pickPhoto(node, left), 'mm-tile');
      item.dataset.choice = node.id;
      const letter = 'ABCD'[targets.indexOf(node)];
      const badge = element('span', left || paired ? String(index + 1) : coverToggle ? letter : '?', 'mm-end');
      if (covered && !left && !paired && !complete && !wrong?.has(node)) {
        // 只显示位置，避免替代文本提前读出答案。选错的照片暂时翻开供核对。
        item.setAttribute('aria-label', '翻开右图 ' + letter);
        item.append(element('span', letter, 'mm-back'));
        badge.textContent = '?';
      } else {
        const image = element('img');
        image.src = node.photo.src;
        image.alt = node.photo.alt;
        item.append(image);
      }
      item.append(badge);
      if (paired) {
        item.dataset.say = node.en;
        item.setAttribute('aria-label', '第 ' + (index + 1) + ' 对，朗读 ' + node.en);
        const word = element('strong', node.en);
        word.lang = 'en';
        word.append($('.mm-hub svg').cloneNode(true));
        item.append(word);
        item.style.setProperty('--wire', wires[index]);
      } else if (left) {
        item.setAttribute('aria-pressed', String(chosen === node));
      } else {
        item.disabled = !chosen || wrong?.has(node);
        if (wrong?.has(node)) badge.textContent = '×';
      }
      return item;
    }
    // 等高网格的行中心按比例定位，侧栏切换、改字号及单题重练都无需重新测量。
    const wires = pool.map((_, i) => getComputedStyle(cards[i]).getPropertyValue('--twig'));
    connect.firstElementChild.replaceChildren(...pool.map(node => tile(node, true)));
    connect.lastElementChild.replaceChildren(...targets.map(node => tile(node, false)));
    lines.replaceChildren();
    pool.forEach((node, i) => {
      if (!done.has(node.id)) return;
      const j = targets.indexOf(byId.get(node.partner.id));
      const y1 = (i + .5) * 100 / pool.length;
      const y2 = (j + .5) * 100 / targets.length;
      const path = document.createElementNS(lines.namespaceURI, 'path');
      path.setAttribute('d', `M0 ${y1} C40 ${y1} 60 ${y2} 100 ${y2}`);
      path.style.stroke = wires[i];
      lines.append(path);
    });
  }

  function nextButton(node) {
    const next = round.done.size + 1 === round.pool.length ? '查看结果' : '下一题';
    return button(next, () => finishItem(node, false), 'mm-primary');
  }

  function currentQuestion(choices) {
    // 只在第一次出题时打乱，切换练习后保留选项顺序和试错记录。
    return round.question ??= {options: shuffle(choices), tried: new Set(), draft: ''};
  }

  function revealAnswer() {
    stopAudio();
    round.revealed = true;
    paint();
    const task = mode === 'partner' && quiz.querySelector('.mm-letters, .mm-join-options');
    if (task) {
      task.querySelector('button').focus({preventScroll: true});
      task.closest('.mm-partner-model').scrollIntoView({block: 'nearest', behavior: 'instant'});
    } else {
      (listening() ? listen : quiz).querySelector('.mm-primary').focus();
    }
  }

  // 选英文和听音配对都从另一整列出题，单题重练也不缩小范围。
  function partnerColumn(node) {
    const half = nodes.length / 2;
    return nodes.indexOf(node) < half ? nodes.slice(half) : nodes.slice(0, half);
  }

  function listenForWord() {
    const node = round.pool[round.done.size];
    const pairing = mode === 'audioPartner';
    const pair = byId.get(node.partner.id);
    const answer = pairing ? pair : node;
    // 听音找图包含本词和搭档，听音配对只给搭档一侧的照片。
    const others = nodes.filter(item => item !== node && item !== pair);
    const question = currentQuestion(pairing ? partnerColumn(node) : [node, pair, ...shuffle(others).slice(0, 2)]);
    const actions = element('div', '', 'mm-listen-actions');
    const grid = element('div', '', 'mm-listen-grid');
    grid.setAttribute('role', 'group');
    grid.setAttribute('aria-label', pairing ? '听单词，选择搭档照片' : '选择听到的单词对应的照片');
    function feedback() {
      const retry = question.tried.size ? '再试试。' : '';
      const clue = pairing ? node.partner.prompt : node.hint;
      const hint = pairing && clue.startsWith(node.zh) ? clue : node.zh + ' · ' + clue;
      message.textContent = retry + (question.hinted ? hint : '');
    }
    if (round.revealed) {
      if (pairing) {
        for (const item of [node, pair]) {
          const term = element('span', '', 'mm-pair');
          const word = element('strong', item.en);
          word.lang = 'en';
          term.append(word, element('span', item.zh), sayButton(item.en));
          actions.append(term);
        }
      } else {
        const word = element('strong', node.en);
        word.lang = 'en';
        actions.append(word, element('span', '/' + node.ipa + '/　' + node.zh), sayButton(node.en));
      }
      actions.append(nextButton(node));
    } else {
      const replay = button('再听一遍', () => readEnglish(node.en), 'mm-primary');
      replay.dataset.replay = '';
      replay.prepend($('.mm-hub svg').cloneNode(true));
      const hint = button('中文提示', () => {
        question.hinted = true;
        round.again.add(node);
        feedback();
      });
      hint.dataset.hint = '';
      actions.append(replay, hint);
      feedback();
    }
    question.options.forEach((option, index) => {
      const figure = practicePhoto(option);
      const image = figure.querySelector('img');
      const pick = button('', () => {
        if (option === answer) return revealAnswer();
        question.tried.add(option);
        round.again.add(node);
        pick.disabled = true;
        feedback();
        grid.querySelector('button:enabled').focus();
      }, 'mm-pick');
      pick.disabled = round.revealed || question.tried.has(option);
      const correct = round.revealed && option === answer;
      pick.classList.toggle('is-correct', correct);
      image.replaceWith(pick);
      pick.append(image, element('span', correct ? '✓ ' + answer.en : String(index + 1)));
      grid.append(figure);
    });
    listen.replaceChildren(actions);
    if (pairing && round.revealed) {
      // 正向和反向听辨都用左列的例句，把两个词连起来读。
      const model = nodes.indexOf(node) < nodes.length / 2 ? node : pair;
      const example = element('div', '', 'mm-listen-example');
      const sentence = element('span', model.sentence);
      sentence.lang = 'en';
      example.append(sentence, sayButton(model.sentence), element('span', model.translation));
      listen.append(example);
    }
    listen.append(grid);
    if (!round.revealed) readEnglish(node.en);
  }

  function optionsFor(node, choices, answer, hint, label) {
    const question = currentQuestion(choices);
    const options = element('div', '', 'mm-options');
    options.setAttribute('role', 'group');
    options.setAttribute('aria-label', label);
    const feedback = '再试试。' + hint;
    if (question.showChoices) message.textContent = '看看哪个词合适，稍后再练一次拼写。';
    if (question.tried.size) message.textContent = feedback;
    for (const option of question.options) {
      const choice = button(option, () => {
        if (option === answer) {
          revealAnswer();
        } else {
          question.tried.add(option);
          round.again.add(node);
          choice.disabled = true;
          message.textContent = feedback;
          options.querySelector('button:enabled').focus();
        }
      });
      choice.lang = 'en';
      choice.disabled = question.tried.has(option);
      options.append(choice);
    }
    return options;
  }

  function spellingForm(node) {
    const {answer, others} = node.quiz;
    const question = currentQuestion([answer, ...others]);
    const form = element('form', '', 'mm-spell');
    const input = element('input');
    input.lang = 'en';
    input.autocomplete = 'off';
    input.spellcheck = false;
    input.maxLength = 48;
    input.placeholder = '在这里拼写';
    input.setAttribute('aria-label', '拼写缺少的单词');
    input.setAttribute('aria-describedby', 'mm-spell-feedback');
    input.value = question.draft;
    const feedback = element('p', question.feedback, 'mm-feedback');
    feedback.id = 'mm-spell-feedback';
    feedback.setAttribute('role', 'status');
    input.addEventListener('input', () => {
      question.draft = input.value;
      question.feedback = feedback.textContent = '';
    });
    const check = button('检查拼写', null, 'mm-primary');
    check.type = 'submit';
    form.addEventListener('submit', event => {
      event.preventDefault();
      const word = input.value.trim().toLowerCase();
      if (word === answer) return revealAnswer();
      input.focus();
      if (!word) {
        feedback.textContent = '先写一个单词再检查。';
        return;
      }
      round.again.add(node);
      let index = 0;
      while (index < answer.length && word[index] === answer[index]) index++;
      const start = input.value.length - input.value.trimStart().length + index;
      // 少写一个字母时把光标放在缺口，不选中后面拼对的字母。
      const missed = word.length + 1 === answer.length && word.slice(index) === answer.slice(index + 1);
      input.setSelectionRange(start, missed ? start : start + 1);
      const clue = index === answer.length ? '看看末尾是不是多写了字母。'
        : '再看看第 ' + (index + 1) + ' 个字母。';
      question.feedback = feedback.textContent = '这个词有 ' + answer.length + ' 个字母。' + clue;
    });
    const help = button('看选项', () => {
      round.again.add(node);
      question.showChoices = true;
      paint();
      focusExercise();
    });
    form.append(input, check, help, feedback);
    return form;
  }

  function partnerCard(node) {
    const card = element('div', '', 'mm-partner-card');
    const term = element('div', '', 'mm-pair');
    const word = element('strong', node.en);
    word.lang = 'en';
    term.append(word, element('span', node.zh), sayButton(node.en));
    card.append(practicePhoto(node), term);
    return card;
  }

  // 配对后，在完整单词里点出一段连续字母的起点。
  function letterTask(node, word, part, instruction, replacement = '') {
    const question = round.question;
    const start = word.indexOf(part);
    const task = element('div');
    const title = element('h3', instruction);
    const row = element('div', '', 'mm-letters');
    row.setAttribute('role', 'group');
    row.setAttribute('aria-label', title.textContent);
    const status = element('div', '', 'mm-feedback');
    status.setAttribute('role', 'status');
    function show() {
      const from = question.letter;
      const found = from === start;
      const chunk = word.slice(from, from + part.length);
      [...row.children].forEach((key, index) => {
        key.classList.toggle('is-picked', index >= from && index < from + part.length);
        if (found) {
          if (replacement && index === start) {
            key.textContent = replacement;
            key.setAttribute('aria-label', '第 ' + (index + 1) + ' 个字母 ' + replacement);
          }
          key.setAttribute('aria-disabled', 'true');
          key.tabIndex = -1;
        }
      });
      row.classList.toggle('is-found', found);
      if (map.id === 'silent') {
        status.textContent = found
          ? '找到了！' + node.en + ' 和 ' + word + ' 里的 ' + part + ' 都不发音，拼写时要留下它。'
          : /[aeiou]/.test(chunk) ? chunk + ' 是元音字母。再找找两个词里都不发音的辅音字母。'
            : '你点了 ' + chunk + '。听一听，再找找两个词都写了却没读出来的辅音字母。';
      } else if (replacement) {
        status.textContent = found
          ? '找到了！把 ' + part + ' 换成 ' + replacement + '，' + word + ' 就变成了 ' + word.replace(part, replacement) + '。'
          : '两个词都有这里的 ' + chunk + '。再找找哪一个字母变了。';
      } else if (found) {
        status.textContent = '找到了！第 ' + (from + 1) + ' 到第 ' + (from + part.length) + ' 个字母连起来就是 ' + part + '。';
      } else if (map.id === 'double') {
        status.textContent = from === start + 1 ? '你点到了第二个，往左移一格试试。'
          : '这里是 ' + chunk + '。再找找两个挨在一起的相同字母。';
      } else {
        status.textContent = '这里是 ' + chunk + '。再找找连续的 ' + part + '。';
      }
    }
    [...word].forEach((letter, index) => {
      const key = button(letter, () => {
        if (question.letter === start) return;
        question.letter = index;
        if (index !== start) round.again.add(node);
        show();
      });
      key.setAttribute('aria-label', '第 ' + (index + 1) + ' 个字母 ' + letter);
      row.append(key);
    });
    if (question.letter !== undefined) show();
    task.append(title, row, status);
    return task;
  }

  function pairAudioButton(label, ...words) {
    const pair = button(label);
    pair.dataset.pairAudio = '';
    pair.dataset.say = words.join(', ') + '.';
    pair.prepend($('.mm-hub svg').cloneNode(true));
    return pair;
  }

  function compoundTask(node, first, last) {
    const question = round.question;
    const word = first.compound;
    if (question.joined) {
      const result = element('div', '', 'mm-compound');
      const caption = element('div');
      const label = first.en + ' + ' + last.en + ' → ' + word.en;
      caption.append(element('h3', '拼出来了！' + word.zh),
        pairAudioButton(label, first.en, last.en, word.en));
      result.append(practicePhoto(word), caption);
      return result;
    }
    const task = element('div');
    const title = '拼出“' + word.zh + '”，哪个词放在前面？';
    const options = element('div', '', 'mm-options mm-join-options');
    options.setAttribute('role', 'group');
    options.setAttribute('aria-label', title);
    const feedback = element('div', '', 'mm-feedback');
    feedback.setAttribute('role', 'status');
    question.order ??= shuffle([first.en, last.en]);
    const hint = last.en + ' 要放在后面。换一个词开头试试。';
    if (question.reversed) feedback.textContent = hint;
    for (const part of question.order) {
      const choice = button(part, () => {
        if (part !== first.en) {
          question.reversed = true;
          round.again.add(node);
          feedback.textContent = hint;
          choice.disabled = true;
          options.querySelector('button:enabled').focus();
          return;
        }
        stopAudio();
        question.joined = true;
        paint();
        const result = quiz.querySelector('.mm-compound');
        result.querySelector('button').focus({preventScroll: true});
        result.closest('.mm-partner-model').scrollIntoView({block: 'nearest', behavior: 'instant'});
      });
      choice.lang = 'en';
      choice.disabled = question.reversed && part === last.en;
      options.append(choice);
    }
    task.append(element('h3', title), options, feedback);
    return task;
  }

  function findPartner() {
    const node = round.pool[round.done.size];
    const target = byId.get(node.partner.id);
    if (round.revealed) {
      const model = element('div', '', 'mm-partner-model');
      if (map.id === 'join') {
        const [first, last] = node.compound ? [node, target] : [target, node];
        model.append(compoundTask(node, first, last));
      } else if (map.id === 'silent' || map.id === 'vowel') {
        const task = map.id === 'silent'
          ? letterTask(node, target.en, target.silent_letter,
            '在 ' + target.en + ' 里点出它和 ' + node.en + ' 都不读的那个辅音字母。')
          : letterTask(node, node.en, node.vowel_letter,
            '把 ' + node.en + ' 变成 ' + target.en + '，点一下要换掉的元音字母。', target.vowel_letter);
        model.append(task, pairAudioButton('听一对', node.en, target.en));
      } else if (map.id === 'group') {
        const one = 'one ' + (node.plural ? node.en : target.en);
        model.append(element('h3', '从一只到一群，跟着读一读。'),
          pairAudioButton(one + ' → ' + node.group_phrase, one, node.group_phrase));
      } else if (map.id === 'rhyme') {
        model.append(pairAudioButton('听一对　/' + node.ipa + '/　/' + target.ipa + '/', node.en, target.en));
      } else if (map.id === 'hidden') {
        const [short, long] = nodes.indexOf(node) < nodes.length / 2 ? [node.en, target.en] : [target.en, node.en];
        model.append(letterTask(node, long, short, '点一下 ' + short + ' 在 ' + long + ' 里开始的位置。'));
      } else if (map.id === 'double') {
        model.append(letterTask(node, target.en, target.double_letters,
          '在 ' + target.en + ' 里找两个挨在一起的相同字母，点前一个。'));
      } else {
        model.append(element('h3', '找对了！试着读一读。'));
      }
      if (map.id !== 'join' || round.question.joined) {
        const sample = node.compound || target.compound || target;
        const example = element('div', '', 'mm-pair');
        const sentence = element('strong', sample.sentence);
        sentence.lang = 'en';
        example.append(sentence, sayButton(sample.sentence));
        model.append(example, element('p', sample.translation), nextButton(node));
      }
      quiz.replaceChildren(partnerCard(node), partnerCard(target), model);
    } else {
      const column = partnerColumn(node);
      const part = element('div', '', 'mm-speaking');
      part.append(element('h3', node.partner.prompt),
        optionsFor(node, column.map(item => item.en), target.en, target.hint, '选择英文搭档'));
      quiz.replaceChildren(partnerCard(node), part);
    }
  }

  function fillSentence() {
    const node = round.pool[round.done.size];
    const {answer, others, before, after} = node.quiz;
    const part = element('div', '', 'mm-speaking');
    const line = element('strong', '', 'mm-gap');
    line.lang = 'en';
    const gap = element('span', round.revealed ? answer : '___');
    if (!round.revealed) gap.setAttribute('aria-label', 'blank');
    line.append(before, gap, after);
    const prompt = element('div', '', 'mm-pair');
    prompt.append(line);
    part.append(element('h3', node.translation), prompt);
    if (round.revealed) {
      gap.className = 'is-filled';
      prompt.append(sayButton(node.sentence));
      part.append(element('p', '答对了！' + node.note), nextButton(node));
    } else if (spelling()) {
      part.append(spellingForm(node));
    } else {
      part.append(optionsFor(node, [answer, ...others], answer, node.hint, '选择填空内容'));
    }
    quiz.replaceChildren(practicePhoto(node), part);
  }

  function speakSentence() {
    const node = round.pool[round.done.size];
    const part = element('div', '', 'mm-speaking');
    part.append(element('h3', node.translation), element('p', '试着用“' + node.zh + '”的英文说一遍。'));
    if (!round.revealed) {
      part.append(button('听示范，核对句子', () => {
        round.revealed = true;
        speakSentence();
        const read = talk.querySelector('[data-say]');
        read.focus({preventScroll: true});
        read.click();
      }, 'mm-primary'));
    } else {
      const pair = element('div', '', 'mm-pair');
      const model = element('strong', node.sentence);
      model.lang = 'en';
      pair.append(model, sayButton(node.sentence));
      const actions = element('div', '', 'mm-rate');
      actions.append(button('再练一次', () => finishItem(node, true)), button('我说出来了', () => finishItem(node, false), 'mm-primary'));
      part.append(pair, element('p', node.note), actions);
    }
    talk.replaceChildren(practicePhoto(node), part);
  }

  // 每对选项对应一根分支。整句要随动词、宾语一起变，不能把词卡简单拼起来。
  const schoolChoices = [0, 2, 4, 6];
  function buildSchool() {
    const choices = element('div', '', 'mm-choices');
    schoolChoices.forEach((active, slot) => {
      const group = element('fieldset');
      group.append(element('legend', nodes[active].group));
      for (let i = slot * 2; i < slot * 2 + 2; i++) {
        const item = nodes[i];
        const option = button('', () => {
          schoolChoices[slot] = i;
          group.querySelectorAll('button').forEach(el => el.setAttribute('aria-pressed', String(el === option)));
          stopAudio();
          schoolSentence();
        });
        const img = element('img');
        img.src = item.photo.src;
        img.alt = '';
        option.setAttribute('aria-pressed', String(i === active));
        const word = element('b', item.en);
        word.lang = 'en';
        option.append(img, word, element('small', item.zh));
        group.append(option);
      }
      choices.append(group);
    });
    talk.replaceChildren(choices, element('div', '', 'mm-made'));
    schoolSentence();
  }

  function schoolSentence() {
    const [who, action, object, where] = schoolChoices.map(i => nodes[i]);
    const verb = action.en + 's';
    const {phrase, activity, explanation} = map.patterns[action.id + '-' + object.id];
    const sentence = `The ${who.en} ${verb} ${phrase} in the ${where.en}.`;
    const made = $('.mm-made');
    const reveal = button('说完了，看例句', () => {
      const model = element('div', '', 'mm-pair');
      const words = element('strong', sentence);
      words.lang = 'en';
      const read = sayButton(sentence);
      model.append(words, read);
      reveal.replaceWith(model, element('p', explanation + '主语是 The ' + who.en + '，说平常做的事时用 ' + verb + '。换成 I 或 you 就用 ' + action.en + '。'));
      read.focus({preventScroll: true});
    }, 'mm-primary');
    made.replaceChildren(element('h3', who.zh + '在' + where.zh + '里' + activity + '。'), reveal);
  }

  $('.mm-modes').addEventListener('click', event => {
    const tab = event.target.closest('button');
    if (tab) change(tab.dataset.mode);
  });
  $('[data-restart]').addEventListener('click', () => restart());
  $('[data-again]').addEventListener('click', () => restart());
  $('[data-look]').addEventListener('click', () => {
    change('look');
    $('.mm-modes [data-mode="look"]').focus();
  });
  $('[data-retry]').addEventListener('click', () => restart(round.again));
  $('#mm-query').addEventListener('input', event => {
    const query = event.target.value.trim().toLowerCase();
    const hits = $('#mm-hits');
    hits.replaceChildren();
    if (!query) return;
    for (const chart of maps) {
      for (const item of chart.nodes) {
        if (![item.en, item.zh, item.group].some(term => term.toLowerCase().includes(query))) continue;
        const link = element('a', chart.en + ' · ' + item.en + '　' + item.zh);
        link.href = '?map=' + chart.id + '&node=' + item.id;
        hits.append(link);
      }
    }
    if (!hits.childElementCount) hits.textContent = '没有找到，试试另一个词。';
  });
  root.querySelectorAll('[data-print]').forEach(el => el.addEventListener('click', () => {
    stopAudio();
    root.classList.toggle('mm-blank-print', el.dataset.print === 'blank');
    window.print();
  }));
  window.addEventListener('afterprint', () => root.classList.remove('mm-blank-print'));
  window.addEventListener('pagehide', stopAudio);
  document.addEventListener('visibilitychange', () => { if (document.hidden) stopAudio(); });

  // 侧栏高度可能分几次确定。继续上次的自动定位，但不打断手动滚动。
  let directoryOffset = 0;
  const directoryResize = new ResizeObserver(() => {
    const active = $('.mm-map-link[aria-current]');
    const list = active.closest('.sl-scroll');
    if (!list?.clientHeight) return;
    // 缩小字号时浏览器会限制原滚动位置，当前项也可能越过上边缘。
    const limit = list.scrollHeight - list.clientHeight;
    if (Math.abs(list.scrollTop - Math.min(directoryOffset, limit)) > 1) return;
    const item = active.getBoundingClientRect();
    const box = list.getBoundingClientRect();
    if (item.top < box.top) list.scrollTop += item.top - box.top - 12;
    else if (item.bottom > box.bottom) list.scrollTop += item.bottom - box.bottom + 12;
    directoryOffset = list.scrollTop;
  });
  directoryResize.observe($('.mm-side'));
  // 大字号可能让目录换行，而侧栏的可用高度保持不变。
  directoryResize.observe($('.mm-map-link[aria-current]').closest('nav'));

  change('look');
  if (root.dataset.selected) openDetail(byId.get(root.dataset.selected));
})();
