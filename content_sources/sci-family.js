/* 亲子猜想只保留在本轮卡片上，不设分数，不自动标记已掌握。 */
'use strict';
(() => {
  const data = window.SciFamilyData;
  if (!data) return;
  const {rounds} = data;

  function choicesText(round, picks) {
    const choices = picks.map((i, role) => `${role ? '家长' : '孩子'}选了「${round.options[i]}」`);
    return choices.length ? choices.join('，') + '。' : '';
  }
  function result(round, picks) {
    return choicesText(round,picks) + `参考选择是「${round.options[round.answer]}」。${round.why}`;
  }

  function roundHTML(id) {
    const r = rounds[id];
    if (!r) return '';
    return `<section class="sf-round" data-round="${id}" aria-label="一起猜">
      <p class="sf-question"><b>一起猜</b> ${r.ask}</p>
      <div class="sf-turn">
        <span data-role-prompt role="status">孩子先选</span>
        ${r.options.map((s,i)=>`<button type="button" data-pick="${i}">${s}</button>`).join('')}
        <button type="button" class="sf-link" data-reveal>直接看理由</button>
      </div>
      <div class="sf-outcome" tabindex="-1" role="status" hidden></div>
      <button type="button" class="sf-link" data-check hidden>验证后看理由</button>
      <button type="button" class="sf-link" data-retry hidden>再猜一次</button>
    </section>`;
  }

  function teaching(id) {
    if (!rounds[id]) return '';
    return `<details class="sf-more sf-teach"><summary>换你当老师</summary><p>${rounds[id].teach}</p></details>`;
  }

  function bindRound(root) {
    const r = rounds[root.dataset.round];
    const turn = root.querySelector('.sf-turn');
    const prompt = root.querySelector('[data-role-prompt]');
    const outcome = root.querySelector('.sf-outcome');
    const check = root.querySelector('[data-check]');
    const retry = root.querySelector('[data-retry]');
    const first = root.querySelector('[data-pick]');
    const picks = [];
    root.addEventListener('click', event => {
      const b = event.target.closest('button');
      if (!b) return;
      if (b === retry) {
        picks.length = 0;
        outcome.hidden = retry.hidden = check.hidden = true;
        outcome.textContent = '';
        prompt.textContent = '孩子先选';
        turn.hidden = false;
        first.focus({preventScroll:true});
        return;
      }
      if (turn.hidden && b !== check) return;
      if (b.hasAttribute('data-pick')) {
        picks.push(Number(b.dataset.pick));
        if (picks.length === 1) {
          // 两个选项都不留下高亮或焦点，家长可以独立猜。
          prompt.textContent = '已记下，换家长选';
          prompt.tabIndex = -1;
          prompt.focus({preventScroll:true});
          return;
        }
      }
      turn.hidden = true;
      outcome.hidden = retry.hidden = false;
      check.hidden = picks.length !== 2 || b === check;
      outcome.textContent = check.hidden ? result(r,picks) :
        choicesText(r,picks) + (picks[0] === picks[1] ? '想法一样！能找到证据吗？' : '想法不同！各说一条理由，再看图验证。');
      outcome.focus({preventScroll:true});
    });
  }

  function focusButton() {
    return '<button type="button" class="sf-focus" data-focus-lesson aria-pressed="false">只看这课</button>';
  }
  function setFocus(box, card, scroll) {
    const previous = box.querySelector('.sf-current');
    box.classList.toggle('sf-focused', Boolean(card));
    for (const target of [previous,card]) {
      if (!target) continue;
      const active = target === card;
      target.classList.toggle('sf-current', active);
      const b = target.querySelector('[data-focus-lesson]');
      b.setAttribute('aria-pressed', String(active));
      b.textContent = active ? '退出单课' : '只看这课';
    }
    const target = card || previous;
    if (scroll && target) {
      target.querySelector('[data-focus-lesson]').focus({preventScroll:true});
      target.scrollIntoView({block:'start'});
    }
  }
  function enableZoom(svg) {
    const viewport = document.createElement('div');
    viewport.className = 'sf-viewport';
    const button = document.createElement('button');
    button.type = 'button';
    button.className = 'sf-link sf-zoom';
    button.textContent = '放大图示';
    button.setAttribute('aria-pressed', 'false');
    svg.before(button,viewport);
    viewport.appendChild(svg);
    button.addEventListener('click', () => {
      const zoomed = viewport.classList.toggle('sf-zoomed');
      button.setAttribute('aria-pressed', String(zoomed));
      button.textContent = zoomed ? '恢复全图' : '放大图示';
      if (zoomed) {
        viewport.tabIndex = 0;
        viewport.setAttribute('role', 'region');
        viewport.setAttribute('aria-label', '已放大，可左右滑动或用方向键查看图示');
        viewport.scrollLeft = 0;
      } else {
        viewport.removeAttribute('tabindex');
        viewport.removeAttribute('role');
        viewport.removeAttribute('aria-label');
      }
    });
  }

  function mount(box) {
    // 仅包裹直接放在图框内的静态图，动态实验保留各自的画布和控件。
    box.querySelectorAll('.kcard > .fig > svg.fig-svg').forEach(enableZoom);
    box.querySelectorAll('[data-round]').forEach(bindRound);
    box.querySelectorAll('[data-focus-lesson]').forEach(b => {
      b.addEventListener('click', () => {
        const card = b.closest('.kcard');
        setFocus(box, card.classList.contains('sf-current') ? null : card, true);
      });
    });
  }
  function dispose() {
    document.getElementById('cards')?.classList.remove('sf-focused');
  }
  document.addEventListener('keydown', event => {
    const box = document.querySelector('#cards.sf-focused');
    if (box && event.key === 'Escape' && !event.defaultPrevented) setFocus(box,null,true);
  });
  function follow(card) {
    const box = card.closest('#cards.sf-focused');
    if (box) setFocus(box,card,false);
  }

  // 打印前展开讲解、例题和换位任务。关闭打印预览时恢复孩子的阅读位置。
  let opened = [];
  window.addEventListener('beforeprint', () => {
    if (opened.length) return;
    opened = [...document.querySelectorAll('#cards .sf-more:not([open])')];
    opened.forEach(d => { d.open = true; });
  });
  window.addEventListener('afterprint', () => {
    opened.forEach(d => { d.open = false; });
    opened = [];
  });

  function search(id) {
    const r = rounds[id];
    const s = data.scenes[id];
    const design = window.SciDesignData?.[id];
    const field = typeof SCI_FIELD !== 'undefined' && SCI_FIELD[id];
    const animals = id === 'su6-3' && typeof SCI !== 'undefined' ? SCI.animalGroups?.flatMap(g=>g.cards.flat()).join(' ') : '';
    const extras = {'su4-1':'小孔成像 孔心 物距 屏距 太阳高度角', 'su4-5':'听音挑战 试听 两音听辨', 'su7-4':'天气日记'};
    return [animals,extras[id],data.hints[id],design?.title,design?.prompt,field?.title,field?.task,r?.ask,...(r?.options || []),r?.why,r?.teach,s?.title,s?.prompt,...(s?.labels||[]),...(s?.notes||[])].join(' ');
  }
  window.SciFamily = {roundHTML, teaching, focusButton, follow, mount, dispose, search};
})();
