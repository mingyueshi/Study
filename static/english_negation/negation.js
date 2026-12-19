/* don't、didn't、not、no 都是「不」：点读例句，按句子切换小安的四种状态，并在页面内核对选一选。 */
'use strict';

(() => {
  const root = document.querySelector('[data-neg]');
  if (!root) return;

  /* 点读：朗读中的按钮高亮，失败时在所在一节提示。 */
  const UNAVAILABLE = '暂时无法点读，请检查设备是否有可用的英语语音。';
  let playing;
  function say(button) {
    const feedback = button.closest('.neg-section')?.querySelector('[data-neg-audio]');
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
    window.SpeechKit.speak(button.dataset.negSay, {
      lang: 'en-US', rate: .85,
      onend: () => finish(),
      onerror: ({error}) => finish(['canceled', 'interrupted'].includes(error) ? '' : UNAVAILABLE),
    });
  }

  /* 四种状态：场景里四组图形各对应一句，只显示当前的一组；图的说明跟着当前这句。 */
  const scene = root.querySelector('[data-neg-scene]');
  const sceneLabel = scene.querySelector('title');
  const spots = [...root.querySelectorAll('[data-neg-spot]')];
  const states = [...root.querySelectorAll('[data-neg-view]')];
  function showView(view) {
    const current = spots.find((button) => button.dataset.negSpot === view);
    if (!current) return;
    states.forEach((state) => state.classList.toggle('is-on', state.dataset.negView === view));
    sceneLabel.textContent = current.dataset.negCaption;
    spots.forEach((button) => button.setAttribute('aria-pressed', String(button === current)));
  }

  /* 选一选：选错可以把这个选项划掉再选，选对后揭晓完整句子和原因；全部在页面内完成。 */
  const quiz = root.querySelector('[data-neg-quiz]');
  const questions = [...quiz.querySelectorAll('[data-neg-question]')];
  const progress = quiz.querySelector('[data-neg-progress]');
  const reset = quiz.querySelector('[data-neg-reset]');
  const optionsOf = (question) => [...question.querySelectorAll('[data-neg-option]')];
  function sync() {
    const count = questions.filter((question) => question.dataset.result === 'correct').length;
    progress.firstElementChild.textContent = count;
    progress.hidden = count === 0;
    reset.hidden = count === 0;
    return count;
  }
  function clearQuestion(question, focus) {
    delete question.dataset.result;
    const blank = question.querySelector('[data-neg-blank]');
    blank.firstElementChild.textContent = '空位';
    blank.lastElementChild.textContent = '___';
    question.querySelector('[data-neg-feedback]').textContent = '';
    question.querySelector('[data-neg-answer]').hidden = true;
    const options = optionsOf(question);
    options.forEach((option) => {
      option.setAttribute('aria-pressed', 'false');
      option.removeAttribute('aria-disabled');
      delete option.dataset.wrong;
    });
    if (focus) options[0].focus();
  }
  function answer(question, option) {
    const picked = option.dataset.negOption;
    const feedback = question.querySelector('[data-neg-feedback]');
    if (picked !== question.dataset.answer) {
      option.dataset.wrong = '';
      option.setAttribute('aria-disabled', 'true');
      feedback.textContent = '不对，再选一次。可以回看上面的卡片。';
      return;
    }
    question.dataset.result = 'correct';
    optionsOf(question).forEach((item) => item.setAttribute('aria-disabled', 'true'));
    option.setAttribute('aria-pressed', 'true');
    const blank = question.querySelector('[data-neg-blank]');
    blank.firstElementChild.textContent = picked;
    blank.lastElementChild.textContent = picked;
    question.querySelector('[data-neg-answer]').hidden = false;
    feedback.textContent = sync() === questions.length ? `答对了！${questions.length} 道全部完成。` : '答对了！';
    if (questions.every((item) => item.dataset.result === 'correct')) {
      try { window.StudyEffects?.celebrate({key: 'negation-quiz', target: quiz}); } catch (error) { /* 可选反馈 */ }
    }
  }

  root.addEventListener('click', (event) => {
    const button = event.target.closest('button');
    if (button && button.hasAttribute('data-neg-say')) say(button);
    if (button && button.hasAttribute('data-neg-spot')) showView(button.dataset.negSpot);
    if (!button) return;
    const question = button.closest('[data-neg-question]');
    if (question && button.hasAttribute('data-neg-retry')) {
      clearQuestion(question, true);
      sync();
    } else if (question && button.hasAttribute('data-neg-option')) {
      if (question.dataset.result !== 'correct' && !button.hasAttribute('aria-disabled')) answer(question, button);
    } else if (button.hasAttribute('data-neg-reset')) {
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

  showView('not');
})();
