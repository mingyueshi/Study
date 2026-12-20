'use strict';

(() => {
  const root = document.querySelector('#search');
  if (!root) return;
  const scenes = [...root.querySelectorAll('[data-search-scene]')];
  const panels = [...root.querySelectorAll('[data-search-panel]')];
  const stop = () => root.dispatchEvent(new CustomEvent('sp:stop', {bubbles: true}));

  function select(index) {
    stop();
    scenes.forEach((button, i) => button.setAttribute('aria-pressed', String(i === index)));
    panels.forEach((panel, i) => { panel.hidden = i !== index; });
  }

  panels.forEach((panel, index) => {
    const get = selector => panel.querySelector(selector);
    const tasks = [...panel.querySelectorAll('[data-search-task]')];
    const picks = [...panel.querySelectorAll('[data-search-pick]')];
    const answers = [...panel.querySelectorAll('[data-search-answer]')];
    const hint = get('[data-search-hint]');
    const count = get('[data-search-count]');
    const undo = get('[data-search-undo]');
    const clear = get('[data-search-clear]');
    const drafts = new Map();
    let task;
    let draft;

    function render() {
      stop();
      hint.textContent = get('[data-sp-audio]').textContent = '';
      hint.removeAttribute('data-wrong');
      get('[data-search-words]').textContent = draft.map(block => block.textContent).join(' ') || '_____';
      picks.forEach(block => block.setAttribute('aria-pressed', String(draft.includes(block))));
      undo.disabled = clear.disabled = draft.length === 0;
    }

    function choose(button) {
      task = button;
      draft = drafts.get(task);
      tasks.forEach(item => item.setAttribute('aria-pressed', String(item === task)));
      get('[data-search-prompt]').textContent = task.dataset.zh;
      render();
    }

    function reset() {
      tasks.forEach(button => {
        drafts.set(button, []);
        button.removeAttribute('data-done');
      });
      answers.forEach(answer => { answer.hidden = true; });
      scenes[index].removeAttribute('data-done');
      count.textContent = '0';
      choose(tasks[0]);
    }

    function explain(parts) {
      const other = tasks.find(button => button.dataset.searchParts === parts);
      if (other) return '这句也说得通，意思是“' + other.dataset.zh + '”这次试试“' + task.textContent + '”。';
      if (parts.startsWith('for place')) return '把范围放在 for 后面，就变成要找这个地方或容器了。搜过的地方可以直接接在 searched 后面。';
      if (task.dataset.searchTask === 'place') return '这里只说翻查的范围。把地点或容器直接接在 searched 后面就够了。';
      if (parts.startsWith('target')) return '把物品直接接在 searched 后面，意思就成了检查这件物品。要说寻找它，前面需要哪个词？';
      if (task.dataset.searchTask === 'target') return '这里只说要找的东西。用 for 引出目标，不用说在哪里找。';
      if (parts === 'place target') return '已经说清搜哪里了。在要找的东西前面加上 for，再读一遍。';
      if (parts.endsWith('for')) return 'for 后面还缺一个目标。看看标着“找什么”的照片。';
      return '把搜查范围接在 searched 后面，把要找的东西接在 for 后面。';
    }

    tasks.forEach(button => button.addEventListener('click', () => choose(button)));
    picks.forEach(block => block.addEventListener('click', () => {
      const position = draft.indexOf(block);
      if (position < 0) draft.push(block);
      else draft.splice(position, 1);
      render();
    }));
    undo.addEventListener('click', () => {
      const block = draft.pop();
      render();
      if (undo.disabled) block.focus();
    });
    clear.addEventListener('click', () => {
      draft.length = 0;
      render();
      picks[0].focus();
    });
    get('[data-search-check]').addEventListener('click', () => {
      render();
      if (!draft.length) {
        hint.textContent = '先选词块，再核对句子。';
        return;
      }
      const parts = draft.map(block => block.dataset.searchPick).join(' ');
      if (parts !== task.dataset.searchParts) {
        hint.setAttribute('data-wrong', '');
        hint.textContent = explain(parts);
        return;
      }
      task.setAttribute('data-done', '');
      const answer = answers[tasks.indexOf(task)];
      answer.hidden = false;
      const done = answers.filter(item => !item.hidden).length;
      count.textContent = done;
      scenes[index].toggleAttribute('data-done', done === answers.length);
      hint.textContent = done === answers.length ? '三句都说对了！对照着读一读，哪两句有 for？' : '说对了！再选上方的另一个任务。';
      const sentence = answer.querySelector('[data-sp-say]');
      sentence.focus();
      sentence.click();
    });
    get('[data-search-reset]').addEventListener('click', () => {
      reset();
      tasks[0].focus();
    });
    scenes[index].addEventListener('click', () => select(index));
    reset();
    get('[data-search-game]').hidden = false;
  });

  function followHash() {
    const index = panels.findIndex(panel => '#' + panel.id === location.hash);
    if (index < 0) return;
    select(index);
    panels[index].scrollIntoView({block: 'start'});
  }

  root.querySelector('[data-search-intro]').hidden = false;
  root.querySelector('[data-search-scenes]').hidden = false;
  select(0);
  followHash();
  window.addEventListener('hashchange', followHash);
})();
