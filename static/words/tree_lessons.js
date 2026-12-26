/* 单词家谱和拼读辨析只增强当前课的服务端内容。 */
'use strict';

(() => {
  const lesson = document.querySelector('.word-lesson');
  if (!lesson) return;
  const status = lesson.querySelector('[data-audio-status]');
  let playId = 0;
  function speak(text, onFailure) {
    const id = ++playId;
    status.textContent = '';
    const onerror = () => {
      if (id !== playId) return;
      if (onFailure) onFailure();
      else status.textContent = '暂时无法朗读，可以先看单词和双语例句。';
    };
    if (!window.TTS) return onerror();
    window.TTS.stopSequence();
    window.TTS.speak(text, {onerror});
  }

  const relatives = lesson.querySelectorAll('[data-relative]');
  const cards = lesson.querySelectorAll('[data-relative-card]');
  const panel = lesson.querySelector('#tree-panel');
  for (const item of lesson.querySelectorAll('[data-pronounce]')) {
    item.hidden = false;
    item.addEventListener('click', event => {
      if (item.dataset.relative) {
        if (event.ctrlKey || event.metaKey || event.shiftKey || event.altKey || event.button !== 0) return;
        event.preventDefault();
        for (const link of relatives) {
          if (link === item) link.setAttribute('aria-current', 'true');
          else link.removeAttribute('aria-current');
        }
        for (const card of cards) card.hidden = card.dataset.relativeCard !== item.dataset.relative;
        const url = new URL(item.href);
        url.hash = '';
        history.replaceState(history.state, '', url);
        const clear = document.querySelector('[data-tree-clear-search]');
        if (clear) {
          url.searchParams.delete('q');
          url.searchParams.delete('within');
          url.hash = 'tree-panel';
          clear.href = url;
        }
        panel.scrollIntoView({block: 'nearest'});
      }
      speak(item.dataset.pronounce);
    });
  }

  const quiz = lesson.querySelector('[data-contrast-quiz]');
  if (!quiz) return;
  const sentenceMode = quiz.dataset.kind === 'homophone';
  const options = [...quiz.querySelectorAll('[data-choice]')];
  const listen = quiz.querySelector('[data-quiz-listen]');
  const hint = quiz.querySelector('[data-quiz-hint]');
  const feedback = quiz.querySelector('[data-quiz-feedback]');
  const again = quiz.querySelector('[data-quiz-again]');
  const prompt = listen.textContent;
  let answer, text, clue;

  function start() {
    const index = Math.floor(Math.random() * options.length);
    answer = options[index];
    // 同音词用完整句子的语境出题，不能靠孤立读音判断拼写。
    const sentence = lesson.querySelectorAll('.lesson-sentence')[index];
    text = sentenceMode ? sentence.querySelector('[lang="en"]').textContent : answer.dataset.choice;
    clue = sentenceMode ? sentence.querySelector('p + p').textContent : answer.dataset.clue;
    for (const option of options) {
      option.disabled = true;
      option.classList.remove('is-answer');
    }
    feedback.textContent = '准备好后，先听或看提示，再选择。';
    listen.textContent = prompt;
    hint.hidden = false;
    again.hidden = true;
  }
  function enable() {
    for (const option of options) option.disabled = false;
  }
  listen.addEventListener('click', () => {
    if (again.hidden) {
      enable();
      feedback.textContent = sentenceMode ? '哪一个词符合句意？' : '哪个词与你听到的读音相同？';
    }
    listen.textContent = '再听一遍';
    speak(text, () => {
      if (again.hidden) feedback.textContent = '暂时无法朗读，请根据中文选择。' + clue;
      else status.textContent = '暂时无法朗读，可以先看上面的例句。';
    });
  });
  hint.addEventListener('click', () => {
    playId++;
    enable();
    feedback.textContent = '中文提示 · ' + clue;
  });
  for (const option of options) {
    option.addEventListener('click', () => {
      playId++;
      if (option !== answer) {
        feedback.textContent = '再试一次。' + option.dataset.choice + ' 表示「' + option.dataset.clue + '」，再想想提示。' + clue;
        return;
      }
      for (const button of options) button.disabled = true;
      option.classList.add('is-answer');
      feedback.textContent = '答对了！' + answer.dataset.choice + ' · ' + clue;
      hint.hidden = true;
      again.hidden = false;
      again.focus({preventScroll: true});
    });
  }
  again.addEventListener('click', () => {
    playId++;
    window.TTS?.stopSequence();
    start();
    listen.focus({preventScroll: true});
  });
  start();
  quiz.hidden = false;
})();
