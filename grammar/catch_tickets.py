"""用同一对端点生成去程、回程两张练习车票及各自的句子。"""
import json

from .catching import TOPIC

DATA_PATH = TOPIC.path.with_name('english-catch-tickets.json')
STATIONS = {'beijing': 'Beijing South Railway Station', 'shanghai': 'Shanghai Hongqiao Railway Station'}


def _stop(item, photos):
    key = item['id']
    TOPIC.require(TOPIC.fields(item, 'city', 'city_zh', 'station', 'station_zh')
                  and item['city'] == key.title() and item['station'] == STATIONS[key],
                  f'{key} 需要对应的城市与车站名称')
    return {**item, 'photo': TOPIC.photo(key, photos, '车票')}


def _example(verb, end, zh):
    return TOPIC.sentence({'before': 'We ', 'word': verb, 'after': f' {end}.', 'zh': zh}, '车票')


def _leg(key, label, origin, destination, prompts):
    start, end = origin['city'], destination['city']
    start_zh, end_zh = origin['city_zh'], destination['city_zh']
    # 改换行程时，城市选项的角色互换。到达城市和车站都以这一程的终点为准。
    rows = []
    for role, verb, answer, prefix, suffix, zh, wrong in [
        ('from', 'leave', start, '', '', f'我们离开{start_zh}。', end),
        ('for', 'leave', end, 'for ', '', f'我们动身去{end_zh}。', start),
        ('city', 'arrive', 'in', '', ' ' + end, f'我们到达{end_zh}。', 'at'),
        ('station', 'arrive', 'at', '', ' ' + destination['station'],
         f"我们到达{destination['station_zh']}。", 'in'),
    ]:
        prompt = prompts.get(role)
        TOPIC.require(TOPIC.fields(prompt, 'question', 'hint'), f'{role} 缺少车票问题或提示')
        choices = [{'word': answer, 'hint': ''}, {'word': wrong, 'hint': prompt['hint']}]
        if verb == 'arrive':
            TOPIC.require(TOPIC.fields(prompt, 'to_hint') and prompt['to_hint'] != prompt['hint'],
                          f'{role} 需要区分两种介词错误')
            choices.append({'word': 'to', 'hint': prompt['to_hint']})
        rows.append({'role': role, 'question': prompt['question'], 'choices': choices,
                     'before': f'We {verb} {prefix}', 'answer': answer, 'after': suffix + '.',
                     'example': _example(verb, prefix + answer + suffix, zh)})
    summary = _example('leave', f'{start} for {end}', f'我们从{start_zh}出发去{end_zh}。')
    return {'id': key, 'label': label, 'stops': [origin, destination], 'rows': rows, 'summary': summary}


def _prepare(data, photos):
    TOPIC.require(TOPIC.fields(data, 'intro', 'tip') and isinstance(data.get('prompts'), dict), '车票需要引导、问题和小结')
    items = TOPIC.list(data.get('stops'), '车票地点')
    TOPIC.require(tuple(item.get('id') for item in items) == tuple(STATIONS), '需要北京和上海两个地点')
    beijing, shanghai = [_stop(item, photos) for item in items]
    legs = [_leg('out', '去程', beijing, shanghai, data['prompts']), _leg('back', '回程', shanghai, beijing, data['prompts'])]
    return {'intro': data['intro'], 'tip': data['tip'], 'legs': legs, 'total': sum(len(leg['rows']) for leg in legs)}


def prepare_tickets(photos):
    with DATA_PATH.open(encoding='utf-8') as source:
        return _prepare(json.load(source), photos)
