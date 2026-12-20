"""周一借入，同一时刻归还。由相隔天数生成归还日和期限判断。"""
import json

from .borrow import TOPIC

DATA_PATH = TOPIC.path.with_name('english-borrow-time.json')
ITEMS = ('book', 'camera', 'bike')
# 周一是起点，周二才过去一天。
DAYS = (
    ('Tuesday', '周二', 'one day'), ('Wednesday', '周三', 'two days'),
    ('Thursday', '周四', 'three days'), ('Friday', '周五', 'four days'),
    ('Saturday', '周六', 'five days'), ('Sunday', '周日', 'six days'),
)


def _sentence(word, after, zh, before='I '):
    return TOPIC.sentence({'before': before, 'word': word, 'after': ' ' + after, 'zh': zh}, '借期时间线')


def _days(due, duration):
    rows = []
    for n, (name, day, length) in enumerate(DAYS, 1):
        gap = n - due
        if gap < 0:
            answer, result = 'early', f'提前了 {-gap} 天'
        elif gap == 0:
            answer, result = 'due', '正好在到期当天归还'
        else:
            answer, result = 'late', f'晚了 {gap} 天'
        rows.append({
            'n': n, 'day': day, 'initial': n == duration, 'due': n == due, 'answer': answer,
            'kept': _sentence('kept', f'it for {length}.', f'我借用了 {n} 天。'),
            'returned': _sentence('returned', f'it on {name}.', f'我在{day}归还了。'),
            'result': f'周一借，{day}还，相隔 {n} 天。最晚{DAYS[due - 1][1]}还，这次{result}。',
        })
    return rows


def _prepare(data, photos):
    TOPIC.require(TOPIC.fields(data, 'intro', 'tip'), '借期时间线缺少说明或提示')
    request = TOPIC.sentence(data.get('request'), '商量借期')
    TOPIC.require(request['word'] == 'borrow' and ' for ' in request['after'] and request['en'].endswith('?'),
                  '商量借期要用 borrow 和 for 提问')
    scenes = TOPIC.list(data.get('scenes'), '借期记录')
    TOPIC.require(tuple(item.get('id') for item in scenes) == ITEMS, '借期记录需要书、相机和自行车')
    panels = []
    for scene in scenes:
        key = scene['id']
        TOPIC.require(TOPIC.fields(scene, 'label'), f'{key} 借期记录缺少名称')
        borrowed = TOPIC.sentence(scene.get('borrowed'), f'{key} 借入时间')
        TOPIC.require(borrowed['word'] == 'borrowed' and borrowed['before'] == 'I '
                      and key in borrowed['after'].split() and borrowed['after'].endswith(' on Monday.')
                      and '周一' in borrowed['zh'], f'{key} 应由我在周一借入对应物品')
        duration, due = scene.get('duration'), scene.get('due')
        TOPIC.require(all(type(n) is int and 1 <= n <= len(DAYS) for n in (duration, due)),
                      f'{key} 借用天数和到期日须在周一之后的六天内')
        name, day, _ = DAYS[due - 1]
        days = _days(due, duration)
        panels.append({
            'id': key, 'label': scene['label'], 'photo': TOPIC.photo(key, photos, '借期时间线'),
            'borrowed': borrowed, 'days': days, 'initial': days[duration - 1],
            'deadline': _sentence('return', f'it by {name}.', f'请最晚在{day}归还。', 'Please '),
        })
    TOPIC.require({panel['initial']['answer'] for panel in panels} == {'early', 'due', 'late'},
                  '借期记录应覆盖提前、到期当天和逾期')
    return {'intro': data['intro'], 'tip': data['tip'], 'request': request, 'scenes': panels}


def prepare_time(photos):
    with DATA_PATH.open(encoding='utf-8') as source:
        return _prepare(json.load(source), photos)
