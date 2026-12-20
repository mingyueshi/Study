"""一场比赛，谁赢了什么，谁输给了谁。"""
import json
from functools import lru_cache
from pathlib import Path

from django.shortcuts import render
from django.urls import reverse
from django.views.decorators.http import require_safe

from .verb_topic import VerbTopic

DATA_PATH = Path(__file__).resolve().parents[1] / 'content_sources' / 'english-win.json'
PHOTO_PATH = DATA_PATH.with_name('english-win-photos.json')
FORMS = {
    'win': ('win', 'wins', 'won', 'winning'),
    'beat': ('beat', 'beats', 'beat', 'beating'),
    'lose': ('lose', 'loses', 'lost', 'losing'),
    'tie': ('tie', 'ties', 'tied', 'tying'),
}
PAIRS = {
    'object': ('win', 'beat'), 'sides': ('beat', 'lose'), 'result': ('win', 'lose'),
    'level': ('tie', 'win'), 'time': ('win', 'win'), 'record': ('beat', 'win'),
}
TOPIC = VerbTopic('比赛胜负', DATA_PATH, FORMS, PAIRS)
WORDS, FAMILY, VERB = tuple(FORMS), TOPIC.family, TOPIC.verb

# 每个视角保留一组可离线直接阅读的示例。比分、分差和队名由计分板代入。
STATES = {
    'live-ahead': ('winning', 'beating'),
    'live-behind': ('losing', 'losing'),
    'live-even': ('tied', 'tied'),
    'final-ahead': ('won', 'beat', 'won'),
    'final-behind': ('lost', 'lost', 'lost'),
    'final-even': ('tied', 'won'),
}
TEAMS = (
    {'id': 'red', 'name': '红队', 'en': 'Reds', 'color': '#da4949', 'goals': 2},
    {'id': 'blue', 'name': '蓝队', 'en': 'Blues', 'color': '#2371d9', 'goals': 1},
)
NUMBERS = 'zero one two three four five six seven eight nine'.split()


def _score(data, photos):
    TOPIC.require(TOPIC.fields(data, 'intro', 'challenge'), '计分板缺少引导')
    states = TOPIC.list(data.get('states'), '计分板')
    TOPIC.require(tuple(s.get('id') for s in states) == tuple(STATES), '需要比赛中和终场后各三种比分关系')
    panels = []
    for state in states:
        key = state['id']
        lines = TOPIC.list(state.get('lines'), key)
        TOPIC.require(TOPIC.fields(state, 'title', 'tip')
                      and tuple(line.get('word') for line in lines) == STATES[key], f'{key} 的讲解或播报词形不符')
        even = key.endswith('-even')
        behind = key.endswith('-behind')
        defaults = {'team': 'the Reds' if behind else 'the Blues'}
        zh = {'team': '红队' if behind else '蓝队'}
        if even:
            defaults['equal'], zh['equal'] = 'two', '2'
        else:
            defaults.update(score='two to one', margin='one goal')
            zh.update(score='2 比 1', margin='1 球')
        examples = []
        for line in lines:
            TOPIC.sentence(line, key)
            after, translation = line['after'], line['zh']
            for token in defaults:
                slot = '{' + token + '}'
                TOPIC.require(after.count(slot) == translation.count(slot), f'{key} 的中英文播报参数不对应')
                after = after.replace(slot, defaults[token])
                translation = translation.replace(slot, zh[token])
            TOPIC.require(not any(char in line['before'] + after + translation for char in '{}'),
                          f'{key} 含有不能代入的播报参数')
            example = TOPIC.sentence({**line, 'after': after, 'zh': translation}, key)
            examples.append({**example, 'pattern': line})
        phase = '比赛中' if key.startswith('live') else '终场后'
        demo = '红蓝两队各进两球' if even else ('蓝队视角' if behind else '红队视角')
        panels.append({**state, 'lines': examples, 'demo': f'{phase} · {demo}'})
    return {**data, 'states': panels, 'numbers': NUMBERS, 'teams': TEAMS,
            'photo': TOPIC.photo('soccer', photos, '计分板')}


def _textbook(link, term, unit, tab):
    anchor = link.get('anchor')
    TOPIC.require(TOPIC.text(anchor) and anchor.startswith('dialogue-' if tab == 'texts' else 'w-'),
                  '教材定位不完整')
    return reverse('collection', kwargs={'code': 'primary-english-' + term},
                   query={'unit': unit, 'tab': tab}, fragment=anchor)


def _reading(data, photos):
    TOPIC.require(TOPIC.fields(data, 'question', 'tip'), '缺少教材思考题')
    speech = TOPIC.sentence(data.get('speech'), '玲玲的台词')
    ending = data.get('ending')
    retell = TOPIC.sentence(data.get('retell'), '赛后复述')
    TOPIC.require(speech['word'] == 'win' and retell['word'] == 'won' and TOPIC.fields(ending, 'en', 'zh'),
                  '应区分玲玲的原话、主持人公布的结果和自编复述')
    cards = TOPIC.list(data.get('cards'), '教材词卡')
    TOPIC.require(tuple(c.get('word') for c in cards) == ('win', 'lose'), '教材词卡需要 win 和 lose')
    words = []
    for card, term, unit in zip(cards, ('second', 'first'), ('4b-u3', '4a-u1')):
        example = TOPIC.sentence(card, '教材搭配')
        TOPIC.require(example['after'] == ' the game' and TOPIC.fields(card, 'unit'), '教材搭配应为比赛短语')
        words.append({**example, 'url': _textbook(card, term, unit, 'words')})
    return {**data, 'speech': speech, 'retell': retell, 'cards': words, 'photo': TOPIC.photo('dance', photos, '教材'),
            'url': _textbook(data, 'second', '4b-u3', 'texts')}


def prepare_topic(data):
    from .win_quiz import prepare_quiz
    from .win_reports import prepare_reports

    topic = TOPIC.prepare(data, PHOTO_PATH, prepare_quiz)
    topic['quiz']['key'] = 'win-quiz'
    photos = topic['photos']
    return {**topic, 'score': _score(data.get('score'), photos), 'reports': prepare_reports(photos),
            'reading': _reading(data.get('reading'), photos)}


@lru_cache(maxsize=1)
def load_topic():
    with DATA_PATH.open(encoding='utf-8') as source:
        return prepare_topic(json.load(source))


@require_safe
def index(request):
    return render(request, 'english_win/index.html', {**load_topic(), 'study_area': 'english'})
