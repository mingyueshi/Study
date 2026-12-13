/* 音调和响度 · 仅由试听按钮启动，不依赖系统提示音，也不保存声音。 */
'use strict';
(() => {
  const data = typeof module !== 'undefined' ? require('./sci-family-data.js').listening : window.SciFamilyData?.listening;
  const choices = {higher: '音调更高', lower: '音调更低', louder: '声音更响', softer: '声音更轻'};
  const missing = '这里暂时不能试听。可以拖动上方滑杆，比一比波峰的间距和高度。';
  const conflict = '有朗读或其他媒体正在播放。请等它结束后再试听。';
  const note = (frequency, amplitude) => ({frequency, amplitude, hz: data.hz[frequency - 1], gain: data.gain[amplitude - 1]});
  const label = tone => `${tone.hz} 赫兹 · 幅度 ${tone.amplitude} 档`;
  function compare(a, b) {
    if (a.frequency !== b.frequency && a.amplitude !== b.amplitude) return '快慢和幅度都变了。把其中一项调回 A，再听一次。';
    if (a.frequency !== b.frequency) return `幅度相同，后一个音振动更${a.hz < b.hz ? '快，音调更高' : '慢，音调更低'}。`;
    if (a.amplitude !== b.amplitude) return `快慢相同，后一个音幅度更${a.gain < b.gain ? '大，声音更响' : '小，声音更轻'}。`;
    return '两个音的设置相同。只调一根滑杆，听听哪里变了。';
  }
  function challenge(previous = '') {
    const options = Object.keys(choices).filter(key => key !== previous);
    const answer = options[Math.floor(Math.random() * options.length)];
    const pitch = answer === 'higher' || answer === 'lower';
    const tones = pitch ? [note(1, 2), note(3, 2)] : [note(2, 1), note(2, 3)];
    if (answer === 'lower' || answer === 'softer') tones.reverse();
    return {tones, answer};
  }

  // 每段短音单独包络，首尾增益均为零；两音之间留出可辨认的静默。
  function schedule(context, tones, finished) {
    const start = context.currentTime + .025;
    tones.forEach((tone, index) => {
      const source = context.createOscillator(), volume = context.createGain();
      const from = start + index * .86, to = from + .58;
      source.type = 'sine';
      source.frequency.setValueAtTime(tone.hz, from);
      volume.gain.setValueAtTime(0, from);
      volume.gain.linearRampToValueAtTime(tone.gain, from + .035);
      volume.gain.setValueAtTime(tone.gain, to - .06);
      volume.gain.linearRampToValueAtTime(0, to);
      source.connect(volume);
      volume.connect(context.destination);
      if (index === tones.length - 1) source.onended = finished;
      source.start(from);
      source.stop(to);
    });
  }

  const button = (action, title, disabled = false) =>
    `<button type="button" data-listen="${action}"${disabled ? ' disabled' : ''}>${title}</button>`;
  function html() {
    if (!data) return '';
    return `<section class="sci-listen" aria-label="听一听音调和响度">
      <strong>把波形变成声音</strong>
      <div>${data.prompt}</div>
      <div class="sci-listen-pair">
        <div>当前音　<b data-listen-now></b></div>
        <div>对照音 A　<b data-listen-a>还没记录</b></div>
      </div>
      <div class="sci-listen-actions">
        ${button('play', '试听当前音')}${button('save', '记作 A')}${button('compare', '先听 A，再听当前音', true)}
        ${button('stop', '停止试听', true)}
      </div>
      <div class="sci-listen-prompt">家长记下 A，孩子只调一根滑杆。背过身听，能猜出哪根滑杆动了吗？</div>
      <div class="sci-listen-actions">
        ${button('challenge', '两音听辨挑战')}${button('replay', '再听一遍', true)}
        <span>后一个音有什么变化？</span>
      </div>
      <div class="sci-listen-actions" data-listen-options hidden>
        ${Object.entries(choices).map(([key, value]) => `<button type="button" data-listen-answer="${key}">${value}</button>`).join('')}
      </div>
      <div role="status" data-listen-status></div>
    </section>`;
  }

  const busy = () => window.speechSynthesis?.speaking || window.speechSynthesis?.pending ||
    Array.from(document.querySelectorAll('audio,video')).some(item => !item.paused && !item.ended);
  let disposeCurrent;
  function dispose() {
    disposeCurrent?.();
    disposeCurrent = null;
  }
  function mount(cards) {
    dispose();
    const root = cards.querySelector('.sci-listen');
    if (!root || !data) return;
    const card = root.closest('.kcard') || cards;
    const slider = key => card.querySelector(`[data-experiment-input="${key}"]`);
    const frequency = slider('frequency'), amplitude = slider('amplitude');
    if (!frequency || !amplitude) { root.hidden = true; return; }
    const Audio = window.AudioContext || window.webkitAudioContext;
    const current = () => note(Number(frequency.value), Number(amplitude.value));
    const status = root.querySelector('[data-listen-status]');
    const answers = root.querySelector('[data-listen-options]');
    const btn = action => root.querySelector(`[data-listen="${action}"]`);
    const now = root.querySelector('[data-listen-now]');
    const a = root.querySelector('[data-listen-a]');
    const events = new AbortController();
    const on = (node, type, fn, capture = false) => node.addEventListener(type, fn, {signal: events.signal, capture});
    let saved, question, playing, unwatch;
    now.textContent = label(current());
    if (!Audio) {
      status.textContent = missing;
      btn('play').disabled = btn('challenge').disabled = true;
    }
    function end(message) {
      const run = playing;
      if (!run) return;
      playing = null;
      clearInterval(run.monitor);
      clearTimeout(run.timeout);
      btn('stop').disabled = true;
      if (run.context.state !== 'closed') run.context.close().catch(() => {});
      status.textContent = message;
    }
    function stop() { end('试听已停止。'); }
    const inactive = () => document.hidden || !root.isConnected;
    async function play(tones, done) {
      stop();
      if (inactive()) return;
      if (!Audio) { status.textContent = missing; return; }
      if (busy()) { status.textContent = conflict; return; }
      window.StudyEffects?.stopSound?.();
      let run;
      try {
        run = {context: new Audio()};
        playing = run;
        btn('stop').disabled = false;
        status.textContent = tones.length === 1 ? '正在试听当前音…' : '依次听两个音…';
        // 浏览器可能让 resume 一直等待。停播、换课或关闭标签后不能再接着响。
        run.timeout = setTimeout(() => end(missing), 4500);
        await run.context.resume();
        if (playing !== run) return;
        if (inactive()) return stop();
        if (busy()) return end(conflict);
        run.monitor = setInterval(() => {
          if (inactive()) stop();
          else if (busy()) end(conflict);
        }, 100);
        schedule(run.context, tones, () => {
          if (playing !== run) return;
          end(done());
        });
      } catch {
        if (run && playing === run) end(missing);
        if (!run) status.textContent = missing;
      }
    }
    function resetQuestion() {
      answers.hidden = true;
      btn('replay').disabled = true;
      btn('challenge').textContent = '两音听辨挑战';
      question = null;
    }
    function listenQuestion() {
      answers.hidden = true;
      btn('replay').disabled = false;
      btn('challenge').textContent = '换一题';
      play(question.tones, () => {
        answers.hidden = false;
        return '第二个音和第一个音相比，变的是音调还是响度？';
      });
    }
    function update() {
      stop();
      resetQuestion();
      now.textContent = label(current());
      status.textContent = !Audio ? missing : saved ? '听听 A 和当前音，比较你改变的那一项。' : '按「试听当前音」听一听。';
    }
    on(frequency, 'input', update);
    on(amplitude, 'input', update);
    on(root, 'click', event => {
      const button = event.target.closest('button');
      if (!button || button.disabled) return;
      const {listen, listenAnswer} = button.dataset;
      if (listenAnswer && question && !answers.hidden) {
        if (listenAnswer !== question.answer) {
          status.textContent = '再听一遍。先哼一哼两个音，音调一样时再比响度。';
          return;
        }
        const [first, last] = question.tones;
        status.textContent = `听出来了！${compare(first, last)}前一个音 ${label(first)}，后一个音 ${label(last)}。`;
        answers.hidden = true;
        return;
      }
      if (listen === 'stop') return stop();
      if (listen === 'challenge') {
        question = challenge(question?.answer);
        return listenQuestion();
      }
      if (listen === 'replay' && question) return listenQuestion();
      resetQuestion();
      const tone = current();
      if (listen === 'play') play([tone], () => '当前音播放完了。试试只改变一根滑杆。');
      if (listen === 'save') {
        stop();
        saved = tone;
        a.textContent = label(saved);
        btn('compare').disabled = !Audio;
        status.textContent = Audio ? '记住 A 了。调一根滑杆，再按「先听 A，再听当前音」。' : missing;
      }
      if (listen === 'compare' && saved) play([saved, tone], () => compare(saved, tone));
    });
    on(document, 'play', () => end(conflict), true);
    if (window.StudyEffects?.watch) unwatch = window.StudyEffects.watch(root, stop);
    else {
      on(window, 'pagehide', stop);
      on(document, 'visibilitychange', () => { if (document.hidden) stop(); });
      if (typeof IntersectionObserver !== 'undefined') {
        const observer = new IntersectionObserver(entries => {
          if (entries.some(entry => !entry.isIntersecting)) stop();
        });
        observer.observe(root);
        unwatch = () => observer.disconnect();
      }
    }
    disposeCurrent = () => { stop(); unwatch?.(); events.abort(); };
  }
  if (typeof window !== 'undefined') window.SciListen = {html, mount, dispose};
  if (typeof module !== 'undefined') module.exports = {html, note, challenge, compare, schedule};
})();
