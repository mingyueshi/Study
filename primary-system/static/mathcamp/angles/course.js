(() => {
  for (const lab of document.querySelectorAll('[data-lab]')) {
    const join = lab.querySelector('[data-join]');
    const status = lab.querySelector('.ta-join-result');
    const tabs = [...lab.querySelectorAll('[data-model]')];
    const models = [...lab.querySelectorAll('.ta-model')];
    function setJoined(joined) {
      lab.classList.toggle('is-joined', joined);
      join.setAttribute('aria-pressed', String(joined));
      join.textContent = joined ? '放回三角形' : '把三个角拼起来';
      status.textContent = joined ? '三个内角正好拼成 180°。' : '';
    }
    join.addEventListener('click', () => setJoined(!lab.classList.contains('is-joined')));
    tabs.forEach((button, index) => {
      button.addEventListener('click', () => {
        if (button.getAttribute('aria-pressed') === 'true') return;
        setJoined(false);
        tabs.forEach((other, i) => {
          other.setAttribute('aria-pressed', String(i === index));
          models[i].hidden = i !== index;
        });
      });
    });
    if (tabs.length) lab.querySelector('.ta-model-buttons').hidden = false;
    join.hidden = false;
    setJoined(false);
  }

  for (const panel of document.querySelectorAll('[data-walk]')) {
    const steps = [...panel.querySelectorAll('.ta-steps li')];
    const marks = [...panel.querySelectorAll('[data-reveal]')];
    const status = panel.querySelector('.ta-walk-status');
    const next = panel.querySelector('[data-next]');
    const prev = panel.querySelector('[data-prev]');
    let stage = 0;
    function show(n) {
      stage = n;
      status.replaceChildren();
      for (const mark of marks) {
        const at = Number(mark.dataset.reveal);
        mark.classList.toggle('is-shown', at > 0 && at <= n);
        mark.classList.toggle('is-current', at > 0 && at === n);
      }
      const focus = n > 0 ? steps[n-1].dataset.focus.split(' ') : [];
      for (const part of panel.querySelectorAll('[data-key]')) {
        part.classList.toggle('ta-focus', focus.includes(part.dataset.key));
      }
      if (n > 0) {
        const counter = document.createElement('small');
        counter.textContent = '第 ' + n + ' 步 / 共 ' + steps.length + ' 步';
        status.append(counter, ...[...steps[n - 1].children].map(child => child.cloneNode(true)));
      }
      prev.disabled = n === 0;
      next.textContent = n === 0 ? '看第一步' : n === steps.length ? '再看一遍' : '下一步';
    }
    prev.addEventListener('click', () => show(stage - 1));
    next.addEventListener('click', () => show((stage + 1) % (steps.length + 1)));
    panel.querySelector('.ta-controls').hidden = false;
  }
})();
