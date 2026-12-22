"""比较英语里评价人、说明动作和回应别人时的几种「好」。"""
import json
import re
from functools import lru_cache
from pathlib import Path

from django.shortcuts import render
from django.urls import reverse
from django.views.decorators.http import require_safe

from .good_photos import prepare_photos
from .verb_topic import VerbTopic
from .word_overview import overview_row, prepare_extensions

DATA_PATH = Path(__file__).resolve().parents[1] / 'content_sources' / 'english-good.json'
WORDS = ('good', 'nice', 'well', 'fine', 'great')
PAIRS = {
    'skill': ('good', 'well'), 'kind': ('good', 'nice'), 'health': ('well', 'fine'),
    'plan': ('fine', 'great'), 'praise': ('nice', 'great'), 'feeling': ('good', 'well'),
}
# 使用通用的例句、照片和对照校验。good 和 well 共用 better / best，不能按比较级反推原级。
TOPIC = VerbTopic('英语里的「好」怎么说', DATA_PATH, {w: (w,) for w in WORDS}, PAIRS)
FAMILY, WORD = TOPIC.family, TOPIC.verb
BOOKS = {
    '4b-u3-d3': ('小鸡学本领', 'good'), '4b-u3-d2': ('最棒的舞者', 'well'),
    '4b-u2-d2': ('Amy 的京剧之约', 'well'), '4b-u6-d2': ('我穿着它呢', 'nice'),
}


def _cards(rows, photos):
    TOPIC.require(tuple(row.get('id') for row in TOPIC.list(rows, '词卡')) == WORDS, '五张词卡需按速查顺序排列')
    cards = []
    for row in rows:
        word = row['id']
        wrong = row.get('wrong')
        TOPIC.require(TOPIC.fields(row, 'label', 'rule', 'note', 'pos')
                      and TOPIC.fields(wrong, 'bad', 'good') and wrong['bad'] != wrong['good']
                      and WORD.findall(wrong['good'].lower()) == [word], f'{word} 缺少讲解或纠错')
        examples = [TOPIC.sentence(ex, word) for ex in TOPIC.list(row.get('examples'), word, 4)]
        TOPIC.require(all(ex['family'] == word for ex in examples), f'{word} 例句与词卡不符')
        forms = row.get('forms')
        TOPIC.require(isinstance(forms, list) and len(forms) == 3 and forms[0] == word
                      and all(isinstance(f, str) and re.fullmatch('[a-z]+', f) for f in forms)
                      and len(set(forms)) == 3, f'{word} 需要三个级别的形式')
        if word in ('good', 'well'):
            TOPIC.require(forms[1:] == ['better', 'best'], f'{word} 需用不规则比较级和最高级')
        cards.append({**row, 'word': word, 'photo': TOPIC.photo(row.get('photo'), photos, word),
                      'examples': examples, 'forms': list(zip(('原级', '比较级', '最高级'), forms))})
    return cards


def _studio(data, photos):
    scenes = TOPIC.list(data, '同图换句')
    TOPIC.require(tuple(item.get('id') for item in scenes) == ('swim', 'guitar', 'art'), '需有游泳、吉他和画画三种情境')
    result = []
    for scene in scenes:
        key = scene['id']
        rows = TOPIC.list(scene.get('lines'), key)
        TOPIC.require(TOPIC.fields(scene, 'title', 'question') and len(rows) == 3, f'{key} 需有提问和三种说法')
        lines = []
        for index, (row, word) in enumerate(zip(rows, ('good', 'well', 'great')), 1):
            label = f'{scene["title"]}第 {index} 句'
            parts = row.get('parts')
            TOPIC.require(TOPIC.fields(row, 'label', 'zh', 'tip') and isinstance(parts, list)
                          and 3 <= len(parts) <= 5 and all(TOPIC.text(s) and s == s.strip() for s in parts)
                          and len(parts) == len(set(parts)) and word in parts, f'{label} 缺少独立词块 {word}')
            text = ' '.join(parts)
            end = row.get('end')
            TOPIC.require(end in ('.', '!') and not re.search(r'[.!?]', text), f'{label} 标点应与词块分开')
            start = text.index(word)
            example = TOPIC.sentence({'before': text[:start], 'word': word,
                                      'after': text[start + len(word):] + end, 'zh': row['zh']}, label)
            lines.append({**row, 'example': example})
        result.append({**scene, 'photo': TOPIC.photo(key, photos, key), 'lines': lines})
    return result


def _reading(data):
    rows = TOPIC.list(data, '课文')
    TOPIC.require(tuple(row.get('id') for row in rows) == tuple(BOOKS), '课文编号或次序有误')
    result = []
    for row in rows:
        title, word = BOOKS[row['id']]
        source = TOPIC.sentence(row.get('source'), title)
        extra = TOPIC.sentence(row.get('extra'), title)
        TOPIC.require(TOPIC.fields(row, 'anchor', 'speaker', 'question', 'tip')
                      and row['anchor'].startswith('dialogue-') and source['family'] == word
                      and source['en'] != extra['en'], f'{title} 缺少原文定位或自编拓展')
        unit = row['id'].rsplit('-', 1)[0]
        url = reverse('collection', kwargs={'code': 'primary-english-second'},
                      query={'unit': unit, 'tab': 'texts'}, fragment=row['anchor'])
        result.append({**row, 'title': title, 'unit': unit[-1], 'source': source, 'extra': extra, 'url': url})
    return result


def prepare_topic(data):
    from .good_quiz import prepare_quiz
    from .good_replies import prepare_replies

    TOPIC.require(isinstance(data, dict), '主课格式错误')
    photos = prepare_photos()
    cards = _cards(data.get('cards'), photos)
    phrases = [TOPIC.phrase(p) for p in TOPIC.list(data.get('phrases'), '常用搭配')]
    TOPIC.require(len({p['en'].lower() for p in phrases}) == len(phrases)
                  and all(sum(p['id'] == word for p in phrases) >= 4 for word in WORDS), '每词至少四条搭配且不能重复')
    overview = [overview_row(card.get('overview'), card['word'], pos=card['pos'],
                             example=next(p for p in phrases if p['id'] == card['id'])) for card in cards]
    sources = TOPIC.list(data.get('sources'), '词典资料')
    TOPIC.require(all(TOPIC.fields(s, 'label', 'url') and s['url'].startswith('https://') for s in sources),
                  '参考资料需要标题和链接')
    return {
        'overview_title': '五词速查', 'words_title': '五个词的用法', 'overview': overview,
        'studio': _studio(data.get('studio'), photos), 'words': {'cards': cards}, 'photos': photos,
        'pairs': {'items': TOPIC.load_pairs(data.get('pairs'), photos)}, 'phrases': phrases,
        'reading': _reading(data.get('reading')), 'replies': prepare_replies(photos),
        'quiz': {**prepare_quiz(photos), 'key': 'good-quiz'},
        'extensions': prepare_extensions(data.get('extensions')), 'sources': sources,
        'links': [TOPIC.link(link, '相关学习') for link in TOPIC.list(data.get('links'), '相关学习')],
    }


@lru_cache(maxsize=1)
def load_topic():
    return prepare_topic(json.loads(DATA_PATH.read_text(encoding='utf-8')))


@require_safe
def index(request):
    return render(request, 'english_good/index.html', {**load_topic(), 'study_area': 'english'})
