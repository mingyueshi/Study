/* look、see、watch 都是「看」：点读例句，按句子切换三道目光，并在页面内核对选一选。 */
'use strict';

(() => {
  const root = document.querySelector('[data-lk]');
  if (!root) return;

  /* 点读：朗读中的按钮高亮，失败时在所在一节提示。 */
  const UNAVAILABLE = '暂时无法点读，请检查设备是否有可用的英语语音。';
  let playing;
  function say(button) {
    const feedback = button.closest('.lk-section')?.querySelector('[data-lk-audio]');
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
    window.SpeechKit.speak(button.dataset.lkSay, {
      lang: 'en-US', rate: .85,
      onend: () => finish(),
      onerror: ({error}) => finish(['canceled', 'interrupted'].includes(error) ? '' : UNAVAILABLE),
    });
  }

  /* 三道目光：场景里三组图形各对应一句，只显示当前的一组；图的说明跟着当前这句。 */
  const scene = root.querySelector('[data-lk-scene]');
  const sceneLabel = scene.querySelector('title');
  const spots = [...root.querySelectorAll('[data-lk-spot]')];
  const sights = [...root.querySelectorAll('[data-lk-view]')];
  function showView(view) {
    const current = spots.find((button) => button.dataset.lkSpot === view);
    if (!current) return;
    sights.forEach((sight) => sight.classList.toggle('is-on', sight.dataset.lkView === view));
    sceneLabel.textContent = current.dataset.lkCaption;
    spots.forEach((button) => button.setAttribute('aria-pressed', String(button === current)));
  }

  /* 选一选：选错可以把这个选项划掉再选，选对后揭晓完整句子和原因；全部在页面内完成。 */
  const quiz = root.querySelector('[data-lk-quiz]');
  const questions = [...quiz.querySelectorAll('[data-lk-question]')];
  const progress = quiz.querySelector('[data-lk-progress]');
  const reset = quiz.querySelector('[data-lk-reset]');
  const optionsOf = (question) => [...question.querySelectorAll('[data-lk-option]')];
  function sync() {
    const count = questions.filter((question) => question.dataset.result === 'correct').length;
    progress.firstElementChild.textContent = count;
    progress.hidden = count === 0;
    reset.hidden = count === 0;
    return count;
  }
  function clearQuestion(question, focus) {
    delete question.dataset.result;
    const blank = question.querySelector('[data-lk-blank]');
    blank.firstElementChild.textContent = '空位';
    blank.lastElementChild.textContent = '___';
    question.querySelector('[data-lk-feedback]').textContent = '';
    question.querySelector('[data-lk-answer]').hidden = true;
    const options = optionsOf(question);
    options.forEach((option) => {
      option.setAttribute('aria-pressed', 'false');
      option.removeAttribute('aria-disabled');
      delete option.dataset.wrong;
    });
    if (focus) options[0].focus();
  }
  function answer(question, option) {
    const picked = option.dataset.lkOption;
    const feedback = question.querySelector('[data-lk-feedback]');
    if (picked !== question.dataset.answer) {
      option.dataset.wrong = '';
      option.setAttribute('aria-disabled', 'true');
      feedback.textContent = '不对，再选一次。可以回看上面的卡片。';
      return;
    }
    question.dataset.result = 'correct';
    optionsOf(question).forEach((item) => item.setAttribute('aria-disabled', 'true'));
    option.setAttribute('aria-pressed', 'true');
    const blank = question.querySelector('[data-lk-blank]');
    blank.firstElementChild.textContent = picked;
    blank.lastElementChild.textContent = picked;
    question.querySelector('[data-lk-answer]').hidden = false;
    feedback.textContent = sync() === questions.length ? `答对了！${questions.length} 道全部完成。` : '答对了！';
    if (questions.every((item) => item.dataset.result === 'correct')) {
      try { window.StudyEffects?.celebrate({key: 'looking-quiz', target: quiz}); } catch (error) { /* 可选反馈 */ }
    }
  }

  root.addEventListener('click', (event) => {
    const button = event.target.closest('button');
    if (button && button.hasAttribute('data-lk-say')) say(button);
    if (button && button.hasAttribute('data-lk-spot')) showView(button.dataset.lkSpot);
    if (!button) return;
    const question = button.closest('[data-lk-question]');
    if (question && button.hasAttribute('data-lk-retry')) {
      clearQuestion(question, true);
      sync();
    } else if (question && button.hasAttribute('data-lk-option')) {
      if (question.dataset.result !== 'correct' && !button.hasAttribute('aria-disabled')) answer(question, button);
    } else if (button.hasAttribute('data-lk-reset')) {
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

  showView('look');
})();
