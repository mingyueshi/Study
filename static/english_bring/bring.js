/* 路线始终朝同一边。每个说话人各自保留已尝试的答案。 */
'use strict';

(() => {
  const root = document.getElementById('trips');
  if (!root) return;
  const stop = () => root.dispatchEvent(new CustomEvent('sp:stop', {bubbles: true}));

  function exercise({gap, answer, hint, retry, choices, correct, solved}) {
    function reset() {
      stop();
      gap.hidden = false;
      answer.hidden = hint.hidden = true;
      choices.forEach(button => button.removeAttribute('data-wrong'));
      gap.closest('[data-sp-unit]').querySelector('[data-sp-audio]').textContent = '';
    }
    reset();
    answer.querySelector('.sp-switch').hidden = false;
    retry.addEventListener('click', () => {
      reset();
      choices[0].focus();
    });
    choices.forEach(button => button.addEventListener('click', () => {
      stop();
      if (button.textContent.trim() !== correct) {
        button.setAttribute('data-wrong', '');
        hint.hidden = false;
        return;
      }
      gap.hidden = true;
      answer.hidden = false;
      const sentence = answer.querySelector('[data-sp-say]');
      sentence.focus();
      sentence.click();
      solved?.();
    }));
  }

  const select = [...root.querySelectorAll('[data-trip-select]')];
  const trips = [...root.querySelectorAll('[data-trip]')];
  function showTrip(index) {
    stop();
    select.forEach((button, i) => button.setAttribute('aria-pressed', String(i === index)));
    trips.forEach((trip, i) => { trip.hidden = i !== index; });
  }
  trips.forEach((trip, index) => {
    const buttons = [...trip.querySelectorAll('[data-trip-side]')];
    const tasks = [...trip.querySelectorAll('[data-trip-task]')];
    const cargo = trip.querySelector('.trip-cargo');
    function changeSide(side) {
      stop();
      buttons.forEach((button, i) => button.setAttribute('aria-pressed', String(i === side)));
      tasks.forEach((task, i) => { task.hidden = i !== side; });
    }
    select[index].addEventListener('click', () => showTrip(index));
    tasks.forEach((task, side) => {
      const answer = task.querySelector('[data-trip-answer]');
      buttons[side].hidden = false;
      buttons[side].addEventListener('click', () => changeSide(side));
      task.querySelector('[data-trip-change]').addEventListener('click', () => {
        changeSide(1 - side);
        buttons[1 - side].focus();
      });
      exercise({
        gap: task.querySelector('[data-trip-gap]'), answer,
        choices: [...task.querySelectorAll('[data-trip-pick]')],
        correct: answer.dataset.tripAnswer,
        hint: task.querySelector('[data-trip-hint]'), retry: task.querySelector('[data-trip-again]'),
        solved() {
          if (!cargo.animate || matchMedia('(prefers-reduced-motion: reduce)').matches) return;
          const dx = cargo.parentElement.clientWidth * .32;
          cargo.animate([{transform: 'translateX(-' + dx + 'px)'}, {transform: 'translateX(' + dx + 'px)'}],
            {duration: 750, easing: 'ease-in-out'});
        },
      });
    });
    changeSide(0);
  });
  showTrip(0);
  root.querySelector('[data-trips]').hidden = false;

  const reading = document.getElementById('reading');
  const reply = reading.querySelector('[data-snow-answer]');
  exercise({
    gap: reading.querySelector('[data-snow-try]'), answer: reply,
    choices: [...reading.querySelectorAll('[data-snow-pick]')],
    correct: reply.querySelector('strong').textContent,
    hint: reading.querySelector('[data-snow-hint]'), retry: reading.querySelector('[data-snow-retry]'),
  });
})();
