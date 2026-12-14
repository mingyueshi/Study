/* 音素原声、跟读与专题导航共用播放生命周期。 */
'use strict';

(() => {
  let current = null;
  let finishCurrent = null;
  const status = document.getElementById('ph-audio-status');

  function stopAudio() {
    if (current) {
      current.onended = null;
      current.onerror = null;
      current.pause();
      current = null;
    }
    if (finishCurrent) { finishCurrent({ok: false, cancelled: true}); finishCurrent = null; }
  }

  function playAudio(url) {
    stopAudio();
    window.TTS?.stopSequence();
    return new Promise((resolve) => {
      const audio = new Audio(url);
      current = audio;
      finishCurrent = resolve;
      const volume = Number(document.getElementById('tts-volume')?.value ?? 1);
      audio.volume = Math.min(1, Math.max(0, volume));
      const finish = (ok) => {
        if (current !== audio) return;
        current = null;
        finishCurrent = null;
        audio.onended = null;
        audio.onerror = null;
        resolve({ok, cancelled: false});
      };
      audio.onended = () => finish(true);
      audio.onerror = () => finish(false);
      audio.play().catch(() => finish(false));
    });
  }
  window.PhoneticsAudio = {play: playAudio, stop: stopAudio};

  // 在对比卡里听一个本地音素。完整听过才能选，不动自测进度。
  document.querySelectorAll('.ph-guess').forEach(game => {
    const sounds = game.closest('.ph-contrast-card').querySelectorAll('[data-audio]');
    const choices = game.querySelectorAll('.ph-guess-choice');
    const listen = game.querySelector('[data-guess-listen]');
    const note = game.querySelector('[role="status"]');
    let answer = null;
    game.hidden = false;
    listen.addEventListener('click', async () => {
      if (listen.getAttribute('aria-busy') === 'true') return;
      answer ??= Math.floor(Math.random() * sounds.length);
      listen.setAttribute('aria-busy', 'true');
      choices.forEach(choice => { choice.hidden = false; choice.disabled = true; });
      note.textContent = '仔细听，是哪一个音？';
      const result = await playAudio(sounds[answer].dataset.audio).catch(() => ({ok: false}));
      listen.setAttribute('aria-busy', 'false');
      listen.textContent = result.ok ? '再听一遍' : '重新听音';
      if (result.ok) {
        choices.forEach(choice => { choice.disabled = false; });
        note.textContent = '选出你听到的音标，再读一个例词。';
      } else {
        note.textContent = result.cancelled ? '声音已停止，准备好后再听。' : '没能播放这个音。可以重试，或点上面的例词跟读。';
      }
    });
    choices.forEach((choice, index) => choice.addEventListener('click', () => {
      if (answer === null) return;
      const example = sounds[answer].closest('.ph-compare-sound').querySelector('[data-say]')?.dataset.say || sounds[answer].dataset.fallback;
      note.textContent = (answer === index ? '听对了！' : '再辨一辨。') +
        `刚才是 ${choices[answer].textContent}，试着读读 ${example}。`;
      answer = null;
      listen.textContent = '换人再猜';
      listen.focus({preventScroll: true});
      choices.forEach(button => { button.hidden = true; });
    }));
  });

  // 在共享 TTS 的冒泡监听之前停止音素音频，避免两种声音重叠。
  document.addEventListener('click', (event) => {
    if (event.target.closest('[data-say], [data-tts-sequence], [data-ph-stop], [data-ph-restart]')) stopAudio();
  }, true);
  document.getElementById('tts-voice')?.addEventListener('change', stopAudio);
  document.addEventListener('click', async (event) => {
    const button = event.target.closest('[data-audio]');
    if (button) {
      event.preventDefault();
      if (status) status.textContent = '';
      const result = await playAudio(button.dataset.audio);
      if (!result.ok && !result.cancelled) {
        if (status) status.textContent = '音素音频暂时无法播放，改听例词的读音。';
        if (button.dataset.fallback) window.TTS?.speak(button.dataset.fallback);
      }
    }
    if (event.target.closest('[data-ph-stop]')) window.TTS?.resetSequence();
    const restart = event.target.closest('[data-ph-restart]');
    if (restart) {
      window.TTS?.resetSequence();
      restart.closest('.ph-group').querySelector('[data-tts-sequence]').click();
    }
  });

  const nav = document.querySelector('.library-layout .unit-nav');
  const groups = Array.from(document.querySelectorAll('.ph-group'));
  if (!nav || !groups.length) return;
  let activeGroup;
  function activateHash(scroll = false) {
    const target = document.getElementById(location.hash.slice(1));
    const group = target?.closest('.ph-group') || groups[0];
    if (activeGroup !== group) {
      stopAudio();
      window.TTS?.resetSequence();
      activeGroup = group;
      document.dispatchEvent(new CustomEvent('phonetics:groupchange'));
    }
    groups.forEach((item) => { item.hidden = item !== group; });
    nav.querySelectorAll('a').forEach((link) => {
      if (link.getAttribute('href') === `#${group.id}`) link.setAttribute('aria-current', 'page');
      else link.removeAttribute('aria-current');
    });
    if (scroll && target) {
      const focus = target === group ? target.querySelector('h2') : target;
      focus.setAttribute('tabindex', '-1');
      focus.focus({preventScroll: true});
      focus.scrollIntoView({block: 'start'});
    }
  }
  document.addEventListener('click', (event) => {
    const link = event.target.closest('a[href^="#"]');
    if (!link || event.ctrlKey || event.metaKey || event.shiftKey || event.altKey || event.button > 0) return;
    const hash = link.getAttribute('href');
    if (!document.getElementById(hash.slice(1))?.closest('.ph-group')) return;
    event.preventDefault();
    history.pushState(null, '', hash);
    activateHash(true);
  });
  window.addEventListener('hashchange', () => activateHash(true));
  window.addEventListener('pagehide', stopAudio);
  document.addEventListener('visibilitychange', () => {
    if (document.hidden) { stopAudio(); window.TTS?.resetSequence(); }
  });
  activateHash(Boolean(location.hash));
})();
