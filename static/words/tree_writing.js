/* 独立填空、纠错和短文共用输入框。原文按本轮实际答过的题逐空还原。 */
'use strict';

/* 学习者的输入只在页面里和正确答案逐字母对照，不随提交发送。按最长公共子序列对齐，
   把相邻的增删合成一处替换，交给纠错题用的两行对照显示。 */
function spellingChanges(typed, answer) {
  const n = typed.length, m = answer.length;
  const table = Array.from({length: n + 1}, () => new Uint8Array(m + 1));
  for (let i = n - 1; i >= 0; i--) {
    for (let j = m - 1; j >= 0; j--) {
      table[i][j] = typed[i] === answer[j] ? table[i + 1][j + 1] + 1 : Math.max(table[i + 1][j], table[i][j + 1]);
    }
  }
  const parts = [];
  let same = '', removed = '', added = '';
  const swap = () => {
    if (removed || added) parts.push([removed, added]);
    removed = added = '';
  };
  for (let i = 0, j = 0; i < n || j < m;) {
    if (i < n && j < m && typed[i] === answer[j]) {
      swap();
      same += typed[i++];
      j++;
    } else {
      if (same) { parts.push(same); same = ''; }
      if (j < m && (i === n || table[i][j + 1] >= table[i + 1][j])) added += answer[j++];
      else removed += typed[i++];
    }
  }
  swap();
  if (same) parts.push(same);
  return parts;
}

function spellingChangesNote(parts) {
  let kept = 0, removed = 0, added = 0;
  for (const part of parts) {
    if (typeof part === 'string') kept += part.length;
    else { removed += part[0].length; added += part[1].length; }
  }
  if (!kept) return '这个写法和正确答案不同，对照一下正确的拼法。';
  if (!removed) return '少写了 ' + added + ' 个字母，对照绿色部分补上。';
  if (!added) return '多写了 ' + removed + ' 个字母，对照红色部分删掉。';
  if (removed === added) return '有 ' + removed + ' 个字母写得不一样，对照红色的部分改一改。';
  return '有几处字母不一样，对照红色和绿色的部分改一改。';
}

function createTreeWriting({get, byId, stories, button, shuffle, setAnswer, stopAudio, choose}) {
  const input = get('spell');
  const picker = get('reading-choice');
  const keys = Object.keys(stories);
  let topic, selected = 'strong';
  let question, mark, reason, translated = false, narration = 0, readingAll = false;
  for (const [key, story] of Object.entries(stories)) {
    if (topic?.label !== story.topic) {
      topic = document.createElement('optgroup');
      topic.label = story.topic;
      picker.append(topic);
    }
    topic.append(new Option(story.zh + ' · ' + key, key));
  }
  picker.add(new Option('全部 30 篇 · 90 题', 'all'));
  picker.onchange = () => choose(picker.value);
  function nextStory() {
    choose(keys[(keys.indexOf(selected) + 1) % keys.length]);
  }
  get('reading-next').onclick = nextStory;

  function select(key) {
    selected = keys.includes(key) || key === 'all' ? key : 'strong';
    picker.value = selected;
    get('reading-next').hidden = selected === 'all';
    return selected;
  }

  function readingRound(first) {
    const order = selected === 'all' ? keys.slice() : [selected];
    const start = byId.get(first);
    // 从词卡或成长报告进入时先练指定的空，再练同篇其余各空。
    if (start?.passage && order.includes(start.passage)) {
      order.unshift(...order.splice(order.indexOf(start.passage), 1));
    }
    const list = order.flatMap(key => stories[key].lines.filter(line => line.question)
      .map(line => byId.get(line.question)));
    if (list.includes(start)) list.unshift(...list.splice(list.indexOf(start), 1));
    return list;
  }

  function stopReading() {
    narration++;
    readingAll = false;
    get('narrate').textContent = '听整篇';
    get('lines').querySelector('.is-speaking')?.classList.remove('is-speaking');
  }

  function read(rows, single) {
    stopAudio();
    const id = narration;
    readingAll = !single;
    if (!single) get('narrate').textContent = '停止朗读';
    get('speech-error').textContent = '';
    const fail = () => {
      if (id !== narration) return;
      stopReading();
      get('speech-error').textContent = '暂时无法朗读，可以先读短文或展开中文。';
    };
    function play(i) {
      if (id !== narration) return;
      if (!rows[i]) return stopReading();
      const {row, text} = rows[i];
      row.classList.add('is-speaking');
      if (!window.TTS) return fail();
      window.TTS.speak(text, {onerror: fail, onend() {
        if (id !== narration) return;
        row.classList.remove('is-speaking');
        play(i + 1);
      }});
    }
    play(0);
  }

  function translation() {
    get('translate').textContent = translated ? '隐藏中文' : '显示中文';
    get('translate').setAttribute('aria-pressed', String(translated));
    get('story-name').hidden = !translated;
    get('lines').querySelectorAll('.line-zh').forEach(el => { el.hidden = !translated; });
  }
  get('translate').onclick = () => {
    translated = !translated;
    translation();
  };

  function renderStory(q, done) {
    const story = stories[q.passage];
    get('story-title').textContent = story.title;
    get('story-name').textContent = story.zh;
    get('story-topic').textContent = story.topic + ' · 第 ' + (keys.indexOf(q.passage) + 1) + ' 篇';
    get('story-image').src = story.image;
    get('story-image').alt = story.zh + '情境图';
    const rows = [];
    let gap = 0, missing = 0;
    story.lines.forEach((line, index) => {
      const row = document.createElement('div');
      const body = document.createElement('div');
      const english = document.createElement('p');
      english.lang = 'en';
      const chinese = document.createElement('p');
      chinese.className = 'line-zh';
      chinese.textContent = line.zh;
      const target = byId.get(line.question);
      let text = line.en;
      if (target) {
        gap++;
        const [before, after] = target.target.split('___');
        const word = document.createElement('mark');
        const solved = done.has(target.id);
        word.textContent = solved ? target.answer : '（' + gap + '）';
        if (!solved) {
          missing++;
          word.className = 'line-gap';
          text = target.target.replace('___', 'blank');
        }
        if (target === q) {
          row.classList.add('reading-active');
          row.setAttribute('aria-current', 'step');
          get('writing-label').textContent = '第 ' + gap + ' 空 · 写出合适的词形';
        }
        english.append(before, word, after);
      } else english.textContent = text;
      const say = button('▶');
      say.setAttribute('aria-label', '朗读第 ' + (index + 1) + ' 句');
      say.onclick = () => read([{row, text}], true);
      body.append(english, chinese);
      row.append(say, body);
      rows.push({row, text});
    });
    get('lines').replaceChildren(...rows.map(item => item.row));
    get('story-note').textContent = missing ? '点三角听一句。没填过的空读作 blank。' : '三个空都填过了，听一听完整的故事吧。';
    get('narrate').onclick = () => {
      if (readingAll) stopAudio();
      else read(rows, false);
    };
    translation();
  }

  function updateAnswer() {
    const word = input.value.trim().toLowerCase();
    input.setCustomValidity(word && !/^[a-z]+$/.test(word) ? '请只输入英文字母。' : '');
    if (question.kind === 'correct') {
      setAnswer(word && mark != null && reason != null ? {word, mark, reason} : null);
    } else setAnswer(word);
  }
  input.oninput = updateAnswer;

  function selectButton(parent, el) {
    for (const item of parent.children) item.setAttribute('aria-pressed', String(item === el));
  }

  function correction(q) {
    mark = reason = null;
    input.value = q.typo;
    const letters = get('typo');
    letters.replaceChildren(...[...q.typo].map((letter, index) => {
      const el = button(letter);
      el.lang = 'en';
      el.setAttribute('aria-label', '第 ' + (index + 1) + ' 个字母 ' + letter);
      el.setAttribute('aria-pressed', 'false');
      el.onclick = () => {
        mark = index;
        selectButton(letters, el);
        updateAnswer();
        if (input.value === q.typo) {
          input.focus({preventScroll: true});
          input.setSelectionRange(index, index + 1);
        }
      };
      return el;
    }));
    const reasons = get('reasons');
    reasons.replaceChildren(...shuffle(q.reasons).map(text => {
      const el = button(text);
      el.setAttribute('aria-pressed', 'false');
      el.onclick = () => {
        reason = q.reasons.indexOf(text);
        selectButton(reasons, el);
        updateAnswer();
      };
      return el;
    }));
  }

  const comparison = get('comparison');
  function cancelChanges() {
    comparison.getAnimations?.({subtree: true}).forEach(effect => effect.cancel());
  }
  function animateChanges() {
    cancelChanges();
    if (window.StudyEffects?.motion !== 'full' || !comparison.animate) return;
    const [before, after] = comparison.children;
    for (const segment of after.children) {
      const original = before.children[segment.dataset.origin];
      const from = original ? {transform: 'translate(' + (original.offsetLeft - segment.offsetLeft) + 'px,'
        + (original.offsetTop - segment.offsetTop) + 'px)'} : {opacity: 0, transform: 'translateY(10px)'};
      segment.animate([from, {opacity: 1, transform: 'none'}],
        {duration: 480, delay: original ? 0 : 220, fill: 'backwards', easing: 'ease-out'});
    }
    for (const old of before.querySelectorAll('del')) {
      old.animate([{opacity: 1}, {opacity: 0}, {opacity: 1}], {duration: 650});
    }
  }
  window.StudyEffects?.watch(comparison, cancelChanges);
  document.addEventListener('study:effects-change', () => {
    cancelChanges();
    get('replay-fix').hidden = comparison.hidden || window.StudyEffects?.motion !== 'full';
  });
  get('replay-fix').onclick = animateChanges;

  function showChanges(parts, labels) {
    const before = document.createElement('div');
    const after = document.createElement('div');
    before.lang = after.lang = 'en';
    before.setAttribute('aria-label', labels?.[0] || '改前');
    after.setAttribute('aria-label', labels?.[1] || '改后');
    if (labels) { before.dataset.label = labels[0]; after.dataset.label = labels[1]; }
    for (const part of parts) {
      const same = typeof part === 'string';
      const [old, fixed] = same ? [part, part] : part;
      if (old) {
        const el = document.createElement(same ? 'span' : 'del');
        el.textContent = old;
        before.append(el);
      }
      if (fixed) {
        const el = document.createElement(same ? 'span' : 'ins');
        if (same) el.dataset.origin = before.childElementCount - 1;
        el.textContent = fixed;
        after.append(el);
      }
    }
    comparison.replaceChildren(before, after);
    animateChanges();
  }

  function show(q, done) {
    question = q;
    cancelChanges();
    const fixing = q.kind === 'correct';
    const reading = q.kind === 'reading';
    const mode = q.transfer_mode || q.kind;
    const filling = mode === 'fill' || q.recall_mode === 'family';
    input.hidden = !(fixing || reading || filling || mode === 'spell' || q.kind === 'recall' || q.kind === 'usage');
    input.disabled = input.hidden || q.recall_mode === 'audio';
    input.placeholder = input.disabled && !input.hidden ? '先听一听，或查看提示' : '在这里拼出单词';
    input.value = '';
    input.setCustomValidity('');
    get('base-row').hidden = !(reading || filling || (q.kind === 'usage' && q.base));
    get('stem').textContent = q.base || '';
    get('writing-label').textContent = '写出合适的词形';
    get('fix-where').hidden = get('fix-why').hidden = !fixing;
    get('story').hidden = !reading;
    get('writing-feedback').hidden = comparison.hidden = get('replay-fix').hidden = true;
    get('fix-lab').hidden = get('open-passage').hidden = true;
    if (fixing) correction(q);
    if (reading) renderStory(q, done);
  }

  function feedback(q, answer, done, wholeStory) {
    const report = get('writing-feedback');
    // 自己敲出整个词的题才做字母对照；选择题、拼块题和纠错题各有反馈。
    const typed = q.kind !== 'correct' && typeof answer === 'string' && !input.hidden;
    report.textContent = '';
    if (q.kind === 'correct') {
      const found = q.marks.includes(answer.mark);
      const fixed = answer.word === q.answer;
      for (const group of [get('typo'), get('reasons')]) {
        for (const el of group.children) el.disabled = true;
      }
      const checks = [found ? '找对了位置' : '再看看改动的位置', fixed ? '拼写正确' : '核对改后的拼写',
        answer.reason === 0 ? '原因正确' : '再想想原因'];
      report.textContent = checks.join(' · ') + '。' + q.reasons[0];
      comparison.hidden = get('fix-lab').hidden = false;
      get('replay-fix').hidden = window.StudyEffects?.motion !== 'full';
      get('fix-lab').href = q.lab_url;
      showChanges(q.parts);
    } else if (q.relatives) {
      if (answer !== q.answer) {
        report.textContent = q.relatives.includes(answer)
          ? '词形要换一换。你写的也是这个家族的词，看看句子里需要哪一种。'
          : '请核对拼写。这个写法没有收在本组里，逐个字母对照一下。';
      }
      if (q.formation) report.textContent += q.formation;
      if (q.passage) {
        renderStory(q, done);
        get('open-passage').hidden = wholeStory;
        get('open-passage').href = '?root=practice&kind=reading&passage=' + q.passage + '#tree-workspace';
      }
    } else if (typed && answer !== q.answer) report.textContent = spellingChangesNote(spellingChanges(answer, q.answer));
    if (typed && answer !== q.answer) {
      // 答错后把刚输入的词和正确答案逐字母对照；答对时不回显输入。
      comparison.hidden = false;
      get('replay-fix').hidden = window.StudyEffects?.motion !== 'full';
      showChanges(spellingChanges(answer, q.answer), ['你写的', '正确的']);
    }
    report.hidden = !report.textContent;
  }

  return {select, readingRound, show, feedback, stopReading, nextStory};
}

if (typeof module !== 'undefined') module.exports = {spellingChanges, spellingChangesNote};
