"""听懂指路口令，按照行进者当前朝向判断左右。"""
import json
from functools import lru_cache
from pathlib import Path

from django.shortcuts import render
from django.urls import reverse
from django.views.decorators.http import require_safe

from .verb_topic import VerbTopic

DATA_PATH = Path(__file__).resolve().parents[1] / 'content_sources' / 'english-directions.json'
PHOTO_PATH = DATA_PATH.with_name('english-directions-photos.json')
FORMS = {
    'walk': ('walk', 'walks', 'walked', 'walking'),
    'turn': ('turn', 'turns', 'turned', 'turning'),
    'cross': ('cross', 'crosses', 'crossed', 'crossing'),
    'pass': ('pass', 'passes', 'passed', 'passing'),
    'stop': ('stop', 'stops', 'stopped', 'stopping'),
}
PAIRS = {
    'along': ('walk', 'cross'), 'bridge': ('cross', 'walk'), 'corner': ('turn', 'turn'),
    'past': ('pass', 'walk'), 'pause': ('pass', 'stop'), 'purpose': ('stop', 'stop'),
}
TOPIC = VerbTopic('听懂路线，学会指路', DATA_PATH, FORMS, PAIRS)
WORDS, FAMILY, VERB = tuple(FORMS), TOPIC.family, TOPIC.verb
BOOKS = {
    '4a-u6-d1': ('车轮转呀转', ('Turn', 'Turn')),
    '4a-u6-d2': ('猫咪苏苏去哪儿', ('turns', 'turns', 'stops')),
    '4a-u6-d3': ('一大步', ('walk', 'Cross')),
}

# SVG 坐标向下为正。转弯不挪位置，下一段路的方向决定向左还是向右。
SCHOOL, FOUNTAIN, MUSEUM, GATE = (86, 134), (294, 134), (294, 407), (702, 407)
TRIPS = {
    'out': (SCHOOL, (
        ('fountain', FOUNTAIN), ('at-fountain', None), ('bridge', (294, 333)), ('museum', MUSEUM),
        ('at-museum', None), ('bakery', (612, 407)), ('gate', GATE),
    )),
    'back': (GATE, (
        ('bakery', (403, 407)), ('museum', MUSEUM), ('at-museum', None), ('bridge', (294, 172)),
        ('fountain', FOUNTAIN), ('at-fountain', None), ('school', SCHOOL),
    )),
}
DIRECTIONS = ('图上方', '图右方', '图下方', '图左方')
LANDMARKS = {
    'fountain': ('Walk', 'fountain'), 'museum': ('Walk', 'museum'), 'bridge': ('Cross', 'bridge'),
    'bakery': ('Pass', 'bakery'), 'gate': ('Stop', 'park gate'), 'school': ('Stop', 'school'),
}


def _heading(a, b):
    x, y = b[0] - a[0], b[1] - a[1]
    TOPIC.require(bool(x) != bool(y), '每段路要沿一个方向移动')
    return (1 if x > 0 else 3) if x else (2 if y > 0 else 0)


def _position(point, heading):
    return {'x': point[0], 'y': point[1], 'angle': heading * 90, 'facing': DIRECTIONS[heading]}


def _route(data):
    TOPIC.require(TOPIC.fields(data, 'intro', 'tip'), '地图缺少引导或小结')
    moves = data.get('moves')
    TOPIC.require(isinstance(moves, dict) and moves.keys() == LANDMARKS.keys(), '地图缺少地标口令')
    trips = []
    for key, (point, legs) in TRIPS.items():
        TOPIC.require(TOPIC.fields(data, key), '需要往返两条路线的说明')
        heading = _heading(point, legs[0][1])
        start = _position(point, heading)
        steps = []
        for i, (name, target) in enumerate(legs):
            if target is None:
                new_heading = _heading(point, legs[i + 1][1])
                change = (new_heading - heading) % 4
                TOPIC.require(change in (1, 3), '路口需要转直角')
                turn, zh = ('right', '右') if change == 1 else ('left', '左')
                place = name.removeprefix('at-')
                landmark = '喷泉' if place == 'fountain' else '博物馆'
                example = {'before': '', 'word': 'Turn', 'after': f' {turn} at the {place}.',
                           'zh': f'在{landmark}那里向{zh}转。'}
                answer, other = (f'转向{DIRECTIONS[h]}' for h in (new_heading, (new_heading + 2) % 4))
                hint = f'箭头正朝{DIRECTIONS[heading]}。想象你正顺着箭头走，伸出{zh}手看看。'
                heading = new_heading
            else:
                row = moves[name]
                verb, place = LANDMARKS[name]
                TOPIC.require(TOPIC.fields(row, 'after', 'zh', 'answer', 'other', 'hint')
                              and row['answer'] != row['other'] and row['after'].endswith(f' the {place}.'),
                              f'{name} 的地标或选项不符')
                TOPIC.require(_heading(point, target) == heading, '直行时不能改变朝向')
                example = {'before': '', 'word': verb, 'after': row['after'], 'zh': row['zh']}
                answer, other, hint = row['answer'], row['other'], row['hint']
                point = target
            steps.append({'id': name, 'example': TOPIC.sentence(example, name), 'hint': hint,
                          'choices': [answer, other], **_position(point, heading)})
        trips.append({'id': key, 'label': data[key], 'start': start, 'steps': steps})
    return {**data, 'trips': trips}


def _reading(items):
    entries = TOPIC.list(items, '教材原文')
    TOPIC.require(tuple(row.get('id') for row in entries) == tuple(BOOKS), '三篇课文编号不全')
    prepared = []
    for entry in entries:
        title, words = BOOKS[entry['id']]
        TOPIC.require(TOPIC.fields(entry, 'anchor', 'question', 'tip') and entry['anchor'].startswith('dialogue-'),
                      f'{title} 缺少原文定位或思考题')
        lines = TOPIC.list(entry.get('lines'), title)
        TOPIC.require(tuple(line.get('word') for line in lines) == words
                      and all(TOPIC.fields(line, 'speaker', 'zh') for line in lines), f'{title} 的说话人或重点词不符')
        examples = []
        for line in lines:
            if line['word'] == 'Cross':
                # 妈妈的原话连说两个动作，教材页以整句定位。指令逐句校验，点读不截断。
                TOPIC.require(line.get('before') == 'Great! '
                              and line.get('after') == ' the road. Turn left. The school is on your right.',
                              '过马路和左转要保留完整原句')
                examples.append({**line, 'family': 'cross', 'en': line['before'] + line['word'] + line['after']})
            else:
                examples.append(TOPIC.sentence(line, title))
        url = reverse('collection', kwargs={'code': 'primary-english-first'}, fragment=entry['anchor'],
                      query={'unit': '4a-u6', 'tab': 'texts'})
        prepared.append({**entry, 'title': title, 'lines': examples, 'url': url})
    return prepared


def prepare_topic(data):
    from .directions_report import prepare_report
    from .directions_quiz import prepare_quiz

    topic = TOPIC.prepare(data, PHOTO_PATH, prepare_quiz)
    topic['quiz']['key'] = 'directions-quiz'
    return {**topic, 'overview_title': '五词速查', 'words_title': '五个词的用法',
            'route': _route(data.get('route')), 'report': prepare_report(topic['photos']),
            'reading': _reading(data.get('reading'))}


@lru_cache(maxsize=1)
def load_topic():
    with DATA_PATH.open(encoding='utf-8') as source:
        return prepare_topic(json.load(source))


@require_safe
def index(request):
    return render(request, 'english_directions/index.html', {**load_topic(), 'study_area': 'english'})
