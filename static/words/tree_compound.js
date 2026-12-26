(() => {
  'use strict';

  const workspace = document.querySelector('.tree-compound');
  if (!workspace) return;
  const audio = workspace.querySelector('[data-compound-audio]');
  let playback = 0;
  function stop() {
    playback++;
    window.TTS?.stopSequence?.();
    audio.textContent = '';
  }
  for (const button of workspace.querySelectorAll('[data-compound-say]')) {
    button.hidden = false;
    button.addEventListener('click', () => {
      stop();
      const id = playback;
      const onerror = () => {
        if (id === playback) audio.textContent = '暂时无法朗读，可以先看拼写和例句。';
      };
      if (window.TTS?.speak) window.TTS.speak(button.dataset.compoundSay, {onerror});
      else onerror();
    });
  }
  window.addEventListener('pagehide', stop);

  const form = workspace.querySelector('[data-compound-form]');
  if (form) {
    const pairings = JSON.parse(document.getElementById('compound-pairings').textContent);
    const {left, right} = form.elements;
    const result = workspace.querySelector('[data-compound-result]');
    const preview = workspace.querySelector('[data-compound-preview]');
    const split = workspace.querySelector('[data-compound-split]');
    const nearby = workspace.querySelector('.compound-nearby');
    const links = nearby.querySelector('.tree-tools');
    const initialLinks = [...links.children];
    const parts = result.querySelector('.compound-parts');
    if (parts) parts.hidden = true;

    // 换一边时只轮转能与另一边拼上的词，两个下拉框仍然可以自由选择。
    function updatePiece(select, matches) {
      const tile = select.closest('.compound-piece');
      const note = tile.querySelector('[data-part-note]');
      note.textContent = select.selectedOptions[0].dataset.zh;
      note.hidden = false;
      const cycle = tile.querySelector('[data-compound-cycle]');
      const next = matches[(matches.indexOf(select.value) + 1) % matches.length];
      cycle.value = next;
      cycle.hidden = next === select.value;
    }

    function piece(word, side) {
      const span = document.createElement('span');
      span.className = 'compound-' + side;
      span.textContent = word;
      return span;
    }

    function update() {
      const pending = !left.selectedOptions[0].defaultSelected || !right.selectedOptions[0].defaultSelected;
      updatePiece(left, pairings.filter(([, b]) => b === right.value).map(([a]) => a));
      updatePiece(right, pairings.filter(([a]) => a === left.value).map(([, b]) => b));
      result.hidden = pending;
      if (split) split.hidden = pending;
      preview.textContent = pending ? '点「拼一拼」查看 ' + left.value + ' + ' + right.value + ' 的结果。' : '';
      if (!pending) {
        links.replaceChildren(...initialLinks);
        nearby.hidden = false;
        return;
      }
      links.replaceChildren();
      for (const [a, b] of pairings) {
        if (a !== left.value && b !== right.value) continue;
        if (a === left.value && b === right.value) continue;
        const link = document.createElement('a');
        link.href = '?root=compound&word=' + a + b + '#tree-workspace';
        link.className = 'tree-tool';
        link.lang = 'en';
        link.append(piece(a, 'left'), ' + ', piece(b, 'right'));
        links.append(link);
      }
      nearby.hidden = !links.childElementCount;
    }
    form.addEventListener('change', () => {
      stop();
      update();
    });
    for (const button of form.querySelectorAll('[data-compound-cycle]')) {
      button.addEventListener('click', () => {
        const select = form.elements[button.dataset.compoundCycle];
        select.value = button.value;
        select.dispatchEvent(new Event('change', {bubbles: true}));
        if (button.hidden) select.focus();
      });
    }
    update();
    // 浏览器返回上一页时，避免恢复未提交的选项和上次的词卡。
    window.addEventListener('pageshow', event => {
      if (event.persisted) {
        form.reset();
        update();
      }
    });
    document.addEventListener('click', event => {
      const link = event.target.closest('.compound-nearby a, [data-compound-link]');
      if (link && link.search === location.search && result.hidden) {
        form.reset();
        update();
      }
    });
  }

  const game = workspace.querySelector('[data-split-game]');
  if (!game) return;
  const {splitAt, answer, hint} = game.parentElement.dataset;
  const letters = game.querySelector('.compound-letters');
  const word = workspace.querySelector('[data-compound-word]').textContent;
  const feedback = game.querySelector('[data-split-feedback]');
  const meanings = game.querySelector('.compound-meanings');
  const details = workspace.querySelector('[data-split-answer]');
  let attempts = 0;
  game.hidden = false;
  for (const button of letters.querySelectorAll('[data-cut]')) {
    button.addEventListener('click', () => {
      const pos = Number(button.dataset.cut);
      if (pos !== Number(splitAt)) {
        const clue = attempts++ ? '左边的词表示“' + hint + '”。' : '看看两边能不能各读成一个词。';
        feedback.textContent = word.slice(0, pos) + ' + ' + word.slice(pos) + '，再试一次。' + clue;
        return;
      }
      for (const [i, letter] of [...letters.children].entries()) {
        letter.className = i < pos ? 'compound-left' : 'compound-right';
        if (letter.tagName === 'BUTTON') letter.disabled = true;
      }
      game.querySelector('[data-split-task]').hidden = true;
      feedback.textContent = '拆对了！';
      meanings.hidden = false;
      meanings.querySelector('button').focus();
    });
  }
  for (const button of meanings.querySelectorAll('[data-meaning]')) {
    button.addEventListener('click', () => {
      if (button.dataset.meaning !== answer) {
        feedback.textContent = '再想想。“' + button.dataset.meaning + '”和这个词没对上。两个词拼在一起，意思有时会变。';
        return;
      }
      feedback.textContent = '选对了！' + word + ' 的意思是“' + answer + '”。';
      details.open = true;
      details.querySelector('summary').focus();
      meanings.hidden = true;
    });
  }
})();
