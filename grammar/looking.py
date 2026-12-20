"""look、see、watch 都是「看」：六个「看」的动词直接读取内容源，只讲解、点读和页面内即时反馈。"""
import json
import re
from functools import lru_cache
from pathlib import Path

from django.core.exceptions import ImproperlyConfigured, ValidationError
from django.core.validators import validate_slug
from django.shortcuts import render
from django.urls import NoReverseMatch, reverse
from django.views.decorators.http import require_safe

from .looking_growth import prepare_growth
from .looking_quiz import prepare_quiz
from .word_overview import overview_row, prepare_extensions

DATA_PATH = Path(__file__).resolve().parents[1] / 'content_sources' / 'english-looking.json'
PHOTO_PATH = DATA_PATH.with_name('english-looking-photos.json')
FIND_IDS = ('bird', 'butterfly', 'frog')
# 每个「看」的动词及其词形；read 的过去式和原形同形，不重复列。
VERBS = {
    'look': ('look', 'looks', 'looked', 'looking'),
    'see': ('see', 'sees', 'saw', 'seen', 'seeing'),
    'watch': ('watch', 'watches', 'watched', 'watching'),
    'read': ('read', 'reads', 'reading'),
    'visit': ('visit', 'visits', 'visited', 'visiting'),
    'stare': ('stare', 'stares', 'stared', 'staring'),
}
MAIN_VERBS = ('look', 'see', 'watch')
MORE_VERBS = ('read', 'visit', 'stare')
VIEWS = ('look', 'see', 'watch', 'stare')
FORM_OF = {form: verb for verb, forms in VERBS.items() for form in forms}
WORD = re.compile(r'[a-z]+', re.IGNORECASE)


def _require(condition, message):
    if not condition:
        raise ImproperlyConfigured(f'「看」专题数据异常：{message}')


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
        raise ImproperlyConfigured(f'「看」专题数据异常：{item_id} 不是有效锚点') from error
    _require(item_id not in used, f'{item_id} 锚点重复')
    used.add(item_id)


def _mentions(text):
    """一句话里出现的「看」，按整词计：返回 (动词, 词形)。"""
    return [(FORM_OF[word.lower()], word.lower()) for word in WORD.findall(text) if word.lower() in FORM_OF]


def _sentence(item, location):
    """例句拆成 before、word、after 便于高亮；拼出的整句供朗读，整句只出现高亮的这一个「看」的词形。"""
    _require(isinstance(item, dict) and isinstance(item.get('before'), str) and isinstance(item.get('after'), str)
             and _text(item.get('word')) and _text(item.get('zh')), f'{location}的例句不完整')
    sentence = item['before'] + item['word'] + item['after']
    mentions = _mentions(sentence)
    highlighted = [form for _, form in mentions if re.search(rf'\b{form}\b', item['word'], re.IGNORECASE)]
    _require(sentence.isascii() and sentence == sentence.strip() and '  ' not in sentence
             and sentence.count(item['word']) == 1 and len(mentions) == 1 and len(highlighted) == 1,
             f'{location}的例句有误：整句只能出现高亮的这一个「看」的词形')
    return {**item, 'en': sentence, 'verb': mentions[0][0]}


def _photos(manifest):
    _require(isinstance(manifest, dict) and manifest, '缺实景清单')
    photos = {}
    for key, item in manifest.items():
        _require(re.fullmatch('[a-z][a-z0-9-]*', key) and _fields(
            item, 'file', 'alt', 'caption', 'author', 'url', 'license', 'license_url'
        ) and all(item[k].startswith('https://') for k in ('url', 'license_url')), f'照片 {key} 缺少说明、来源或许可')
        _require(item['file'] == f'{key}.jpg', f'照片 {key} 文件名无效')
        src = 'english_looking/photos/' + item['file']
        _require((DATA_PATH.parents[1] / 'static' / src).is_file(), f'照片 {key} 文件不存在')
        if key in FIND_IDS:
            box = item.get('target')
            _require(isinstance(box, dict) and all(type(box.get(k)) in (float, int) and 0 <= box[k] <= 100
                                                  for k in ('x', 'y', 'w', 'h'))
                     and box['w'] > 0 and box['h'] > 0 and box['x'] + box['w'] <= 100
                     and box['y'] + box['h'] <= 100, f'照片 {key} 目标框必须在原图内')
        photos[key] = {**item, 'src': src, 'id': key}
    return photos


def _photo(key, photos, location):
    _require(_text(key) and key in photos, f'{location}引用的照片不存在')
    return photos[key]


def _find(block, photos):
    _require(_fields(block, 'title', 'intro'), '缺少找动物的标题或提示')
    scenes = _list(block.get('scenes'), '找动物')
    _require([scene.get('photo') for scene in scenes] == list(FIND_IDS), '找动物应依次为小鸟、蝴蝶、青蛙')
    result = []
    for scene in scenes:
        key = scene['photo']
        _require(_fields(scene, 'label', 'hint'), f'{key} 缺名称或线索')
        look = _sentence(scene.get('look'), key)
        see = _sentence(scene.get('see'), key)
        watch = _sentence(scene.get('watch'), key)
        _require(look['verb'] == 'look' and see['verb'] == 'see' and watch['verb'] == 'watch'
                 and all(key in WORD.findall(item['en'].lower()) for item in (see, watch)),
                 f'{key} 应配上看的动作、发现和继续观察')
        result.append({**scene, 'photo': _photo(key, photos, key), 'look': look, 'see': see, 'watch': watch})
    missed = _sentence(block.get('missed'), '还没找到')
    _require(missed['verb'] == 'see' and "can't see" in missed['en'], '还没找到应说明暂时看不见')
    return {**block, 'scenes': result, 'missed': missed}


def _card(card, verb, section, photos):
    location = f'{section}的 {verb} 卡'
    _require(isinstance(card, dict) and card.get('verb') == verb and _fields(card, 'label', 'rule')
             and _fields(card.get('wrong'), 'bad', 'good'), f'{location}缺提法、规则或常见错误')
    examples = [_sentence(item, f'{location} 第 {index} 句')
                for index, item in enumerate(_list(card.get('examples'), location, 3), 1)]
    _require(all(example['verb'] == verb for example in examples)
             and [owner for owner, _ in _mentions(card['wrong']['good']) if owner == verb],
             f'{location}的例句和正确说法都应用 {verb}')
    return {**card, 'examples': examples, 'photo': _photo(card.get('photo'), photos, location)}


def _cards(items, section, expected, photos):
    cards = _list(items, section, len(expected))
    _require([card.get('verb') for card in cards] == list(expected),
             f'{section}的几张卡需依次是 {"、".join(expected)}')
    return [_card(card, verb, section, photos) for card, verb in zip(cards, expected)]


def _overview(cards, pairs):
    phrases = {(pair['id'], side['verb']): side for pair in pairs for side in pair['sides']}
    rows = []
    for card in cards:
        verb = card['verb']
        info = card.get('overview')
        _require(_fields(info, 'pair') and (info['pair'], verb) in phrases, f'{verb} 的概览应引用对应的对照短语')
        row = overview_row({**info, 'meaning': card['label']}, verb, pos='v. 动词',
                           example=phrases[info['pair'], verb])
        if verb == 'read':
            # read 的过去式与原形同拼写，用有过去时间线索的整句点读。
            _require(_fields(info, 'past_say', 'past_zh') and info['ipa'] == 'riːd' and info.get('past_ipa') == 'red'
                     and info['past_say'].isascii() and _mentions(info['past_say']) == [('read', 'read')]
                     and 'yesterday' in WORD.findall(info['past_say'].lower())
                     and '昨天' in info['past_zh'], 'read 的过去式需要不同的读音和带昨天的双语例句')
            row.update(past=verb, past_ipa=info['past_ipa'], past_say=info['past_say'], past_zh=info['past_zh'])
        else:
            row['past'] = VERBS[verb][2]
        rows.append(row)
    return rows


def _phrase(item, location):
    _require(_fields(item, 'verb', 'en', 'zh') and item['verb'] in VERBS and item['en'].isascii()
             and item['en'] == item['en'].strip() and [owner for owner, _ in _mentions(item['en'])] == [item['verb']],
             f'{location}的说法应只含它自己这个「看」的词形')
    return item


def _pair(item, used, photos):
    _require(_fields(item, 'id', 'title', 'tip', 'label'), '对照缺 ID、标题或分辨方法')
    location = f'对照「{item["id"]}」'
    _claim_id(item['id'], used)
    sides = [{**_phrase(item.get(key), location), 'sentence': _sentence(item[key].get('sentence'), location)}
             for key in ('a', 'b')]
    _require(sides[0]['verb'] != sides[1]['verb'] and all(side['sentence']['verb'] == side['verb'] for side in sides),
             f'{location}两边应是不同的词，例句和短语用同一个词')
    for side in sides:
        side['photo'] = _photo(side.get('photo'), photos, location)
    shared = sides[0]['photo'] if sides[0]['photo'] == sides[1]['photo'] else None
    return {**item, 'sides': sides, 'shared_photo': shared}


def _question(item, index):
    location = f'选一选第 {index} 题'
    options = item.get('options') if isinstance(item, dict) else None
    _require(_fields(item, 'id', 'en', 'clue', 'why') and isinstance(options, list) and len(options) == 3
             and all(isinstance(option, str) and option.lower() in FORM_OF for option in options)
             and len(options) == len(set(map(str.lower, options))) and item.get('answer') in options,
             f'{location}缺题干、提示或解析，或选项不是「看」的词形、答案不在选项里')
    _require(item['en'].count('___') == 1, f'{location}应只有一个空')
    before, after = item['en'].split('___')
    answer = item['answer'].lower()
    sentence = before + item['answer'] + after
    _require(sentence.isascii() and _mentions(sentence) == [(FORM_OF[answer], answer)]
             and re.search(r'[\u4e00-\u9fff]', item['clue']),
             f'{location}填上答案后，整句应只出现这一个「看」的词形，提示应为中文')
    return {**item, 'sentence': sentence, 'blank': (before, after)}


def _link(item, location):
    _require(_fields(item, 'route', 'label'), f'{location}的链接不完整')
    try:
        url = reverse(item['route'])
    except NoReverseMatch as error:
        raise ImproperlyConfigured(f'「看」专题数据异常：{location}的路由不存在') from error
    # 深链接只带一种参数；锚点可另加。
    keys = [key for key in ('chapter', 'word', 'block') if key in item]
    _require(len(keys) <= 1 and all(isinstance(item.get(key), str) and item[key] for key in keys)
             and isinstance(item.get('anchor', ''), str), f'{location}的链接参数无效')
    if keys:
        url = reverse(item['route'], query={keys[0]: item[keys[0]]})
    if item.get('anchor'):
        url += '#' + item['anchor']
    return {**item, 'url': url}


def prepare_topic(data):
    _require(isinstance(data, dict), '内容文件必须是对象')
    sources = data.get('sources')
    _require(isinstance(sources, dict) and sources and all(
        _fields(source, 'label', 'url') and source['url'].startswith('https://') for source in sources.values()
    ), '来源资料或链接无效')
    photos = _photos(json.loads(PHOTO_PATH.read_text(encoding='utf-8')))
    find = _find(data.get('find'), photos)
    observe = data.get('observe')
    _require(_fields(observe, 'title', 'prompt', 'takeaway'), '观察缺标题、提示或结论')
    examples = [_sentence(item, f'观察 第 {index} 句')
                for index, item in enumerate(_list(observe.get('examples'), '观察', len(VIEWS)), 1)]
    _require([example.get('view') for example in examples] == list(VIEWS)
             and [example['verb'] for example in examples] == list(VIEWS)
             and all(_text(example.get('gist')) and _text(example.get('caption')) for example in examples),
             '观察的四句需依次用 look、see、watch、stare，目光也依次对应，并配有提示和图的说明')
    verbs = data.get('verbs')
    _require(_fields(verbs, 'title', 'intro'), '三张卡一节缺标题或说明')
    more = data.get('more')
    _require(_fields(more, 'title', 'intro'), '另外几张卡一节缺标题或说明')
    phrases = data.get('phrases')
    _require(_fields(phrases, 'title', 'intro'), '常用说法缺标题或说明')
    items = [_phrase(item, f'常用说法 第 {index} 条')
             for index, item in enumerate(_list(phrases.get('items'), '常用说法', len(VERBS)), 1)]
    _require({item['verb'] for item in items} == set(VERBS), f'常用说法应覆盖 {"、".join(VERBS)}')
    pairs = data.get('pairs')
    _require(_fields(pairs, 'title', 'intro'), '对照一节缺标题或说明')
    used = {'overview', 'extensions'}
    pair_items = [_pair(item, used, photos) for item in _list(pairs.get('items'), '易混对照', 2)]
    quiz = data.get('quiz')
    _require(_fields(quiz, 'title', 'intro'), '选一选缺标题或说明')
    questions = [_question(item, index)
                 for index, item in enumerate(_list(quiz.get('questions'), '选一选', 4), 1)]
    _require({FORM_OF[question['answer'].lower()] for question in questions} == set(VERBS),
             f'选一选的答案应覆盖 {"、".join(VERBS)}')
    notes = []
    for note in _list(data.get('notes'), '提醒', 2):
        _require(_fields(note, 'id', 'title', 'text'), '提醒缺 ID、标题或正文')
        _claim_id(note['id'], used)
        contrast = _list(note.get('compare'), f'提醒「{note["id"]}」', 2)
        notes.append({**note, 'compare': [_sentence(ex, note['id']) for ex in contrast],
                      'link': _link(note['link'], f'提醒「{note["id"]}」') if 'link' in note else None})
    main_cards = _cards(verbs.get('cards'), '三张卡', MAIN_VERBS, photos)
    more_cards = _cards(more.get('cards'), '另外三张卡', MORE_VERBS, photos)
    return {
        'sources': list(sources.values()), 'photos': photos, 'find': find,
        'overview': _overview(main_cards + more_cards, pair_items),
        'extensions': prepare_extensions(data.get('extensions')),
        'observe': {**observe, 'examples': examples},
        'verbs': {**verbs, 'cards': main_cards},
        'more': {**more, 'cards': more_cards},
        'phrases': {**phrases, 'items': items},
        'pairs': {**pairs, 'items': pair_items},
        'growth': prepare_growth(photos),
        'quiz': prepare_quiz({**quiz, 'questions': questions}, photos, VERBS),
        'notes': notes,
        'links': [_link(link, '相关学习') for link in _list(data.get('links'), '相关学习')],
    }


@lru_cache(maxsize=1)
def load_topic():
    with DATA_PATH.open(encoding='utf-8') as source:
        return prepare_topic(json.load(source))


@require_safe
def index(request):
    return render(request, 'english_looking/index.html', {**load_topic(), 'study_area': 'english'})
