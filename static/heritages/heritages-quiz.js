/* 猜遗产竞猜：页面从深读卡题池确定性抽题，四选一判分即时展示；
   每题上报一次由服务端按题池复核后落学习记录（对错都记），失败不打扰练习。
   键盘：数字 1~4 作答。 */
'use strict';

(() => {
  const root = document.querySelector('[data-heritage-quiz]');
  const dataNode = document.getElementById('heritage-quiz-data');
  if (!root || !dataNode) return;
  let pool;
  try {
    pool = JSON.parse(dataNode.textContent);
    if (!Array.isArray(pool) || !pool.length) throw new Error('empty');
  } catch (error) {
    return;
  }
  const KIND_LABELS = {culture: '文化遗产', nature: '自然遗产', mixed: '双重遗产'};
  const stage = root.querySelector('[data-quiz-stage]');
  const emojiNode = root.querySelector('[data-quiz-emoji]');
  const clueNode = root.querySelector('[data-quiz-clue]');
  const optionsNode = root.querySelector('[data-quiz-options]');
  const feedback = root.querySelector('[data-quiz-feedback]');
  const detailLink = root.querySelector('[data-quiz-detail]');
  const askedNode = root.querySelector('[data-quiz-asked]');
  const correctNode = root.querySelector('[data-quiz-correct]');
  const STORE_KEY = 'heritages_stats_v1';
  const csrf = () => decodeURIComponent((document.cookie.match(/(?:^|;\s*)primary_csrftoken=([^;]*)/) || [])[1] || '');
  let stats = {
    asked: Number(root.dataset.asked) || 0,
    correct: Number(root.dataset.correct) || 0,
  };
  let answered = false;

  const shuffle = list => {
    const items = [...list];
    for (let i = items.length - 1; i > 0; i--) {
      const j = Math.floor(Math.random() * (i + 1));
      [items[i], items[j]] = [items[j], items[i]];
    }
    return items;
  };
  const optionSet = site => {
    /* 干扰项优先同类型，其次同国家/地区，最后任意补足。 */
    const sameKind = pool.filter(item => item.id !== site.id && item.kind === site.kind);
    const sameCountry = pool.filter(item => item.id !== site.id && item.kind !== site.kind && item.country === site.country);
    const others = pool.filter(item => item.id !== site.id && item.kind !== site.kind && item.country !== site.country);
    const picked = shuffle(sameKind).slice(0, 3);
    for (const group of [sameCountry, others]) {
      for (const item of shuffle(group)) {
        if (picked.length >= 3) break;
        if (!picked.includes(item)) picked.push(item);
      }
      if (picked.length >= 3) break;
    }
    return shuffle([site, ...picked.slice(0, 3)]);
  };
  const renderStats = () => {
    askedNode.textContent = stats.asked;
    correctNode.textContent = stats.correct;
  };
  renderStats();

  const question = () => {
    answered = false;
    const site = pool[Math.floor(Math.random() * pool.length)];
    emojiNode.textContent = site.emoji || '🌐';
    clueNode.textContent = site.clue;
    optionsNode.innerHTML = '';
    feedback.textContent = '';
    feedback.removeAttribute('data-state');
    if (detailLink) { detailLink.hidden = true; detailLink.removeAttribute('href'); }
    optionSet(site).forEach((item, index) => {
      const button = document.createElement('button');
      button.type = 'button';
      button.className = 'heritage-quiz-option';
      button.dataset.site = item.id;
      const key = document.createElement('i');
      key.className = 'heritage-quiz-option-key';
      key.setAttribute('aria-hidden', 'true');
      key.textContent = String(index + 1);
      const label = document.createElement('span');
      label.textContent = item.name;
      button.append(key, label);
      button.addEventListener('click', () => choose(button, site));
      optionsNode.append(button);
    });
  };

  const report = (site, chosen) => {
    fetch(root.dataset.reportUrl, {
      method: 'POST',
      headers: {'Content-Type': 'application/json', 'X-CSRFToken': csrf()},
      body: JSON.stringify({
        site: site.id,
        chosen: chosen.id,
        options: Array.from(optionsNode.querySelectorAll('.heritage-quiz-option'), node => node.dataset.site),
      }),
    }).then(response => (response.ok ? response.json() : null))
      .then(data => { if (window.rewardToast && data && data.rewards) window.rewardToast(data.rewards); })
      .catch(() => {});
  };

  const choose = (button, site) => {
    if (answered) return;
    answered = true;
    const chosenId = button.dataset.site;
    const ok = chosenId === site.id;
    stats.asked += 1;
    if (ok) {
      stats.correct += 1;
      button.dataset.state = 'right';
      feedback.textContent = `🎉 答对啦！这就是 ${site.name}。`;
    } else {
      button.dataset.state = 'wrong';
      const right = Array.from(optionsNode.querySelectorAll('.heritage-quiz-option'))
        .find(node => node.dataset.site === site.id);
      if (right) right.dataset.state = 'right';
      feedback.textContent = `正确答案是 ${site.name}——${KIND_LABELS[site.kind] || ''}，${site.country}。`;
      feedback.dataset.state = 'wrong';
    }
    optionsNode.querySelectorAll('button').forEach(node => { node.disabled = true; });
    if (detailLink) { detailLink.hidden = false; detailLink.href = `/heritages/sites/${site.id}/`; }
    renderStats();
    report(site, {id: chosenId});
  };

  document.addEventListener('keydown', event => {
    if (!stage || !stage.getClientRects().length || answered
        || event.defaultPrevented || event.ctrlKey || event.metaKey || event.altKey) return;
    if (event.target.closest && event.target.closest('input, textarea, select, button, a, [contenteditable="true"]')) return;
    const index = ['1', '2', '3', '4'].indexOf(event.key);
    if (index >= 0) {
      const button = optionsNode.querySelectorAll('.heritage-quiz-option')[index];
      if (button && !button.disabled) button.click();
    }
  });

  question();
})();
