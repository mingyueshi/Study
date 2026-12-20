"""don't、didn't、not、no 都是「不」：说「不」的词怎么分工，直接读取内容源，只讲解、点读和页面内即时反馈。"""
import json
import re
from functools import lru_cache
from pathlib import Path

from django.core.exceptions import ImproperlyConfigured, ValidationError
from django.core.validators import validate_slug
from django.shortcuts import render
from django.urls import NoReverseMatch, reverse
from django.views.decorators.http import require_safe

from .negation_builder import prepare_builder
from .word_overview import overview_row, prepare_extensions

DATA_PATH = Path(__file__).resolve().parents[1] / 'content_sources' / 'english-negation.json'
PHOTO_PATH = DATA_PATH.with_name('english-negation-photos.json')
# 四个主角的卡片和画面 ID 不带撇号，写法单独列。
WORDS = ('dont', 'didnt', 'not', 'no')
SPELLING = {'dont': "don't", 'didnt': "didn't", 'not': 'not', 'no': 'no'}
POS = {'dont': '助动词否定缩写', 'didnt': '助动词否定缩写', 'not': 'adv. 副词', 'no': '限定词、感叹词'}
VIEWS = ('not', 'dont', 'didnt', 'no')
# 句子里算作「说不」的词形，以及它属于哪个主角；缩写的完整形式。
FAMILY = {
    "don't": 'dont', "doesn't": 'dont', "didn't": 'didnt',
    'not': 'not', "isn't": 'not', "aren't": 'not', "wasn't": 'not', "weren't": 'not', "can't": 'not', 'cannot': 'not',
    'no': 'no',
}
FULL = {"don't": 'do not', "doesn't": 'does not', "didn't": 'did not', "isn't": 'is not', "aren't": 'are not',
        "wasn't": 'was not', "weren't": 'were not', "can't": 'cannot'}
NEGATION = re.compile(r"(?<![A-Za-z])(?:" + '|'.join(re.escape(form) for form in FAMILY) + r")(?![A-Za-z])",
                      re.IGNORECASE)


def _require(condition, message):
    if not condition:
        raise ImproperlyConfigured(f'「不」专题数据异常：{message}')


def _text(value):
    return isinstance(value, str) and bool(value.strip())


def _fields(item, *keys):
    return isinstance(item, dict) and all(_text(item.get(key)) for key in keys)


def _list(value, location, minimum=1):
    _require(isinstance(value, list) and len(value) >= minimum and all(isinstance(item, dict) for item in value),
             f'{location} 缺内容')
    return value


def _claim_id(item_id, used):
    try:
        validate_slug(item_id)
    except ValidationError as error:
        raise ImproperlyConfigured(f'「不」专题数据异常：{item_id} 不是有效锚点') from error
    _require(item_id not in used, f'{item_id} 锚点重复')
    used.add(item_id)


def _negators(text):
    """一句话里说「不」的词形，按整词计：know 里的 no、note 里的 not 都不算。"""
    return [match.group(0).lower() for match in NEGATION.finditer(text)]


def _sentence(item, location):
    """例句拆成 before、word、after 便于高亮；拼出的整句供朗读，整句只出现高亮的这一个说「不」的词形。"""
    _require(isinstance(item, dict) and isinstance(item.get('before'), str) and isinstance(item.get('after'), str)
             and _text(item.get('word')) and _text(item.get('zh')), f'{location}的例句不完整')
    sentence = item['before'] + item['word'] + item['after']
    form = item['word'].lower()
    _require(sentence.isascii() and sentence == sentence.strip() and '  ' not in sentence
             and sentence.count(item['word']) == 1 and form in FAMILY and _negators(sentence) == [form],
             f'{location}的例句有误：整句只能出现高亮的这一个说「不」的词形')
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
        src = 'english_negation/photos/' + item['file']
        _require((DATA_PATH.parents[1] / 'static' / src).is_file(), f'照片 {key} 不存在')
        photos[key] = {**item, 'src': src, 'id': key}
    return photos


def _photo(key, photos, location):
    _require(_text(key) and key in photos, f'{location}没有对应照片')
    return photos[key]


def _card(card, word_id, photos):
    location = f'四个词的 {SPELLING[word_id]} 卡'
    _require(isinstance(card, dict) and card.get('id') == word_id and card.get('word') == SPELLING[word_id]
             and _fields(card, 'label', 'rule') and _fields(card.get('wrong'), 'bad', 'good'),
             f'{location}缺提法、规则或常见错误')
    examples = [_sentence(item, f'{location} 第 {index} 句')
                for index, item in enumerate(_list(card.get('examples'), location, 3), 1)]
    _require(all(example['family'] == word_id for example in examples)
             and [FAMILY[form] for form in _negators(card['wrong']['good'])] == [word_id],
             f'{location}的例句和正确说法都应用 {SPELLING[word_id]}')
    return {**card, 'examples': examples, 'photo': _photo(card.get('photo'), photos, location)}


def _cards(items, photos):
    cards = _list(items, '四个词', len(WORDS))
    _require([card.get('id') for card in cards] == list(WORDS),
             f'四个词的几张卡需依次是 {"、".join(SPELLING.values())}')
    return [_card(card, word_id, photos) for card, word_id in zip(cards, WORDS)]


def _overview(cards, pairs):
    # 保留主语和时间线索，避免把 didn't 本身理解成“昨天”。
    examples = {(pair['id'], side['sentence']['word'].lower()): side['sentence']
                for pair in pairs for side in pair['sides']}
    rows = []
    for card in cards:
        key, word = card['id'], card['word']
        info = card.get('overview')
        _require(_fields(info, 'pair') and (info['pair'], word) in examples, f'{word} 的概览应引用对应的对照例句')
        row = overview_row(info, word, pos=POS[key], example=examples[info['pair'], word], key=key)
        if word in FULL:
            row['usage'] = f'{FULL[word]} 的缩写，{row["usage"]}'
        rows.append(row)
    return rows


def _phrase(item, location):
    _require(_fields(item, 'id', 'en', 'zh') and item['id'] in WORDS and item['en'].isascii()
             and item['en'] == item['en'].strip() and [FAMILY[form] for form in _negators(item['en'])] == [item['id']],
             f'{location}的说法应只用它自己这一个说「不」的词形')
    return item


def _pair(item, used, photos):
    _require(_fields(item, 'id', 'title', 'tip', 'label'), '对照缺 ID、标题或分辨方法')
    location = f'对照「{item["id"]}」'
    _claim_id(item['id'], used)
    sides = [{**_phrase(item.get(key), location), 'sentence': _sentence(item[key].get('sentence'), location)}
             for key in ('a', 'b')]
    # 只有人称对照同属 don't 一组，比较的是两个不同的助动词。
    if item['id'] == 'person':
        _require([s['sentence']['word'] for s in sides] == ["don't", "doesn't"]
                 and [s['id'] for s in sides] == ['dont', 'dont'], '人称对照应区分助动词 do 和 does')
    else:
        _require(sides[0]['id'] != sides[1]['id'], f'{location}两边应是不同的词')
    _require(all(side['sentence']['family'] == side['id'] and
                 _negators(side['en']) == _negators(side['sentence']['en']) for side in sides),
             f'{location}两边应是不同的词，例句和短语用同一个词')
    for side in sides:
        side['photo'] = _photo(side.get('photo'), photos, location)
    shared = sides[0]['photo'] if sides[0]['photo'] == sides[1]['photo'] else None
    return {**item, 'sides': sides, 'shared_photo': shared}


def _cups(data, pairs):
    """用同一组对照生成首屏填空和讲解，避免相同句子维护两次。"""
    pair = next((item for item in pairs if item['id'] == 'no-not'), None)
    _require(pair and _fields(data, 'title', 'prompt'), '缺少杯子对照')
    rows = _list(data.get('items'), '杯子对照', 2)
    _require(len(rows) == 2 and [s['photo']['id'] for s in pair['sides']] == ['empty', 'milk'],
             '杯子对照应依次展示空杯和牛奶')
    items = []
    for row, side, answer in zip(rows, pair['sides'], ('no', 'not')):
        _require(_fields(row, 'ask', 'zh', 'reply', 'hint', 'why') and row['ask'].isascii()
                 and row['ask'].endswith('?') and row['reply'].startswith('No, ')
                 and row['reply'].isascii() and side['sentence']['word'] == answer,
                 '杯子问答应包含英文问句、简答、中文提示及对应的否定词')
        items.append({**row, 'photo': side['photo'], 'sentence': side['sentence']})
    return {**data, 'items': items}


def _reading(data, photos):
    _require(_fields(data, 'title', 'prompt'), '缺少课文说明')
    lines = _list(data.get('lines'), '课文对话', 3)
    _require([row.get('role') for row in lines] == ['小鸡', '小鸡', '公鸡']
             and all(_fields(row, 'role', 'en', 'zh', 'tip') and row['en'].isascii() for row in lines)
             and [_negators(row['en']) for row in lines] == [['no', 'not'], ['no'], ["don't"]],
             '课文对话应保留小鸡和公鸡的三句原文')
    return {**data, 'photo': _photo(data.get('photo'), photos, '课文对话')}


def _signs(rows, photos):
    rows = _list(rows, '标牌', 3)
    _require([row.get('photo') for row in rows] == ['parking', 'swimming', 'photos'],
             '标牌需要禁止停车、游泳和拍照三幅实景')
    result = []
    for row in rows:
        label = _sentence(row.get('label'), '标牌')
        request = _sentence(row.get('request'), '口头提醒')
        _require(label['word'] == 'No' and request['word'] == "Don't", '标牌和提醒应分别用 No 和 Don’t')
        result.append({'photo': _photo(row['photo'], photos, '标牌'), 'label': label, 'request': request})
    return result


def _replies(rows):
    rows = _list(rows, '问喜好与待客', 2)
    _require(len(rows) == 2 and all(
        _fields(row, 'ask', 'reply', 'zh', 'meaning') and row['ask'].endswith('?')
        and row['ask'].isascii() and row['reply'].isascii() and row['reply'].startswith('No, ')
        for row in rows
    ) and [_negators(row['reply']) for row in rows] == [['no', "don't"], ['no']],
        '简答应分别回应喜好和邀请')
    return rows


def _question(item, index):
    location = f'选一选第 {index} 题'
    options = item.get('options') if isinstance(item, dict) else None
    _require(_fields(item, 'en', 'clue', 'why') and isinstance(options, list) and len(options) >= 2
             and all(isinstance(option, str) and option.isascii() and option.strip() == option and option
                     for option in options)
             and len(options) == len(set(options)) and item.get('answer') in options
             and re.search(r'[\u4e00-\u9fff]', item['clue']),
             f'{location}缺题干、提示或解析，或选项重复、答案不在选项里')
    _require(item['en'].count('___') == 1, f'{location}应只有一个空')
    before, after = item['en'].split('___')
    sentence = before + item['answer'] + after
    # 空可以填说「不」的词，也可以填它后面的动词原形；填好后整句恰好有一个。
    _require(sentence.isascii() and sentence == sentence.strip() and len(_negators(sentence)) == 1,
             f'{location}填上答案后，整句应只有一个说「不」的词')
    return {**item, 'sentence': sentence, 'blank': (before, after)}


def _link(item, location):
    _require(_fields(item, 'route', 'label'), f'{location}的链接不完整')
    query = item.get('query', {})
    _require(isinstance(query, dict)
             and all(isinstance(key, str) and key and isinstance(value, str) and value for key, value in query.items())
             and isinstance(item.get('anchor', ''), str), f'{location}的链接参数无效')
    try:
        url = reverse(item['route'], query=query)
    except NoReverseMatch as error:
        raise ImproperlyConfigured(f'「不」专题数据异常：{location}的路由不存在') from error
    if item.get('anchor'):
        url += '#' + item['anchor']
    return {**item, 'url': url}


def prepare_topic(data):
    from .negation_quiz import prepare_quiz

    _require(isinstance(data, dict), '内容文件必须是对象')
    photos = _photos(json.loads(PHOTO_PATH.read_text(encoding='utf-8')))
    sources = data.get('sources')
    _require(isinstance(sources, dict) and sources and all(
        _fields(source, 'label', 'url') and source['url'].startswith('https://') for source in sources.values()
    ), '来源资料或链接无效')
    observe = data.get('observe')
    _require(_fields(observe, 'title', 'prompt', 'takeaway'), '观察缺标题、提示或结论')
    examples = [_sentence(item, f'观察 第 {index} 句')
                for index, item in enumerate(_list(observe.get('examples'), '观察', len(VIEWS)), 1)]
    _require([example.get('view') for example in examples] == list(VIEWS)
             and [example['family'] for example in examples] == list(VIEWS)
             and all(_text(example.get('gist')) and _text(example.get('caption')) for example in examples),
             "观察的四句需依次用 not、don't、didn't、no，画面也依次对应，并配有提示和图的说明")
    words = data.get('words')
    _require(_fields(words, 'title', 'intro'), '四个词一节缺标题或说明')
    forms = data.get('forms')
    _require(_fields(forms, 'title', 'intro', 'note'), '拆开看一节缺标题、说明或提醒')
    form_items = forms.get('items')
    _require(isinstance(form_items, list) and form_items and all(
        isinstance(item, dict) and item.get('short') in FULL and item.get('full') == FULL[item['short']]
        and _text(item.get('who')) for item in form_items
    ), '拆开看的说法应是一个缩写、它的完整形式和用在谁身上')
    _require([item['short'] for item in form_items] == list(FULL),
             f'拆开看的顺序需固定，依次是 {"、".join(FULL)}')
    phrases = data.get('phrases')
    _require(_fields(phrases, 'title', 'intro'), '常用说法缺标题或说明')
    phrase_items = [_phrase(item, f'常用说法 第 {index} 条')
                    for index, item in enumerate(_list(phrases.get('items'), '常用说法', len(WORDS)), 1)]
    _require({item['id'] for item in phrase_items} == set(WORDS), f'常用说法应覆盖 {"、".join(SPELLING.values())}')
    pairs = data.get('pairs')
    _require(_fields(pairs, 'title', 'intro'), '对照一节缺标题或说明')
    used = {'overview', 'cups', 'observe', 'words', 'builder', 'forms', 'phrases', 'pairs', 'quiz', 'reading',
            'notes', 'extensions'}
    pair_items = [_pair(item, used, photos) for item in _list(pairs.get('items'), '易混对照', 2)]
    quiz = data.get('quiz')
    _require(_fields(quiz, 'title', 'intro'), '选一选缺标题或说明')
    questions = [_question(item, index)
                 for index, item in enumerate(_list(quiz.get('questions'), '选一选', 4), 1)]
    _require({FAMILY[form] for question in questions for form in _negators(question['sentence'])} == set(WORDS),
             f'选一选应考到 {"、".join(SPELLING.values())}')
    notes = []
    for note in _list(data.get('notes'), '提醒', 2):
        _require(_fields(note, 'id', 'title', 'text'), '提醒缺 ID、标题或正文')
        _claim_id(note['id'], used)
        replies = _replies(note.get('replies')) if note['id'] == 'answer-no' else []
        notes.append({**note, 'replies': replies,
                      'link': _link(note['link'], f'提醒「{note["id"]}」') if 'link' in note else None})
    practice = prepare_quiz({**quiz, 'questions': questions}, photos)
    anchors = {f'word-{word}' for word in WORDS} | {f'pair-{pair["id"]}' for pair in pair_items}
    _require(all(q['target'] in anchors for q in practice['questions']), '回看目标不存在')
    cards = _cards(words.get('cards'), photos)
    return {
        'sources': list(sources.values()),
        'photos': photos,
        'overview': _overview(cards, pair_items),
        'extensions': prepare_extensions(data.get('extensions')),
        'cups': _cups(data.get('cups'), pair_items),
        'observe': {**observe, 'examples': examples},
        'words': {**words, 'cards': cards},
        'builder': prepare_builder(photos),
        # stem 是缩写里 n't 前面的部分，页面把 n't 标出来，说明它都来自 not。
        'forms': {**forms, 'items': [{**item, 'family': FAMILY[item['short']], 'stem': item['short'][:-3]}
                                     for item in form_items]},
        'phrases': {**phrases, 'items': phrase_items},
        'pairs': {**pairs, 'items': pair_items},
        'quiz': practice,
        'reading': _reading(data.get('reading'), photos),
        'signs': _signs(data.get('signs'), photos),
        'notes': notes,
        'links': [_link(link, '相关学习') for link in _list(data.get('links'), '相关学习')],
    }


@lru_cache(maxsize=1)
def load_topic():
    with DATA_PATH.open(encoding='utf-8') as source:
        return prepare_topic(json.load(source))


@require_safe
def index(request):
    return render(request, 'english_negation/index.html', {**load_topic(), 'study_area': 'english'})
