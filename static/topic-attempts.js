/* 标识来自本轮题目。网络重传沿用同一份请求，刷新换题才获取新标识。 */
'use strict';

window.reportTopicAttempt = async (round, answer, feedback) => {
  const csrf = document.cookie.match(/(?:^|;\s*)primary_csrftoken=([^;]*)/)?.[1] || '';
  let result;
  try {
    const response = await fetch(round.closest('[data-report-url]').dataset.reportUrl, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json', 'X-CSRFToken': decodeURIComponent(csrf),
        'X-Topic-Owner': round.dataset.topicOwner,
      },
      keepalive: true,
      body: JSON.stringify({...answer, attempt_id: round.dataset.attemptId}),
    });
    result = await response.json();
    if (!response.ok || !result?.ok) {
      feedback.append(' ' + (result?.error || '练习记录未保存，请刷新后再试。'));
      return;
    }
  } catch {
    feedback.append(' 练习记录暂时无法确认，请稍后核对。');
    return;
  }
  if (result.rewards) window.rewardToast?.(result.rewards);
};
