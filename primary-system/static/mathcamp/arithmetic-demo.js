/* Move matching terms from their previous positions; totals originate between their partners. */
(() => {
  function positions(formula) {
    return [...formula.querySelectorAll('[data-ink]')].map(term => {
      const box = term.getBoundingClientRect();
      return {
        term, group: term.dataset.ink, value: term.textContent.replace(/^[+−]\s*/, ''),
        x: box.left + box.width / 2, y: box.top + box.height / 2,
      };
    });
  }

  function animateTerms(previous, formula) {
    const next = positions(formula);
    if (!next.length) {
      formula.dataset.resolve = '';
      return;
    }
    // Read every resting position before applying any transform.
    for (const item of next) {
      const group = previous.filter(old => old.group === item.group);
      const match = group.find(old => old.value === item.value);
      const sources = match ? [match] : group;
      if (!sources.length) {
        item.term.dataset.resolve = '';
        continue;
      }
      const x = sources.reduce((sum, old) => sum + old.x, 0) / sources.length;
      const y = sources.reduce((sum, old) => sum + old.y, 0) / sources.length;
      item.term.style.setProperty('--ac-dx', (x - item.x) + 'px');
      item.term.style.setProperty('--ac-dy', (y - item.y) + 'px');
      item.term.dataset.travel = '';
    }
  }

  for (const demo of document.querySelectorAll('[data-demo]')) {
    const frames = [...demo.querySelectorAll('.ac-steps li')];
    const stage = demo.querySelector('.ac-stage-math');
    const caption = demo.querySelector('.ac-stage-caption');
    const count = demo.querySelector('[data-demo-count]');
    const back = demo.querySelector('[data-demo-back]');
    const next = demo.querySelector('[data-demo-next]');
    let index = 0;

    function show(target) {
      const motion = window.StudyEffects?.motion === 'full';
      const previous = motion ? positions(stage) : [];
      index = target;
      const frame = frames[index];
      const formula = frame.querySelector('.ac-formula').cloneNode(true);
      stage.replaceChildren(formula);
      caption.textContent = frame.querySelector('.ac-frame-caption').textContent;
      count.textContent = '第 ' + (index + 1) + ' / ' + frames.length + ' 步';
      back.disabled = index === 0;
      next.textContent = index + 1 === frames.length ? '再看一遍' : '下一步';
      if (motion) animateTerms(previous, formula);
    }

    back.addEventListener('click', () => show(index - 1));
    next.addEventListener('click', () => show((index + 1) % frames.length));
    count.hidden = false;
    demo.querySelector('.ac-demo-controls').hidden = false;
  }
})();
