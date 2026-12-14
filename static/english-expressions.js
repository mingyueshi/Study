/* 词卡和学习页共用同一份对话。点读交给原来的 [data-say]，不向单词连读队列添加句子。 */
(() => {
  'use strict';
  for (const card of document.querySelectorAll('[data-expression-word]')) {
    const word = card.dataset.expressionWord;
    // 只标记独立出现的词或词组，避免把 car 标在 careful 里。
    const escaped = word.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
    const target = new RegExp('\\b' + escaped + '(?:es|s)?\\b', 'i');
    for (const line of card.querySelectorAll('b[lang=en]')) {
      const text = line.textContent;
      const match = target.exec(text);
      if (!match) continue;
      const focus = document.createElement('mark');
      focus.textContent = match[0];
      line.replaceChildren(text.slice(0, match.index), focus, text.slice(match.index + match[0].length));
    }
    const talk = card.querySelector('.word-talk');
    if (!talk) continue;
    const [first, second] = talk.querySelectorAll('.word-role');
    const cover = talk.querySelector('[data-cover-english]');
    talk.querySelector('[data-swap-roles]').addEventListener('click', () => {
      [first.textContent, second.textContent] = [second.textContent, first.textContent];
    });
    cover.addEventListener('click', () => {
      const covered = talk.toggleAttribute('data-covered');
      cover.textContent = covered ? '显示英文' : '遮住英文';
    });
    talk.querySelector('.word-talk-actions').hidden = false;
  }
})();
