/* 专题自练。题面、讲解和知识点来自课程文件。 */
'use strict';

(async () => {
  const root = document.querySelector('.tree-practice');
  if (!root) return;
  const get = key => root.querySelector('[data-' + key + ']');
  get('bank-loading').hidden = false;
  let timer;
  try {
    const controller = new AbortController();
    timer = setTimeout(() => controller.abort(), 15000);
    const response = await fetch(root.dataset.bankUrl, {credentials: 'omit', signal: controller.signal});
    if (!response.ok) throw new Error('题库请求失败');
    const bank = await response.json();
    if (!Array.isArray(bank.questions) || bank.questions.length !== Number(root.dataset.bankCount)
        || bank.questions.some(q => !q?.id || !q.kind || !q.word || !q.ipa)
        || !bank.clues || !bank.usagePairs || !bank.passages) throw new Error('题库不完整');
    startTreePractice(root, get, bank);
    // 题库就绪前保留静态题供阅读，慢网或加载失败时页面不会只剩一行提示。
    get('practice-static').hidden = true;
    get('practice-live').hidden = false;
  } catch {
    get('bank-error').hidden = false;
    get('bank-retry').onclick = () => location.reload();
  } finally {
    clearTimeout(timer);
    get('bank-loading').hidden = true;
  }
})();

function startTreePractice(root, get, {questions, clues, usagePairs, passages}) {
  for (const q of questions) q.clues = clues[q.id];
  const byId = new Map(questions.map(q => [q.id, q]));
  const links = [...document.querySelectorAll('[data-practice-kind]')];
  const names = new Map(links.map(link => [link.dataset.practiceKind, link.querySelector('span').textContent]));
  const sizes = [...root.querySelectorAll('[data-round-size]')];
  const pickers = [...root.querySelectorAll('[data-picker]')];
  const modes = pickers.flatMap(picker => [...picker.querySelectorAll('a')]);
  const modeOf = el => el.dataset[el.parentElement.dataset.picker + 'Mode'];
  const labels = new Map(modes.map(el => [el.parentElement.dataset.picker + '-' + modeOf(el),
    el.querySelector('span').textContent]));
  const current = modes.find(el => !el.parentElement.hidden && el.hasAttribute('aria-current'));
  let selectedMode = current ? modeOf(current) : 'all';
  const storageKey = 'words_tree_mistakes_v1:' + root.dataset.owner;
  const form = get('exercise');
  const spelling = get('spell');
  const submit = get('submit');
  const listen = get('listen');
  const preview = get('preview');
  const next = get('next');
  const options = get('options');
  let kind = root.dataset.kind;
  let size = root.dataset.size;
  let round, breaks, review, index, missed, deferred, assisted, question, answer, checked, hinted, hintSource;
  let playId = 0;
  let canSave = true;
  let mistakes = new Set();

  let dailySize = 0;
  let resume = null, originId = null;
  const tracker = createTreeReview(root, questions, byId, () => mistakes, start);
  const listening = q => q.kind === 'listen' || q.transfer_mode === 'listen';
  const pictured = q => q.kind === 'picture' || q.recall_mode === 'image' || (q.kind === 'usage' && q.image);
  const inMode = q => selectedMode === 'all' || q[kind + '_mode'] === selectedMode;
  let hintIndex, completed, storyKey;
  const writing = createTreeWriting({get, byId, stories: passages, button, shuffle, setAnswer, stopAudio, choose(key) {
    storyKey = key;
    configure(true);
  }});

  function storageUnavailable() {
    canSave = false;
    get('storage').classList.add('unavailable');
    get('storage').textContent = root.dataset.owner === 'guest'
      ? '浏览器暂时无法保存错题，仍可在当前页面重练。' : '浏览器无法保存本机错题，登录账号仍可同步新作答。';
  }

  function readMistakes() {
    if (!canSave) return;
    try {
      const stored = JSON.parse(localStorage.getItem(storageKey) || '[]');
      mistakes = new Set(Array.isArray(stored) ? stored.filter(id => byId.has(id)) : []);
      tracker.restoreMistakes(mistakes);
    } catch (err) {
      if (err instanceof SyntaxError) mistakes.clear();
      else storageUnavailable();
    }
  }

  function updateReview() {
    get('mistakes').textContent = mistakes.size;
    get('review').disabled = !mistakes.size;
  }

  function record(correct) {
    readMistakes();
    if (correct) mistakes.delete(question.id);
    else mistakes.add(question.id);
    if (canSave) {
      try { localStorage.setItem(storageKey, JSON.stringify([...mistakes])); }
      catch { storageUnavailable(); }
    }
    updateReview();
    tracker.record(question, answer, correct, hinted, dailySize, hintSource);
  }

  window.addEventListener('storage', event => {
    if (event.key === storageKey || event.key === null) {
      readMistakes();
      updateReview();
    }
    tracker.changed(event.key);
  });

  function shuffle(items) {
    const list = [...items];
    for (let i = list.length - 1; i > 0; i--) {
      const j = Math.floor(Math.random() * (i + 1));
      [list[i], list[j]] = [list[j], list[i]];
    }
    return list;
  }

  // 混合轮每次从各题型取一题，轮内不重复。
  function draw(first) {
    const groups = [...names.keys()].filter(key => key !== 'all' && (kind === 'all' || kind === key))
      .map(key => shuffle(questions.filter(q => q.kind === key && inMode(q))));
    const list = [];
    while (groups.some(group => group.length)) {
      for (const group of shuffle(groups)) if (group.length) list.push(group.pop());
    }
    const at = list.findIndex(q => q.id === first);
    if (at > 0) list.unshift(...list.splice(at, 1));
    return size === 'all' ? TreeReviewPlan.fullRounds(list, first) : [TreeReviewPlan.draw(list, Number(size))];
  }

  function stopAudio() {
    playId++;
    writing.stopReading();
    window.TTS?.stopSequence();
  }

  function speak(text, failed) {
    stopAudio();
    const id = playId;
    const onerror = () => { if (id === playId) failed(); };
    if (window.TTS) window.TTS.speak(text, {onerror});
    else onerror();
  }

  function revealHint(failed = false) {
    // 记下第一次看到提示的原因：朗读失败时自动显示，还是自己点开。
    if (!hinted) hintSource = failed ? 'speech' : 'click';
    hinted = true;
    get('hint-text').hidden = false;
    if (question.hint2) {
      const steps = [question.hint, question.hint2];
      if (question.formation) steps.push(question.formation);
      hintIndex++;
      get('hint-text').textContent = steps.slice(0, hintIndex).join('　');
      get('hint').hidden = hintIndex === steps.length;
      get('hint').textContent = hintIndex === 1 ? '再看构词提示' : '看变化和答案';
      return;
    }
    get('hint-text').textContent = (failed ? '暂时无法朗读，请根据文字提示作答。' : '提示 · ') + question.hint;
    get('hint').hidden = true;
    unlockOptions();
  }

  function unlockOptions() {
    for (const option of options.children) option.disabled = false;
    if (question.recall_mode === 'audio') {
      spelling.disabled = false;
      spelling.placeholder = '在这里拼出单词';
    }
  }

  function setAnswer(value) {
    answer = value;
    submit.disabled = !value;
    preview.disabled = !value && question.kind !== 'meaning';
  }

  function button(text) {
    const el = document.createElement('button');
    el.type = 'button';
    el.textContent = text;
    return el;
  }

  function choices(q) {
    const buttons = shuffle(q.choices).map((choice, i) => {
      const el = button(choice);
      el.dataset.letter = String.fromCharCode(65 + i);
      el.setAttribute('aria-pressed', 'false');
      if ((q.transfer_mode || q.kind) !== 'meaning') el.lang = 'en';
      el.disabled = listening(q);
      el.onclick = () => {
        for (const other of buttons) other.setAttribute('aria-pressed', String(other === el));
        setAnswer(choice);
      };
      return el;
    });
    options.replaceChildren(...buttons);
  }

  function builder(q) {
    const parts = shuffle(q.choices);
    // 两块看图拼词保留两种随机排列，避免每次倒序就能答对。
    if (q.kind === 'build' && parts.join('') === q.answer) parts.push(parts.shift());
    const placed = parts.map(() => '');
    let dragging = '';
    const makePiece = (text, slot) => {
      const el = button(text);
      el.lang = 'en';
      el.ondragstart = event => {
        dragging = slot == null ? text : placed[slot];
        event.dataTransfer.effectAllowed = 'move';
        event.dataTransfer.setData('text/plain', dragging);
      };
      el.ondragend = () => { dragging = ''; };
      return el;
    };
    const slots = parts.map((_, i) => {
      const slot = makePiece('', i);
      slot.dataset.slot = i;
      slot.ondragover = event => {
        if (dragging && !checked) {
          event.preventDefault();
          slot.classList.add('drop-target');
        }
      };
      slot.ondragleave = () => slot.classList.remove('drop-target');
      slot.ondrop = event => {
        event.preventDefault();
        slot.classList.remove('drop-target');
        if (!dragging || checked) return;
        const previous = placed.indexOf(dragging);
        if (previous >= 0) placed[previous] = placed[i];
        placed[i] = dragging;
        dragging = '';
        refresh();
      };
      slot.onclick = () => {
        const part = placed[i];
        if (!part) return;
        placed[i] = '';
        refresh();
        pieces[parts.indexOf(part)].focus({preventScroll: true});
      };
      return slot;
    });
    const pieces = parts.map((part, i) => {
      const el = makePiece(part, null);
      el.dataset.piece = part;
      el.onclick = () => {
        placed[placed.indexOf('')] = part;
        refresh();
        (pieces.slice(i).find(b => !b.disabled) || pieces.find(b => !b.disabled) || submit).focus({preventScroll: true});
      };
      return el;
    });
    function refresh() {
      slots.forEach((slot, i) => {
        slot.textContent = placed[i] || i + 1;
        slot.setAttribute('aria-label', '位置 ' + (i + 1) + (placed[i] ? '，撤回 ' + placed[i] : '，空'));
        slot.draggable = Boolean(placed[i]);
        slot.classList.toggle('filled', slot.draggable);
      });
      pieces.forEach((piece, i) => {
        piece.disabled = placed.includes(parts[i]);
        piece.draggable = !piece.disabled;
      });
      const assembled = get('assembled');
      assembled.replaceChildren();
      if (placed.some(Boolean)) assembled.append('拼出的词 · ',
        Object.assign(document.createElement('b'), {lang: 'en', textContent: placed.map(p => p || '…').join('')}));
      get('clear').disabled = !placed.some(Boolean);
      setAnswer(placed.every(Boolean) ? placed.join('') : '');
    }
    get('clear').onclick = () => {
      placed.fill('');
      refresh();
      pieces[0].focus({preventScroll: true});
    };
    get('slots').replaceChildren(...slots);
    get('pieces').replaceChildren(...pieces);
    refresh();
  }

  function progress(done) {
    get('turn').textContent = '第 ' + (index + 1) + ' / ' + round.length + ' 题';
    get('progress').max = round.length;
    get('progress').value = done;
    get('score').textContent = '答对 ' + (done - missed.length) + ' 题';
  }

  function showImage(image, q) {
    image.hidden = !q;
    image.alt = q ? q.alt : '';
    if (q) image.src = q.image;
    else image.removeAttribute('src');
  }

  function compareSounds(cards) {
    const panel = get('sound-pair');
    panel.replaceChildren();
    panel.hidden = !cards;
    for (const card of cards || []) {
      const box = document.createElement('div');
      const word = button('听 ' + card.en + ' ' + card.ipa);
      word.className = 'tree-tool';
      word.onclick = () => speakAnswer(card.en);
      const example = document.createElement('p');
      example.lang = 'en';
      example.textContent = card.example.en;
      const translation = document.createElement('p');
      translation.textContent = card.example.zh;
      box.append(word, ' ' + card.zh, example, translation);
      panel.append(box);
    }
  }

  function showQuestion(focus) {
    stopAudio();
    checked = hinted = false;
    hintSource = '';
    question = round[index];
    const q = question;
    setAnswer('');
    progress(index);
    form.dataset.question = q.id;
    const dictation = q.recall_mode === 'audio';
    const sentence = q.kind === 'homophone' || (dictation && q.skill === 'homophone');
    const label = labels.get(q.kind + '-' + q[q.kind + '_mode']);
    get('kind-name').textContent = label || names.get(q.kind);
    get('kind-name').hidden = !review && kind !== 'all' && !(label && selectedMode === 'all');
    get('prompt').textContent = q.prompt;
    get('target').hidden = !q.target || q.kind === 'reading';
    get('target').textContent = q.target;
    showImage(get('picture'), pictured(q) && q);
    showImage(get('result-image'), null);
    compareSounds(null);
    get('answer-ipa').hidden = true;
    get('answer-ipa').textContent = '';
    listen.hidden = !listening(q) && !sentence && !dictation;
    listen.textContent = sentence ? '听句子' : '听单词';
    hintIndex = 0;
    get('hint').textContent = q.formation && q.hint2 ? '看词性提示' : '看提示';
    writing.show(q, completed);
    preview.hidden = !['odd', 'form', 'meaning', 'apply', 'context'].includes(q.kind);
    preview.textContent = q.kind === 'meaning' ? '听单词' : '听所选单词';
    get('actions').hidden = get('hint').hidden = false;
    get('hint-text').hidden = get('result').hidden = true;
    get('speech-error').textContent = '';
    const build = q.kind === 'build' || q.kind === 'picture';
    get('builder').hidden = get('clear').hidden = !build;
    options.hidden = build || !spelling.hidden;
    options.replaceChildren();
    if (build) builder(q);
    else if (!options.hidden) choices(q);
    if (focus) {
      get('prompt').focus({preventScroll: true});
      form.scrollIntoView({block: 'nearest'});
    }
  }

  function showRound(title) {
    tracker.round(Boolean(dailySize));
    // 长题面先留出作答空间，复习工具仍在本页并跟随键盘阅读顺序。
    const live = get('practice-live');
    const hub = get('review-hub');
    if (root.dataset.planTitle || ['reading', 'correct', 'fill', 'recall', 'usage'].includes(kind)) live.append(hub);
    else live.prepend(hub);
    const part = breaks.filter(at => at <= index).length + 1;
    get('round-title').textContent = review ? title : names.get(kind) +
      (breaks.length ? ' · 第 ' + part + ' / ' + (breaks.length + 1) + ' 轮' : '');
    get('setup').hidden = review;
    get('reading-picker').hidden = review || kind !== 'reading';
    for (const picker of pickers) picker.hidden = review || kind !== picker.dataset.picker;
    get('sizes').hidden = kind === 'reading';
    get('leave-review').hidden = !review;
    get('leave-review').textContent = resume ? '返回原练习' : '返回专项练习';
    get('finish').hidden = true;
    get('round').hidden = false;
  }

  function start(list, {isReview = true, focus = true, title = '错题重练', target = 0,
                        back = null, origin = null, later = [], boundaries = []} = {}) {
    if (!list.length) return;
    resume = back;
    originId = origin;
    round = list;
    breaks = boundaries;
    index = assisted = 0;
    missed = [];
    deferred = later;
    completed = new Set();
    review = isReview;
    dailySize = target;
    showRound(title);
    showQuestion(focus);
  }

  function follow(activity) {
    // 追加的练习单独计分，返回时从刚答过的那道题继续，保留原轮次和今日进度。
    const saved = {round, breaks, index, assisted, missed, deferred, completed, review, dailySize, originId,
      title: get('round-title').textContent};
    const back = resume || (() => {
      resume = null;
      ({round, breaks, index, assisted, missed, deferred, completed, review, dailySize, originId} = saved);
      showRound(saved.title);
      advanceRound();
    });
    start(activity.list, {title: activity.title, origin: activity.origin, back});
  }

  function configure(focus) {
    const url = new URL(location.href);
    const first = focus ? null : url.searchParams.get('question');
    if (!focus && kind === 'reading') {
      storyKey = size === 'all' ? 'all' : byId.get(first)?.passage || url.searchParams.get('passage');
    }
    if (kind === 'reading') storyKey = writing.select(storyKey);
    for (const link of links) {
      const key = link.dataset.practiceKind;
      if (key === kind) link.setAttribute('aria-current', 'true');
      else link.removeAttribute('aria-current');
      const param = key === 'reading' ? '&passage=' + (storyKey || 'strong') : '&size=' + size;
      link.href = '?root=practice&kind=' + key + param + '#tree-workspace';
    }
    // 小题组只显示实际能抽到的题数。回到普通题组时保留此前的每轮题数。
    for (const el of modes) {
      const mode = modeOf(el);
      el.href = '?root=practice&kind=' + el.parentElement.dataset.picker + '&mode=' + mode + '&size=' + size + '#tree-workspace';
      if (mode === selectedMode) el.setAttribute('aria-current', 'true');
      else el.removeAttribute('aria-current');
    }
    const count = kind === 'all' ? questions.length : questions.filter(q => q.kind === kind && inMode(q)).length;
    const active = Number(size) >= count ? 'all' : size;
    for (const el of sizes) {
      const value = el.dataset.roundSize;
      el.hidden = value !== 'all' && Number(value) >= count;
      if (value === 'all') el.textContent = count <= 20 ? '全部 ' + count + ' 题' : '全部';
      el.setAttribute('aria-pressed', String(value === active));
    }
    if (focus) {
      url.searchParams.set('kind', kind);
      url.searchParams.delete('plan');
      url.searchParams.delete('step');
      delete root.dataset.planTitle;
      url.searchParams.delete('mode');
      if (selectedMode !== 'all') url.searchParams.set('mode', selectedMode);
      url.searchParams.delete('passage');
      url.searchParams.delete('size');
      if (kind === 'reading') url.searchParams.set('passage', storyKey);
      else url.searchParams.set('size', size);
      url.searchParams.delete('question');
      history.replaceState(history.state, '', url);
    } else if (document.getElementById('tree-personal')) {
      const list = JSON.parse(document.getElementById('tree-personal').textContent).map(id => byId.get(id));
      start(list, {title: root.dataset.planTitle, focus: false});
      return;
    }
    const rounds = kind === 'reading' ? [writing.readingRound(first)] : draw(first);
    let total = 0;
    const boundaries = rounds.slice(0, -1).map(batch => (total += batch.length));
    start(rounds.flat(), {isReview: false, focus, boundaries});
  }

  for (const el of sizes) el.onclick = () => {
    if (el.getAttribute('aria-pressed') === 'true') return;
    size = el.dataset.roundSize;
    configure(true);
  };
  listen.onclick = () => {
    listen.textContent = '再听一遍';
    if (!checked) unlockOptions();
    const wordOnly = question.recall_mode === 'audio' && question.skill !== 'homophone';
    speak(wordOnly ? question.word : question.speech, () => {
      if (!checked) revealHint(true);
      else get('speech-error').textContent = '暂时无法朗读，可以先看音标和解析。';
    });
  };
  get('hint').onclick = () => {
    stopAudio();
    revealHint();
  };
  preview.onclick = () => speak(question.kind === 'meaning' ? question.target : answer, () => {
    get('speech-error').textContent = '暂时无法朗读，可以先看提示。';
  });

  form.onsubmit = event => {
    event.preventDefault();
    if (checked || !answer) return;
    stopAudio();
    checked = true;
    const correct = question.kind === 'correct'
      ? question.marks.includes(answer.mark) && answer.word === question.answer && answer.reason === 0
      : answer === question.answer;
    if (question.passage) completed.add(question.id);
    if (!correct) missed.push(question);
    else if (hinted) assisted++;
    record(correct);
    progress(index + 1);
    for (const el of options.children) {
      el.disabled = true;
      el.classList.toggle('is-right', el.textContent === question.answer);
      el.classList.toggle('is-wrong', !correct && el.textContent === answer);
    }
    spelling.disabled = true;
    for (const el of get('builder').querySelectorAll('button')) {
      el.disabled = true;
      el.draggable = false;
    }
    get('actions').hidden = true;
    get('speech-error').textContent = '';
    get('hint-text').hidden = true;
    get('result').hidden = false;
    get('result').classList.toggle('is-wrong', !correct);
    // 答案放进带 lang 的节点，读屏按英语读出而不是按拼音。
    get('verdict').replaceChildren(
      correct ? hinted ? '看提示后答对了！' : '答对了！' : '再想一想，正确答案是 ',
      Object.assign(document.createElement('b'), {lang: 'en', textContent: question.answer}));
    if (!correct && question.kind === 'correct' && answer.word === question.answer) {
      get('verdict').textContent = '单词已经改对了，再核对位置和原因。';
    }
    get('explanation').textContent = question.explanation;
    const reading = get('answer-ipa');
    if (!question.explanation.includes(question.ipa) && !question.sound_pair) {
      reading.textContent = question.word + ' ' + question.ipa;
      reading.hidden = false;
    }
    if (question.sound_pair) compareSounds(question.sound_pair);
    writing.feedback(question, answer, completed, !review && kind === 'reading');
    if (question.kind === 'recall' && question.target) get('target').textContent = question.speech;
    if (question.cue) {
      const {speech, cue, cue_start: offset} = question;
      const mark = document.createElement('mark');
      mark.textContent = cue;
      get('target').replaceChildren(speech.slice(0, offset), mark, speech.slice(offset + cue.length));
    }
    showImage(get('result-image'), question.image && !pictured(question) && question);
    const remaining = round.slice(index + 1);
    const activity = tracker.followUp(question, remaining, originId);
    get('follow').hidden = !activity;
    if (activity) {
      get('follow').textContent = activity.label;
      get('follow').onclick = () => follow(activity);
    }
    const usage = byId.get(usagePairs[question.id]);
    const tryUsage = get('try-usage');
    tryUsage.hidden = !(correct && !hinted && usage && !resume && !round.includes(usage) &&
      TreeReviewPlan.fits(usage, remaining));
    tryUsage.onclick = tryUsage.hidden ? null : () => follow({list: [usage], title: '换个句子试试'});
    get('source').href = question.url;
    const more = get('more-lessons');
    more.hidden = !question.more_lessons;
    more.replaceChildren(...(question.more_lessons || []).map(lesson => {
      const link = get('source').cloneNode(false);
      link.removeAttribute('data-source');
      link.href = lesson.url;
      link.textContent = lesson.label + ' ↗';
      return link;
    }));
    get('explore').href = '?root=explore&q=' + encodeURIComponent(question.word) + '#tree-results';
    get('hear-answer').textContent = question.speech.includes(' ') ? '听完整句子' : '听单词';
    next.textContent = breaks.includes(index + 1) ? '看本轮结果 →' : index + 1 < round.length ? '下一题 →' : '看结果 →';
    next.focus({preventScroll: true});
    get('result').scrollIntoView({block: 'nearest'});
  };
  function speakAnswer(text) {
    get('speech-error').textContent = '';
    speak(text, () => {
      get('speech-error').textContent = '暂时无法朗读，可以先看解析。';
    });
  }
  get('hear-answer').onclick = () => speakAnswer(question.speech);

  function advanceRound() {
    index++;
    const more = breaks.includes(index);
    if (!more && index < round.length) return showQuestion(true);
    stopAudio();
    tracker.round(false);
    get('round').hidden = true;
    get('finish').hidden = false;
    const correct = index - missed.length;
    get('another').hidden = more;
    get('continue-round').hidden = !more;
    if (more) {
      get('total').textContent = '本轮完成 · 已答对 ' + correct + ' / ' + index + ' 题';
      get('summary').textContent = '为避免互相提示，余下 ' + (round.length - index) + ' 题分开练。全部完成后可以重练错题。';
      get('redo').hidden = true;
      get('total').focus();
      return;
    }
    get('total').textContent = (breaks.length ? '全部完成' : '本轮完成') + ' · 答对 ' + correct + ' / ' + round.length + ' 题';
    get('summary').textContent = '独立答对 ' + (correct - assisted) + ' 题，看提示后答对 ' + assisted
      + ' 题。' + (missed.length ? '本轮答错 ' + missed.length + ' 题，可以再练一次。' : '这一轮全部答对了！');
    if (deferred.length) get('summary').textContent += '为避免互相提示，另有 ' + deferred.length + ' 道错题留到下一轮。';
    get('redo').hidden = !missed.length && !deferred.length;
    get('redo').textContent = deferred.length ? '继续重练错题' : '重练本轮错题';
    get('another').textContent = resume ? '返回原练习' : review ? '继续专项练习' :
      kind === 'reading' && storyKey !== 'all' ? '读下一篇 →' : '再来一轮';
    get('total').focus();
  }
  get('continue-round').onclick = () => {
    showRound();
    showQuestion(true);
  };
  next.onclick = () => { if (checked) advanceRound(); };
  function retry(pool, options) {
    const list = TreeReviewPlan.draw(pool, pool.length);
    const chosen = new Set(list);
    start(list, {...options, later: pool.filter(q => !chosen.has(q))});
  }
  get('review').onclick = () => retry(shuffle([...mistakes].map(id => byId.get(id))));
  get('redo').onclick = () => retry([...deferred, ...shuffle(missed)], {back: resume, origin: originId});
  get('leave-review').onclick = get('another').onclick = () => {
    if (resume) resume();
    else if (!review && kind === 'reading' && storyKey !== 'all') writing.nextStory();
    else configure(true);
  };

  readMistakes();
  tracker.restoreMistakes(mistakes);
  updateReview();
  configure(false);

  // 首题就绪后才接管导航，加载或初始化失败时仍能按原链接逐题阅读。
  get('round').before(...pickers);
  for (const link of [...links, ...modes]) link.onclick = event => {
    if (event.button !== 0 || event.ctrlKey || event.shiftKey || event.metaKey || event.altKey) return;
    event.preventDefault();
    kind = link.dataset.practiceKind || link.parentElement.dataset.picker;
    selectedMode = link.dataset.practiceKind ? 'all' : modeOf(link);
    configure(true);
  };
}
