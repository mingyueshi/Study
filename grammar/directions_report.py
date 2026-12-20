"""把指路口令改成日常路线介绍和昨天的行程回述。"""
import json

from .directions import TOPIC

DATA_PATH = TOPIC.path.with_name('english-directions-report.json')
SCENES = {'crossing': ('cross', 'street'), 'bakery': ('pass', 'bakery'), 'fountain': ('stop', 'fountain')}
PERIODS = {'usual': 'every morning', 'past': 'yesterday morning'}


def _scene(item, photos, subject):
    key = item['id']
    family, landmark = SCENES[key]
    TOPIC.require(TOPIC.fields(item, 'label', 'place', 'command_zh', 'compare')
                  and item['place'].endswith(' ' + landmark), f'{key} 的地点与指令不符或缺少讲解')
    place = ' ' + item['place']
    forms = TOPIC.forms[family][:3]
    command = TOPIC.sentence({'before': '', 'word': forms[0].capitalize(), 'after': place + '.',
                              'zh': item['command_zh']}, key)
    rows = []
    for index, (period, time) in enumerate(PERIODS.items(), 1):
        row = item.get(period)
        TOPIC.require(TOPIC.fields(row, 'zh', 'base_hint', 'time_hint') and row['base_hint'] != row['time_hint'],
                      f'{key} 的{period}需要译文和两条不同的提示')
        # 指令、平时和昨天共用同一地点和同一组词形，正确答案也用于点读。
        line = TOPIC.sentence({'before': subject + ' ', 'word': forms[index], 'after': f'{place} {time}.',
                               'zh': row['zh']}, key)
        choices = [{'word': form, 'hint': '' if i == index else row['base_hint'] if i == 0 else row['time_hint']}
                   for i, form in enumerate(forms)]
        rows.append({**line, 'period': period, 'time': time, 'choices': choices})
    TOPIC.require(rows[0]['zh'] != rows[1]['zh'], f'{key} 的译文需区分平时和昨天')
    photo = TOPIC.photo(key, photos, '看图复述')
    return {**item, 'family': family, 'command': command, 'rows': rows, 'photo': {**photo, 'caption': photo['alt']}}


def _prepare(data, photos):
    TOPIC.require(TOPIC.fields(data, 'intro', 'subject', 'tip') and data['subject'].isascii()
                  and data['subject'].isalpha() and data['subject'].istitle(), '复述需要引导、英文人名和总结')
    items = TOPIC.list(data.get('scenes'), '看图复述')
    TOPIC.require(tuple(item.get('id') for item in items) == tuple(SCENES), '需要斑马线、面包店和喷泉三组实景')
    scenes = [_scene(item, photos, data['subject']) for item in items]
    return {**data, 'scenes': scenes, 'total': sum(len(scene['rows']) for scene in scenes)}


def prepare_report(photos):
    with DATA_PATH.open(encoding='utf-8') as source:
        return _prepare(json.load(source), photos)
