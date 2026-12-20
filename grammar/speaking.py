"""说了什么、告诉谁、用哪种语言、聊什么。课程、照片和练习均从本地文件读取。"""
import json
from functools import lru_cache
from pathlib import Path

from django.shortcuts import render
from django.views.decorators.http import require_safe

from .verb_topic import VerbTopic

DATA_PATH = Path(__file__).resolve().parents[1] / 'content_sources' / 'english-speaking.json'
PHOTO_PATH = DATA_PATH.with_name('english-speaking-photos.json')
FORMS = {
    'say': ('say', 'says', 'said', 'saying'),
    'tell': ('tell', 'tells', 'told', 'telling'),
    'speak': ('speak', 'speaks', 'spoke', 'speaking'),
    'talk': ('talk', 'talks', 'talked', 'talking'),
}
PAIRS = {
    'message': ('say', 'tell'), 'order': ('say', 'tell'), 'language': ('speak', 'talk'),
    'chat': ('speak', 'talk'), 'story': ('tell', 'say'), 'past': ('say', 'tell'),
}
TOPIC = VerbTopic('说', DATA_PATH, FORMS, PAIRS)
WORDS, FAMILY, VERB = tuple(FORMS), TOPIC.family, TOPIC.verb
_photos = TOPIC.photos


def _scenes(items, photos):
    rows = [TOPIC.sentence(row, '校运会') for row in TOPIC.list(items, '校运会', 4)]
    TOPIC.require(tuple(row['word'] for row in rows) == WORDS, '校运会应依次练习四个原形')
    for row in rows:
        TOPIC.require(TOPIC.fields(row, 'label', 'prompt', 'tip', 'other', 'hint')
                      and row['other'] in WORDS and row['other'] != row['word']
                      and {row['word'], row['other']} != {'speak', 'talk'}, '校运会缺提示或选项错误')
        row['choices'] = sorted((row['word'], row['other']))
        row['photo'] = TOPIC.photo(row.get('photo'), photos, row['label'])
    TOPIC.require(len({row["photo"]["id"] for row in rows}) == len(rows), '每个场景需用独立照片')
    return rows


def _reading(rows, photos):
    lines = []
    for row in TOPIC.list(rows, '心情歌谣', 2):
        TOPIC.require(TOPIC.fields(row, 'mood', 'meaning', 'tip') and row['mood'].isascii(), '心情歌谣缺原句或提示')
        lines.append({**TOPIC.sentence(row, '心情歌谣'), 'photo': TOPIC.photo(row.get('photo'), photos, '心情歌谣')})
    TOPIC.require([line['word'] for line in lines] == ['talk', 'say'], '心情歌谣请保留 talk 和 say 两节')
    return lines


def prepare_topic(data):
    from .speaking_quiz import prepare_quiz
    from .speaking_relay import prepare_relay

    topic = TOPIC.prepare(data, PHOTO_PATH, prepare_quiz)
    photos = topic['photos']
    return {**topic, 'scenes': _scenes(data.get('scenes'), photos),
            'reading': _reading(data.get('reading'), photos), 'relay': prepare_relay(photos)}


@lru_cache(maxsize=1)
def load_topic():
    with DATA_PATH.open(encoding='utf-8') as source:
        return prepare_topic(json.load(source))


@require_safe
def index(request):
    return render(request, 'english_speaking/index.html', {**load_topic(), 'study_area': 'english'})
