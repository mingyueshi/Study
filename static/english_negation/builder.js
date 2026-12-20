/* 给肯定句换人称、时间或谓语，再猜相同情境下的否定句。 */
'use strict';

(() => {
  const root = document.querySelector('.neg-builder');
  if (!root) return;
  const find = selector => root.querySelector(selector);
  const {frames, labels, rules} = JSON.parse(find('#neg-builder-data').textContent);
  const controls = find('[data-build-controls]');
  const yes = find('[data-build-yes]');
  const no = find('[data-build-no]');
  const blank = find('[data-build-blank]');
  const choices = find('[data-build-choices]');
  const feedback = find('[data-build-feedback]');
  const retry = find('[data-build-retry]');
  const selected = name => find('input[name="neg-' + name + '"]:checked').value;

  function stop() {
    root.dispatchEvent(new CustomEvent('neg:stop', {bubbles: true}));
    find('[data-neg-audio]').textContent = '';
  }

  function sentence(holder, example) {
    const button = holder.querySelector('button');
    button.dataset.negSay = example.en;
    button.setAttribute('aria-label', '朗读 ' + example.en + ' ' + example.zh);
    const word = document.createElement('strong');
    word.textContent = example.word;
    button.querySelector('[lang="en"]').replaceChildren(example.before, word, example.after);
    button.querySelector('.neg-zh').textContent = example.zh;
  }

  function predict() {
    stop();
    const mode = selected('mode');
    // 讨论能力时不引入 could，回到打球或在球场时仍保留之前的时间。
    const ability = mode === 'can';
    const time = ability ? 'present' : selected('time');
    find('[data-build-time]').hidden = ability;
    find('[data-build-ability]').hidden = !ability;
    if (!ability) {
      for (const input of controls.querySelectorAll('[name="neg-time"]')) {
        input.nextElementSibling.textContent = labels[mode][input.value];
      }
    }
    const pair = frames[mode][time][selected('person')];
    const rule = rules[pair.yes.word];
    const family = mode === 'play' ? (time === 'past' ? 'didnt' : 'dont') : 'not';
    no.className = 'neg-' + family;
    sentence(yes, pair.yes);
    sentence(no, pair.no);
    find('[data-build-before]').textContent = pair.no.before;
    find('[data-build-after]').textContent = pair.no.after;
    blank.querySelector('.neg-zh').textContent = pair.no.zh;
    blank.hidden = choices.hidden = false;
    no.hidden = retry.hidden = true;
    feedback.textContent = '';

    const words = Object.keys(rule.hints);
    words.splice(Math.floor(Math.random() * 3), 0, pair.no.word);
    choices.replaceChildren(...words.map(word => {
      const option = document.createElement('button');
      option.type = 'button';
      option.lang = 'en';
      option.dataset.buildChoice = option.textContent = word;
      option.addEventListener('click', () => {
        if (option.hasAttribute('aria-disabled')) return;
        stop();
        if (word === pair.no.word) {
          blank.hidden = choices.hidden = true;
          no.hidden = retry.hidden = false;
          feedback.textContent = '答对了！' + rule.why;
          no.querySelector('button').focus({preventScroll: true});
        } else {
          option.setAttribute('aria-disabled', 'true');
          feedback.textContent = rule.hints[word];
        }
        feedback.scrollIntoView({block: 'nearest'});
      });
      return option;
    }));
  }

  controls.addEventListener('change', predict);
  retry.addEventListener('click', () => {
    predict();
    choices.firstElementChild.focus();
  });
  predict();
  controls.hidden = false;
})();
