/* 每个场景的例句和说明均由模板提供。无脚本时保留全部对照与初始日历。 */
'use strict';

(() => {
  const root = document.querySelector('[data-prep]');
  if (!root) return;

  function scenes(lab) {
    const choices = lab.querySelector('.prep-lab-choices');
    const buttons = [...choices.querySelectorAll('[data-lab-choice]')];
    const views = [...lab.querySelectorAll('[data-lab-view]')];
    function show(id) {
      buttons.forEach(button => button.setAttribute('aria-pressed', String(button.dataset.labChoice === id)));
      views.forEach(view => { view.hidden = view.dataset.labView !== id; });
    }
    buttons.forEach(button => button.addEventListener('click', () => show(button.dataset.labChoice)));
    show(buttons[0].dataset.labChoice);
    lab.querySelectorAll('[data-lab-static]').forEach(label => { label.hidden = true; });
    choices.hidden = false;
  }

  function calendar(lab) {
    const year = Number(lab.dataset.labYear);
    const fields = Object.fromEntries([...lab.querySelectorAll('select')].map(select => [select.dataset.labField, select]));
    const {month, day, weekday} = fields;
    const meeting = lab.querySelector('[data-lab-meet]');

    // 所有计算都在同一年同一月内。改星期尽量就近，跨月时往回调一周。
    function update(event) {
      const last = new Date(Date.UTC(year, Number(month.value), 0)).getUTCDate();
      const current = Math.min(Number(day.value), last);
      const week = new Date(Date.UTC(year, Number(month.value) - 1, current)).getUTCDay() || 7;
      if (event?.target === weekday) {
        const delta = Number(weekday.value) - week;
        const next = current + (delta > 3 ? delta - 7 : delta < -3 ? delta + 7 : delta);
        day.value = String(next < 1 ? next + 7 : next > last ? next - 7 : next);
      } else {
        day.value = String(current);
        weekday.value = String(week);
      }
      for (const option of day.options) {
        option.hidden = option.disabled = Number(option.value) > last;
      }

      const en = {}, zh = {};
      for (const [key, field] of Object.entries(fields)) {
        const option = field.selectedOptions[0];
        en[key] = option.dataset.en;
        zh[key] = option.textContent;
        lab.querySelector('[data-lab-static="' + key + '"]').textContent = zh[key];
      }
      en.date = en.month + ' ' + en.day;
      for (const button of lab.querySelectorAll('[data-lab-phrase]')) {
        const key = button.dataset.labPhrase;
        const phrase = button.querySelector('[lang="en"]');
        phrase.querySelector('span').textContent = key === 'day' ? en.date : en[key];
        button.dataset.prepSay = phrase.textContent;
      }
      const text = meeting.dataset.labMeet.replace(/{(\w+)}/g, (_, key) => en[key]);
      meeting.firstElementChild.textContent = meeting.dataset.prepSay = text;
      meeting.lastElementChild.textContent = meeting.dataset.translation.replace(/{(\w+)}/g, (_, key) => zh[key]);
    }
    update();
    lab.addEventListener('change', update);
    lab.querySelectorAll('[data-lab-static]').forEach(label => { label.hidden = true; });
    Object.values(fields).forEach(field => { field.hidden = false; });
    meeting.hidden = false;
  }

  function train(lab) {
    const scheduled = Number(lab.dataset.labScheduled);
    const departure = lab.querySelector('[data-lab-field="departure"]');
    const arrival = lab.querySelector('[data-lab-field="arrival"]');
    const results = [...lab.querySelectorAll('[data-lab-result]')];

    function update() {
      for (const field of [departure, arrival]) {
        const minute = scheduled + field.valueAsNumber;
        const clock = Math.floor(minute / 60) + ':' + String(minute % 60).padStart(2, '0');
        field.setAttribute('aria-valuetext', clock);
        lab.querySelector('[data-lab-clock="' + field.dataset.labField + '"]').textContent = clock;
      }
      // 准点看时刻表；赶上看实际关门时间。两件事可以同时成立。
      const offset = departure.valueAsNumber;
      const timing = offset === 0 ? 'punctual' : offset < 0 ? 'early' : 'late';
      const boarding = arrival.valueAsNumber < offset ? 'caught' : 'missed';
      for (const result of results) {
        result.hidden = ![timing, boarding].includes(result.dataset.labResult);
      }
    }
    update();
    lab.addEventListener('input', update);
    lab.querySelector('[data-lab-sliders]').hidden = false;
  }

  root.querySelectorAll('[data-lab-scenes]').forEach(scenes);
  root.querySelectorAll('[data-lab-year]').forEach(calendar);
  root.querySelectorAll('[data-lab-scheduled]').forEach(train);
})();
