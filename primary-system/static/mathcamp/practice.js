(() => {
  const root = document.querySelector('[data-practice]');
  if (!root) return;

  const cards = [...root.querySelectorAll('[data-question]')];
  const answers = Array(cards.length).fill(null);
  const back = root.querySelector('[data-back]');
  const forward = root.querySelector('[data-forward]');
  const revisit = root.querySelector('[data-revisit]');
  let position = 0;

  function update() {
    const correct = answers.filter(state => state === true).length;
    root.querySelector('[data-score]').textContent = '已答对 ' + correct + ' / ' + cards.length;
    root.querySelector('[data-finish]').hidden = correct !== cards.length;
    revisit.hidden = !answers.includes(false);
  }

  function show(index, focus) {
    cards[position].hidden = true;
    position = index;
    cards[index].hidden = false;
    root.querySelector('[data-position]').textContent = '第 ' + (index + 1) + ' 题 / 共 ' + cards.length + ' 题';
    back.disabled = index === 0;
    forward.disabled = index === cards.length - 1;
    if (focus) cards[index].querySelector('h2').focus();
  }

  for (const [index, card] of cards.entries()) {
    card.hidden = true;
    const form = card.querySelector('form');
    const feedback = card.querySelector('[data-feedback]');
    form.addEventListener('input', () => {
      if (answers[index] === true) answers[index] = null;
      feedback.textContent = '';
      update();
    });
    form.addEventListener('submit', event => {
      event.preventDefault();
      const raw = new FormData(form).get('answer');
      const entry = (raw || '').normalize('NFKC').trim();
      if (!/^(?:\d+(?:\.\d*)?|\.\d+)$/.test(entry)) {
        feedback.setAttribute('data-error', '');
        feedback.textContent = form.querySelector('fieldset') ? '请先选一个答案。' : '请填写一个数，如 20 或 2.5。';
        return;
      }
      const canonical = number => number.replace(/^0+(?=\d)/, '').replace(/^\./, '0.')
        .replace(/(\.\d*?)0+$/, '$1').replace(/\.$/, '');
      const correct = canonical(entry) === canonical(card.dataset.correct);
      answers[index] = correct;
      feedback.toggleAttribute('data-error', !correct);
      feedback.textContent = correct ? '答对了！可以对照下方的解题过程。' : '再试一次。需要时可以展开提示，核对第一步。';
      if (correct) card.querySelector('[data-solution]').open = true;
      update();
    });
  }

  root.querySelectorAll('[data-enhanced]').forEach(element => { element.hidden = false; });
  back.addEventListener('click', () => show(position - 1, true));
  forward.addEventListener('click', () => show(position + 1, true));
  revisit.addEventListener('click', () => show(answers.indexOf(false), true));
  update();
  show(0, false);
})();
