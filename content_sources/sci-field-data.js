/* 地球家园观察手册。示例供练习，null 代表没有观测值。 */
'use strict';
const SCI_FIELD = (() => {
  const days = ['周一', '周二', '周三', '周四', '周五', '周六', '周日'];
  return {
    'su7-3': {
      title: '接住一分钟的水',
      task: '家长计时，孩子读量杯。每次只接 1 分钟，测完关紧水龙头，把接到的水留着浇花。没有滴水就用示例试一试。',
      prompt: '换你当计时员。如果只拿水量最多的那一次去估算，会有什么不同？',
      labels: ['第 1 次', '第 2 次', '第 3 次'],
      inputs: {
        volume: {label: '1 分钟接水量（毫升）', min: 0, max: 999, step: 0.1},
      },
      demo: [{volume: 4}, {volume: 6}, {volume: 5}],
    },
    'su7-4': {
      title: '七天天气手账',
      task: '约好每天在同一时间、同一处通风的阴凉地读气温。孩子找风从哪边来，家长帮忙读过去 24 小时的雨量。遇危险天气就停测。',
      prompt: '请孩子指一指，哪天测了却没下雨？哪天根本没测？换家长找出已测日里最暖的一天。',
      labels: days,
      inputs: {
        temperature: {label: '气温（℃）', min: -90, max: 60, step: 0.1},
        wind: {label: '风从哪边来', options: ['北', '东北', '东', '东南', '南', '西南', '西', '西北', '静风']},
        rain: {label: '降水（毫米）', min: 0, max: 2000, step: 0.1},
      },
      demo: [
        {temperature: 18, wind: '东', rain: 0},
        {temperature: 22, wind: '东南', rain: 0},
        {temperature: 20.5, wind: '北', rain: 3},
        {temperature: null, wind: null, rain: null},
        {temperature: 16, wind: '西北', rain: 12},
        {temperature: 18, wind: '西', rain: 2.5},
        {temperature: 21, wind: '静风', rain: 0},
      ],
    },
    'su7-5': {
      title: '自带水杯，能少用几个纸杯？',
      task: '和老师约好，孩子每天数发出了几个一次性纸杯，家长帮记参加人数。第二周试着自带水杯。不上课或没数就留空。',
      prompt: '先遮住日均数，只看总数猜一猜。再看看记了几天、每天来了多少人，你还会得出同样的结论吗？',
      labels: days,
      inputs: {
        cupsA: {label: '第一周纸杯（个）', min: 0, max: 999, step: 1},
        cupsB: {label: '第二周纸杯（个）', min: 0, max: 999, step: 1},
        peopleA: {label: '第一周人数', min: 1, max: 999, step: 1},
        peopleB: {label: '第二周人数', min: 1, max: 999, step: 1},
      },
      demo: [
        {cupsA: 5, cupsB: 6, peopleA: 24, peopleB: 24},
        {cupsA: 8, cupsB: 7, peopleA: 24, peopleB: 24},
        {cupsA: 6, cupsB: 5, peopleA: 24, peopleB: 24},
        {cupsA: 7, cupsB: 6, peopleA: 24, peopleB: 24},
        {cupsA: 4, cupsB: null, peopleA: 24, peopleB: null},
        {cupsA: null, cupsB: null, peopleA: null, peopleB: null},
        {cupsA: null, cupsB: null, peopleA: null, peopleB: null},
      ],
    },
  };
})();
if (typeof module !== 'undefined') module.exports = SCI_FIELD;
