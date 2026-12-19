/* in、on、at 时空指南：点读例句，让猫走到对应的地方，切换嵌套图的层次，并在页面内核对选一选。 */
'use strict';

(() => {
  const root = document.querySelector('[data-prep]');
  if (!root) return;

  /* 点读：朗读中的按钮高亮，失败时在所在一节提示。 */
  const UNAVAILABLE = '暂时无法点读，请检查设备是否有可用的英语语音。';
  let playing;
  function say(button) {
    const feedback = button.closest('.prep-section')?.querySelector('[data-prep-audio]');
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

  /* 猫的三处落点，对应场景图里盒子、桌面和门口的位置。 */
  const CAT_AT = {box: [107, 150], table: [244, 126], door: [404, 204]};
  const scene = root.querySelector('[data-prep-scene]');
  const cat = scene.querySelector('[data-prep-cat]');
  const sceneLabel = scene.querySelector('title');
  const spots = [...root.querySelectorAll('[data-prep-spot]')];
  function showSpot(spot) {
    const current = spots.find((button) => button.dataset.prepSpot === spot);
    if (!current) return;
    cat.style.transform = `translate(${CAT_AT[spot][0]}px, ${CAT_AT[spot][1]}px)`;
    sceneLabel.textContent = current.querySelector('.prep-zh').textContent;
    spots.forEach((button) => button.setAttribute('aria-pressed', String(button === current)));
  }

  /* 嵌套图：服务端已把第一层标为当前；有脚本时只列当前一层的说法。 */
  const levelButtons = [...root.querySelectorAll('[data-prep-level]')];
  const frames = [...root.querySelectorAll('[data-prep-frame]')];
  const levelPanels = [...root.querySelectorAll('[data-prep-level-panel]')];
  function showLevel(id) {
    levelButtons.forEach((button) => button.setAttribute('aria-pressed', String(button.dataset.prepLevel === id)));
    frames.forEach((frame) => frame.classList.toggle('is-current', frame.dataset.prepFrame === id));
    levelPanels.forEach((panel) => { panel.hidden = panel.dataset.prepLevelPanel !== id; });
  }

  /* 选一选：选错可以把这个选项划掉再选，选对后揭晓完整句子和原因；全部在页面内完成。 */
  const quiz = root.querySelector('[data-prep-quiz]');
  const questions = [...quiz.querySelectorAll('[data-prep-question]')];
  const progress = quiz.querySelector('[data-prep-progress]');
  const reset = quiz.querySelector('[data-prep-reset]');
  const optionsOf = (question) => [...question.querySelectorAll('[data-prep-option]')];
  function sync() {
    const count = questions.filter((question) => question.dataset.result === 'correct').length;
    progress.firstElementChild.textContent = count;
    progress.hidden = count === 0;
    reset.hidden = count === 0;
    return count;
  }
  function clearQuestion(question, focus) {
    delete question.dataset.result;
    const blank = question.querySelector('[data-prep-blank]');
    blank.firstElementChild.textContent = '空位';
    blank.lastElementChild.textContent = '___';
    question.querySelector('[data-prep-feedback]').textContent = '';
    question.querySelector('[data-prep-answer]').hidden = true;
    const options = optionsOf(question);
    options.forEach((option) => {
      option.setAttribute('aria-pressed', 'false');
      option.removeAttribute('aria-disabled');
      delete option.dataset.wrong;
    });
    if (focus) options[0].focus();
  }
  function answer(question, option) {
    const picked = option.dataset.prepOption;
    const feedback = question.querySelector('[data-prep-feedback]');
    if (picked !== question.dataset.answer) {
      option.dataset.wrong = '';
      option.setAttribute('aria-disabled', 'true');
      feedback.textContent = '不对，再选一次。可以回看上面的卡片。';
      return;
    }
    question.dataset.result = 'correct';
    optionsOf(question).forEach((item) => item.setAttribute('aria-disabled', 'true'));
    option.setAttribute('aria-pressed', 'true');
    const blank = question.querySelector('[data-prep-blank]');
    blank.firstElementChild.textContent = picked;
    blank.lastElementChild.textContent = picked;
    question.querySelector('[data-prep-answer]').hidden = false;
    feedback.textContent = sync() === questions.length ? `答对了！${questions.length} 道全部完成。` : '答对了！';
    if (questions.every((item) => item.dataset.result === 'correct')) {
      try { window.StudyEffects?.celebrate({key: 'prep-quiz', target: quiz}); } catch (error) { /* 可选反馈 */ }
    }
  }

  root.addEventListener('click', (event) => {
    const button = event.target.closest('button');
    if (button && button.hasAttribute('data-prep-say')) say(button);
    if (button && button.hasAttribute('data-prep-spot')) showSpot(button.dataset.prepSpot);
    if (button && button.hasAttribute('data-prep-level')) showLevel(button.dataset.prepLevel);
    const label = event.target.closest('[data-prep-frame-label]');
    if (label) showLevel(label.dataset.prepFrameLabel);
    if (!button) return;
    const question = button.closest('[data-prep-question]');
    if (question && button.hasAttribute('data-prep-retry')) {
      clearQuestion(question, true);
      sync();
    } else if (question && button.hasAttribute('data-prep-option')) {
      if (question.dataset.result !== 'correct' && !button.hasAttribute('aria-disabled')) answer(question, button);
    } else if (button.hasAttribute('data-prep-reset')) {
      questions.forEach((item) => clearQuestion(item));
      sync();
      optionsOf(questions[0])[0].focus();
    }
  });

  window.addEventListener('pagehide', () => {
    if (!playing) return;
    playing.button.removeAttribute('data-playing');
    playing = null;
    window.speechSynthesis?.cancel();
  });

  showLevel(levelButtons[0].dataset.prepLevel);
  root.querySelector('[data-prep-levels]').hidden = false;
  root.querySelector('[data-prep-level-panels]').dataset.live = '';
})();
