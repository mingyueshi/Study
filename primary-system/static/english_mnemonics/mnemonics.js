'use strict';

(() => {
  const root = document.querySelector('[data-mnemonics]');
  if (!root) return;

  function revealBookmark() {
    const target = document.getElementById(location.hash.slice(1));
    if (!target || !root.contains(target)) return;
    if (target.matches('.mnemonic-card')) target.open = true;
    const group = target.closest('.mnemonic-group');
    if (!group) return;
    root.querySelectorAll('.mnemonic-sidebar a').forEach(link => {
      if (link.hash === `#${group.id}`) link.setAttribute('aria-current', 'location');
      else link.removeAttribute('aria-current');
    });
  }
  revealBookmark();
  window.addEventListener('hashchange', revealBookmark);

  let playing;
  function say(button) {
    const feedback = button.closest('.mnemonic-card').querySelector('[data-mnemonic-audio]');
    const unavailable = '暂时无法点读，请检查设备是否有可用的英语语音。';
    if (playing) playing.button.removeAttribute('data-playing');
    const playback = {button};
    playing = playback;
    feedback.textContent = '';
    button.setAttribute('data-playing', '');

    function finish(message = '') {
      if (playing !== playback) return;
      button.removeAttribute('data-playing');
      feedback.textContent = message;
      playing = null;
    }
    if (!window.SpeechKit) {
      finish(unavailable);
      return;
    }
    window.SpeechKit.speak(button.dataset.mnemonicSay.replaceAll(' → ', '. '), {
      lang: 'en-US', rate: .85,
      onend: () => finish(),
      onerror: ({error}) => finish(['canceled', 'interrupted'].includes(error) ? '' : unavailable),
    });
  }

  root.addEventListener('click', event => {
    const button = event.target.closest('button');
    if (!button) return;
    if (button.hasAttribute('data-mnemonic-say')) {
      say(button);
      return;
    }
    const question = button.closest('[data-mnemonic-question]');
    if (!question) return;
    const options = question.querySelectorAll('[data-mnemonic-option]');
    const feedback = question.querySelector('[data-mnemonic-feedback]');
    const answer = question.querySelector('[data-mnemonic-answer]');
    if (button.hasAttribute('data-mnemonic-retry')) {
      delete question.dataset.result;
      options.forEach(option => {
        option.setAttribute('aria-pressed', 'false');
        option.removeAttribute('aria-disabled');
      });
      options[0].focus();
      feedback.textContent = '';
      answer.hidden = true;
      return;
    }
    if (!button.hasAttribute('data-mnemonic-option') || question.dataset.result === 'correct') return;

    const correct = button.dataset.mnemonicOption === question.dataset.answer;
    question.dataset.result = correct ? 'correct' : 'retry';
    options.forEach(option => {
      option.setAttribute('aria-pressed', String(option === button));
      if (correct) option.setAttribute('aria-disabled', 'true');
    });
    feedback.textContent = correct ? '答对了！' : '再试一次。可以回看两个例子的区别。';
    answer.hidden = !correct;
  });

  window.addEventListener('pagehide', () => {
    if (!playing) return;
    playing.button.removeAttribute('data-playing');
    playing = null;
    window.speechSynthesis?.cancel();
  });
})();
