/* 人体亲子轮答和跨课复习。发现册独立于答题足迹和脉搏手册。 */
(() => {
  'use strict';
  const key = 'study.body.discoveries.v1';
  const warning = '浏览器未能保存，离开或刷新本页后文字会丢失。';

  function notebook(ids, storage) {
    const allowed = new Set(ids);
    let rows = {}, temporary = false;
    const trim = value => typeof value === 'string' ? value.slice(0, 320) : '';
    function clean(input) {
      const output = {};
      for (const slug of allowed) {
        const seen = trim(input[slug]?.seen), idea = trim(input[slug]?.idea);
        if (seen.trim() || idea.trim()) output[slug] = {seen, idea};
      }
      return output;
    }
    function read() {
      if (!temporary) {
        try {
          const saved = JSON.parse(storage().getItem(key) || '{}');
          if (!saved || typeof saved !== 'object' || Array.isArray(saved)) throw Error('invalid notes');
          rows = clean(saved);
        } catch { temporary = true; }
      }
      return rows;
    }
    function write(slug, seen, idea) {
      if (!allowed.has(slug)) return;
      rows = clean({...read(), [slug]: {seen, idea}});
      if (!temporary) {
        try { storage().setItem(key, JSON.stringify(rows)); }
        catch { temporary = true; }
      }
    }
    return {read, write, get temporary() {return temporary;}};
  }

  function order(count, random = Math.random) {
    const ids = Array.from({length:count}, (_, i) => i);
    for (let i = ids.length - 1; i > 0; i--) {
      const j = Math.floor(random() * (i + 1));
      [ids[i], ids[j]] = [ids[j], ids[i]];
    }
    return ids;
  }

  if (typeof module !== 'undefined') {
    module.exports = {notebook, order};
    return;
  }
  const find = (selector, root=document) => root.querySelector(selector);
  const list = (selector, root=document) => [...root.querySelectorAll(selector)];
  const progress = JSON.parse(find('#body-progress-data').textContent);
  const book = notebook(progress.lessons.map(l => l.slug), () => window.localStorage);
  const slug = find('[data-body-lesson]')?.dataset.bodyLesson;

  function round() {
    const poll = find('.bf-poll'), role = find('strong', poll), again = find('[data-bf-again]');
    const options = list('[data-bf-vote]'), verdict = find('[data-bf-answer]');
    const picks = find('[data-bf-picks]'), reveal = find('summary', verdict);
    const votes = [];
    function finish() {
      options.forEach(btn => btn.hidden = true);
      again.hidden = false;
      picks.textContent = votes.map((v,i) => (i ? '家长' : '孩子') + '选了「' + options[v].textContent + '」').join('，');
      role.textContent = votes.length < 2 ? '已跳过轮答。' :
        (votes[0] === votes[1] ? '猜到一起了！' : '想法不同！') + '一起看图找证据。';
      reveal.textContent = votes.length ? '对照猜想，看看证据' : '看看证据';
    }
    poll.hidden = false;
    reveal.textContent = '跳过轮答，看证据';
    options.forEach((button, i) => button.addEventListener('click', () => {
      if (button.hidden) return;
      votes.push(i);
      if (votes.length === 1) {
        again.hidden = false;
        role.textContent = '已藏好，轮到家长选';
        reveal.textContent = '跳过家长轮，看证据';
        role.focus({preventScroll:true});
      } else {
        finish();
        again.focus({preventScroll:true});
      }
    }));
    reveal.addEventListener('click', () => {
      if (!verdict.open && !options[0].hidden) finish();
    });
    again.addEventListener('click', () => {
      votes.length = 0;
      options.forEach(btn => btn.hidden = false);
      role.textContent = '孩子先选';
      again.hidden = true;
      reveal.textContent = '跳过轮答，看证据';
      picks.textContent = '';
      verdict.open = false;
      options[0].focus({preventScroll:true});
    });
  }

  function entry() {
    const box = find('[data-bf-entry]'), saved = find('[data-bf-saved]');
    const fields = list('[data-bf-field]');
    find('[data-bf-library]').hidden = false;
    find('[data-bf-last]')?.removeAttribute('hidden');
    function show() {
      fields.forEach(field => field.nextElementSibling.textContent = field.value);
      saved.textContent = fields.some(f => f.value.trim()) ? (book.temporary ? '本页暂存' : '已记录') : '';
      find('[data-bf-message]').textContent = book.temporary ? warning :
        '自动保存在这个浏览器里。两栏清空即可删除本条。只记图中发现，请勿填写姓名或健康数据。';
    }
    function load() {
      const row = book.read()[slug];
      fields.forEach(field => field.value = row?.[field.dataset.bfField] || '');
      show();
    }
    box.hidden = false;
    load();
    box.addEventListener('input', () => {
      book.write(slug, fields[0].value, fields[1].value);
      show();
    });
    window.addEventListener('pageshow', load);
    window.addEventListener('storage', event => {
      if ((event.key === key || !event.key) && !fields.includes(document.activeElement)) load();
    });
  }

  function library() {
    find('#discoveries').hidden = false;
    const rows = book.read(), count = Object.keys(rows).length;
    const button = find('[data-bf-count]');
    button.hidden = false;
    button.textContent = '发现册' + (count ? ' · ' + count : '');
    find('[data-bf-summary]').textContent = '已记录 ' + count + ' / ' + progress.lessons.length + ' 课。' +
      (book.temporary ? warning : '只保存在这个浏览器里。') +
      (count ? '读一条观察，让家长猜猜你的解释。点课名可以回到原课修改。' : '在各课的亲子发现卡里分开写观察和想法。也可以打印空白卡，边看边画。');
    for (const article of list('[data-bf-card]')) {
      const row = rows[article.dataset.bfCard];
      article.hidden = !row;
      find('[data-bf-seen]', article).textContent = row?.seen || '';
      find('[data-bf-idea]', article).textContent = row?.idea || '';
    }
    find('[data-bf-print]').textContent = count ? '打印发现册' : '打印空白卡';
  }

  // 打印副本只使用当前课或发现册里的可见文字，避免带出脉搏记录或答案。
  function printCard() {
    const el = find('[data-bf-print]');
    el.hidden = false;
    el.addEventListener('click', () => {
      document.querySelector('[data-bf-sheet]')?.remove();
      const sheet = document.createElement('section');
      sheet.dataset.bfSheet = '';
      function line(tag, text) {
        const node = document.createElement(tag);
        node.textContent = text;
        sheet.append(node);
      }
      line('h1', '人体奥秘站 · ' + (slug ? find('#together h1').textContent : '我们的发现册'));
      if (slug) {
        line('h2', find('#bf-ask').textContent);
        line('p', find('.bf-hint p').textContent);
        for (const field of list('[data-bf-field]')) {
          line('b', field.parentNode.firstChild.textContent);
          line('div', field.value);
        }
        line('p', find('.bf-swap').textContent);
      } else {
        const cards = list('[data-bf-card]:not([hidden])');
        if (!cards.length) {
          for (const title of ['今天的问题','我在图里看到','我的解释或新问题','换我讲给家长听']) {
            line('b', title);
            line('div', '');
          }
        } else for (const card of cards) {
          const section = document.createElement('article');
          const title = document.createElement('h2');
          title.textContent = find('h3',card).textContent.replace(' ↗','');
          section.append(title);
          for (const p of list('p', card)) section.append(p.cloneNode(true));
          sheet.append(section);
        }
      }
      document.body.append(sheet);
      window.print();
    });
    window.addEventListener('afterprint', () => find('[data-bf-sheet]')?.remove());
  }

  function relay() {
    const game = find('[data-bf-relay]');
    const trails = JSON.parse(find('#bf-relay-data').textContent);
    const links = list('[data-bf-game]'), options = find('[data-bf-choices]');
    const turn = find('[data-bf-turn]'), clue = find('[data-bf-clue]'), note = find('[data-bf-feedback]');
    const next = find('[data-bf-deal]'), finale = find('[data-bf-finale]');
    let trail, deck, index;
    function ask() {
      turn.textContent = (index % 2 ? '家长' : '孩子') + '来猜 · 第 ' + (index+1) + ' / ' + deck.length + ' 棒';
      clue.textContent = trail.cards[deck[index]].clue;
      note.textContent = '这条线索讲的是哪一课？';
      next.hidden = true;
      finale.hidden = true;
      finale.open = false;
      options.hidden = false;
      options.replaceChildren();
      trail.cards.forEach((item, i) => {
        const b = document.createElement('button');
        b.type = 'button';
        b.dataset.bfPick = item.slug;
        b.textContent = item.label;
        b.addEventListener('click', () => {
          if (!next.hidden) return;
          if (i !== deck[index]) {
            note.textContent = '再试一次。请搭档把线索里的关键动作读出来。';
            b.dataset.miss = '1';
            return;
          }
          b.dataset.hit = '1';
          note.textContent = '接住了！' + item.reason;
          next.textContent = index === deck.length-1 ? '一起讲完故事 →' : '传给搭档 →';
          next.hidden = false;
          list('button', options).forEach(btn => btn.setAttribute('aria-disabled','true'));
        });
        options.append(b);
      });
    }
    function reset(id) {
      trail = trails.find(t => t.id === id) || trails[0];
      links.forEach(link => link.setAttribute('aria-current', String(link.dataset.bfGame === trail.id)));
      deck = order(trail.cards.length);
      index = 0;
      ask();
    }
    next.addEventListener('click', () => {
      if (++index < deck.length) {
        ask();
        options.firstElementChild.focus({preventScroll:true});
        return;
      }
      turn.textContent = '接力完成 · 4 / 4';
      clue.textContent = trail.finish;
      note.textContent = '一人说半句，把四站的发现连起来。';
      next.hidden = options.hidden = true;
      find('p',finale).textContent = trail.explain;
      finale.hidden = false;
      find('summary', finale).focus({preventScroll:true});
    });
    find('[data-bf-reset]').addEventListener('click', () => reset(trail.id));
    game.hidden = false;
    find('[data-bf-game-link]').hidden = false;
    function route() {
      const link = links.find(a => a.hash === location.hash);
      if (link) {
        reset(link.dataset.bfGame);
        game.scrollIntoView();
      }
    }
    reset(trails[0].id);
    route();
    window.addEventListener('hashchange', route);
  }
  printCard();
  if (slug) {
    round();
    entry();
  } else {
    library();
    relay();
    window.addEventListener('storage', e => { if (e.key === key || !e.key) library(); });
    window.addEventListener('pageshow', library);
  }
})();
