(() => {
  for (const demo of document.querySelectorAll('[data-pair]')) {
    const buttons = [...demo.querySelectorAll('[data-addend]')];
    const result = demo.querySelector('[data-pair-result]');
    const start = Number(demo.dataset.start);
    const target = Number(demo.dataset.target);
    for (const button of buttons) {
      button.addEventListener('click', () => {
        for (const option of buttons) option.setAttribute('aria-pressed', String(option === button));
        const picked = Number(button.dataset.addend);
        const sum = start + picked;
        const equation = start + ' + ' + picked + ' = ' + sum + '。';
        if (sum === target) {
          const [a, b] = buttons.filter(other => other !== button).map(other => Number(other.dataset.addend));
          result.textContent = equation + '另一对是 ' + a + ' + ' + b + ' = ' + (a + b) + '。';
        } else {
          result.textContent = equation + (sum < target ? '还差 ' : '多了 ') + Math.abs(target - sum) + '，换个伙伴试试。';
        }
      });
    }
    demo.hidden = false;
  }
})();
