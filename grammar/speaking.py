"""说了什么、告诉谁、用哪种语言、聊什么。课程、照片和练习均从本地文件读取。"""
import json
import re
from functools import lru_cache
from pathlib import Path

from django.core.exceptions import ImproperlyConfigured
from django.shortcuts import render
from django.urls import NoReverseMatch, reverse
from django.views.decorators.http import require_safe

DATA_PATH = Path(__file__).resolve().parents[1] / 'content_sources' / 'english-speaking.json'
PHOTO_PATH = DATA_PATH.with_name('english-speaking-photos.json')
FORMS = {
    'say': ('say', 'says', 'said', 'saying'),
    'tell': ('tell', 'tells', 'told', 'telling'),
    'speak': ('speak', 'speaks', 'spoke', 'speaking'),
    'talk': ('talk', 'talks', 'talked', 'talking'),
}
WORDS = tuple(FORMS)
FAMILY = {form: key for key, forms in FORMS.items() for form in forms}
VERB = re.compile(r"(?<![a-z])(?:" + '|'.join(FAMILY) + r")(?![a-z])", re.IGNORECASE)
PAIRS = {
    'message': ('say', 'tell'), 'order': ('say', 'tell'), 'language': ('speak', 'talk'),
    'chat': ('speak', 'talk'), 'story': ('tell', 'say'), 'past': ('say', 'tell'),
}


def _require(condition, message):
    if not condition:
        raise ImproperlyConfigured(f'「说」专题数据异常：{message}')


def _text(value):
    return isinstance(value, str) and bool(value.strip())


def _fields(item, *keys):
    return isinstance(item, dict) and all(_text(item.get(key)) for key in keys)


def _list(value, location, minimum=1):
    _require(isinstance(value, list) and len(value) >= minimum and all(isinstance(item, dict) for item in value),
             f'{location} 缺内容')
    return value


def _sentence(item, location):
    _require(_fields(item, 'word', 'zh') and isinstance(item.get('before'), str)
             and isinstance(item.get('after'), str), f'{location}的例句不完整')
    sentence = item['before'] + item['word'] + item['after']
    form = item['word'].lower()
    matches = list(VERB.finditer(sentence))
    _require(sentence.isascii() and sentence == sentence.strip() and '  ' not in sentence
             and len(matches) == 1 and matches[0].start() == len(item['before'])
             and matches[0].group() == item['word'], f'{location}需高亮唯一的目标动词')
    return {**item, 'en': sentence, 'family': FAMILY[form]}


def _photos(manifest):
    _require(isinstance(manifest, dict) and manifest, '缺少实景照片清单')
    photos = {}
    for key, item in manifest.items():
        _require(_text(key) and re.fullmatch('[a-z][a-z0-9-]*', key)
                 and _fields(item, 'file', 'alt', 'caption', 'author', 'url', 'license', 'license_url')
                 and all(item[field].startswith('https://') for field in ('url', 'license_url')),
                 f'照片 {key} 缺少说明、出处或许可')
        _require(item['file'] == f'{key}.jpg', f'照片 {key} 文件名错误')
        src = 'english_speaking/photos/' + item['file']
        _require((DATA_PATH.parents[1] / 'static' / src).is_file(), f'照片 {key} 不存在')
        photos[key] = {**item, 'src': src, 'id': key}
    return photos


def _photo(key, photos, location):
    _require(_text(key) and key in photos, f'{location}没有对应照片')
    return photos[key]


def _scenes(items, photos):
    rows = [_sentence(row, '校运会') for row in _list(items, '校运会', 4)]
    _require(tuple(row['word'] for row in rows) == WORDS, '校运会应依次练习四个原形')
    for row in rows:
        _require(_fields(row, 'label', 'prompt', 'tip', 'other', 'hint')
                 and row['other'] in WORDS and row['other'] != row['word']
                 and {row['word'], row['other']} != {'speak', 'talk'}, '校运会缺提示或选项错误')
        row['choices'] = sorted((row['word'], row['other']))
        row['photo'] = _photo(row.get('photo'), photos, row['label'])
    _require(len({row["photo"]["id"] for row in rows}) == len(rows), '每个场景需用独立照片')
    return rows


def _cards(items, photos):
    _require(tuple(card.get('id') for card in _list(items, '词卡', 4)) == WORDS, '词卡应与四个动词对应')
    cards = []
    for card in items:
        word = card['id']
        _require(_fields(card, 'label', 'rule', 'note') and _fields(card.get('wrong'), 'bad', 'good')
                 and card['wrong']['bad'] != card['wrong']['good'], f'{word} 缺讲解或纠错')
        examples = [_sentence(row, word) for row in _list(card.get('examples'), word, 4)]
        _require(tuple(ex['word'].lower() for ex in examples) == FORMS[word], f'{word} 词卡与例句不匹配')
        cards.append({**card, 'word': word, 'examples': examples, 'photo': _photo(card.get('photo'), photos, word),
                      'forms': list(zip(('原形', '第三人称单数', '过去式', '-ing'), FORMS[word]))})
    return cards


def _phrase(item):
    _require(_fields(item, 'id', 'en', 'zh') and item['id'] in WORDS and item['en'].isascii()
             and [FAMILY[form] for form in VERB.findall(item['en'].lower())] == [item['id']], '搭配与动词不符')
    return item


def _pairs(items, photos):
    _require(tuple(row.get('id') for row in _list(items, '对照')) == tuple(PAIRS), '对照组锚点有缺失或重复')
    pairs = []
    for row in items:
        _require(_fields(row, 'label', 'title', 'tip'), '对照缺标题或提示')
        sides = []
        for key, word in zip(('a', 'b'), PAIRS[row['id']]):
            side = _phrase(row.get(key))
            sentence = _sentence(side.get('sentence'), row['label'])
            _require(side['id'] == sentence['family'] == word and
                     VERB.findall(side['en'].lower()) == [sentence['word'].lower()], '对照的词形与例句不符')
            sides.append({**side, 'sentence': sentence, 'photo': _photo(side.get('photo'), photos, row['label'])})
        shared = sides[0]['photo'] if sides[0]['photo'] == sides[1]['photo'] else None
        pairs.append({**row, 'sides': sides, 'shared_photo': shared})
    return pairs


def _reading(rows, photos):
    lines = []
    for row in _list(rows, '心情歌谣', 2):
        _require(_fields(row, 'mood', 'meaning', 'tip') and row['mood'].isascii(), '心情歌谣缺原句或提示')
        lines.append({**_sentence(row, '心情歌谣'), 'photo': _photo(row.get('photo'), photos, '心情歌谣')})
    _require([line['word'] for line in lines] == ['talk', 'say'], '心情歌谣请保留 talk 和 say 两节')
    return lines


def _link(item, location):
    _require(_fields(item, 'route', 'label'), f'{location}的链接不完整')
    query = item.get('query', {})
    _require(isinstance(query, dict)
             and all(isinstance(key, str) and key and isinstance(value, str) and value for key, value in query.items())
             and isinstance(item.get('anchor', ''), str), f'{location}的链接参数无效')
    try:
        url = reverse(item['route'], query=query)
    except NoReverseMatch as error:
        raise ImproperlyConfigured(f'「说」专题数据异常：{location}的路由不存在') from error
    if item.get('anchor'):
        url += '#' + item['anchor']
    return {**item, 'url': url}


def prepare_topic(data):
    from .speaking_quiz import prepare_quiz
    from .speaking_relay import prepare_relay

    _require(isinstance(data, dict), '主课格式有误')
    photos = _photos(json.loads(PHOTO_PATH.read_text(encoding='utf-8')))
    sources = _list(data.get('sources'), '参考资料')
    _require(all(_fields(row, 'label', 'url') and row['url'].startswith('https://') for row in sources),
             '参考资料需要标题和链接')
    phrases = [_phrase(row) for row in _list(data.get('phrases'), '常用说法')]
    _require({item['id'] for item in phrases} == set(WORDS)
             and len({item['en'].lower() for item in phrases}) == len(phrases), '常用说法需覆盖四词且不重复')
    pairs = _pairs(data.get('pairs'), photos)
    anchors = {f'word-{word}' for word in WORDS} | {f'pair-{key}' for key in PAIRS}
    quiz = prepare_quiz(photos)
    _require(all(q['target'] in anchors for q in quiz['questions']), '回看目标不存在')
    return {
        'scenes': _scenes(data.get('scenes'), photos),
        'words': {'cards': _cards(data.get('cards'), photos)},
        'pairs': {'items': pairs}, 'phrases': phrases, 'reading': _reading(data.get('reading'), photos),
        'sources': sources, 'photos': photos, 'relay': prepare_relay(photos), 'quiz': quiz,
        'links': [_link(link, '相关学习') for link in _list(data.get('links'), '相关学习')],
    }


@lru_cache(maxsize=1)
def load_topic():
    with DATA_PATH.open(encoding='utf-8') as source:
        return prepare_topic(json.load(source))


@require_safe
def index(request):
    return render(request, 'english_speaking/index.html', {**load_topic(), 'study_area': 'english'})
