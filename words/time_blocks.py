"""时间分块：校验人工编排的主题页，只随页面提供，不建学习目标。
已有词按拼写回到场景词卡或教材词卡，新词连同音标和释义写在文件里。"""
import copy
import json
import re
from functools import lru_cache

from django.conf import settings
from django.core.exceptions import ImproperlyConfigured

SOURCE = settings.BASE_DIR / 'content_sources' / 'scene-english' / 'time-blocks.json'
TOPIC_FIELDS = {'id', 'zh', 'blocks'}
BLOCK_FIELDS = {'id', 'zh', 'emoji', 'note', 'sections', 'scenes', 'counterparts'}
SECTION_FIELDS = {'label', 'words', 'phrases', 'pairs'}
WORD_FIELDS = {'en', 'ipa', 'zh', 'emoji'}
PHRASE_FIELDS = {'en', 'zh', 'form'}
SLUG = r'[a-z]+(?:-[a-z]+)*'


def require(condition, message):
    if not condition:
        raise ImproperlyConfigured(f'时间分块数据异常：{message}')


def text(value):
    return isinstance(value, str) and bool(value.strip()) and not re.search(r'[<>"\r\n]', value)


def han(value):
    return text(value) and re.search(r'[\u4e00-\u9fff]', value) is not None


def slug(value, message):
    require(isinstance(value, str) and re.fullmatch(SLUG, value) is not None, message)
    return value


def validate_word(word, message):
    if isinstance(word, str):
        require(re.fullmatch(r"[A-Za-z]+(?:[-' ][A-Za-z]+)*", word) is not None, f'已有词的拼写：{message}')
        return
    require(isinstance(word, dict) and {'en', 'ipa', 'zh'} <= set(word) <= WORD_FIELDS, f'新词的格式：{message}')
    require(isinstance(word['en'], str) and re.fullmatch(SLUG, word['en']) is not None, f'新词的拼写：{message}')
    require(isinstance(word['ipa'], str) and re.fullmatch(r'/[^/\s<>"]+/', word['ipa']) is not None, f'新词的音标：{message}')
    require(han(word['zh']), f'新词的释义：{message}')
    if 'emoji' in word:
        require(text(word['emoji']) and len(word['emoji']) <= 10, f'新词的图示：{message}')


def validate(data):
    require(isinstance(data, dict) and data.get('schema_version') == 1, '版本')
    topics = data.get('topics')
    require(isinstance(topics, list) and topics, '缺少主题')
    topic_ids, block_ids = set(), set()
    for topic in topics:
        require(isinstance(topic, dict) and set(topic) == TOPIC_FIELDS, '主题的字段')
        tid = slug(topic['id'], f'主题 ID：{topic["id"]}')
        require(tid not in topic_ids, f'主题 ID 重复：{tid}')
        topic_ids.add(tid)
        require(han(topic['zh']), f'主题名称：{tid}')
        blocks = topic['blocks']
        require(isinstance(blocks, list) and blocks, f'主题至少一个分块：{tid}')
        for block in blocks:
            require(isinstance(block, dict) and set(block) == BLOCK_FIELDS, f'分块的字段：{tid}')
            bid = slug(block['id'], f'分块 ID：{block["id"]}')
            require(bid.startswith(tid + '-') and bid not in block_ids, f'分块 ID 无效或重复：{bid}')
            block_ids.add(bid)
            for field in ('zh', 'emoji', 'note'):
                require(text(block[field]), f'分块 {bid} 的 {field}')
            for field, prefix in (('scenes', 'u-'), ('counterparts', '')):
                values = block[field]
                require(isinstance(values, list) and all(isinstance(v, str) and re.fullmatch(prefix + SLUG, v) for v in values)
                        and len(values) == len(set(values)), f'分块 {bid} 的 {field}')
            sections = block['sections']
            require(isinstance(sections, list) and sections, f'分块至少一个小节：{bid}')
            spellings = set()
            for index, section in enumerate(sections, 1):
                label = f'{bid} 第 {index} 节'
                require(isinstance(section, dict) and {'label', 'words', 'phrases'} <= set(section) <= SECTION_FIELDS,
                        f'小节的字段：{label}')
                require(han(section['label']), f'小节名称：{label}')
                words, phrases = section['words'], section['phrases']
                require(isinstance(words, list) and isinstance(phrases, list) and (words or phrases), f'小节至少有词或表达：{label}')
                for word in words:
                    validate_word(word, label)
                    spelling = word.lower() if isinstance(word, str) else word['en'].lower()
                    require(spelling not in spellings, f'同一个词在分块里出现多次：{bid} {spelling}')
                    spellings.add(spelling)
                for phrase in phrases:
                    require(isinstance(phrase, dict) and {'en', 'zh'} <= set(phrase) <= PHRASE_FIELDS, f'表达的格式：{label}')
                    require(text(phrase['en']) and re.search(r'[A-Za-z]', phrase['en']) is not None, f'表达的英文：{label}')
                    require(han(phrase['zh']), f'表达的中文：{label}')
                    require('form' not in phrase or text(phrase['form']), f'表达的标记：{label}')
                if section.get('pairs'):
                    require(words and len(words) == len(phrases), f'逐词对应的词和表达数量不同：{label}')


@lru_cache(maxsize=1)
def load_topics():
    data = json.loads(SOURCE.read_text(encoding='utf-8'))
    validate(data)
    from .counterparts import load_groups
    known = {group['id'] for group in load_groups()}
    for topic in data['topics']:
        for block in topic['blocks']:
            require(set(block['counterparts']) <= known, f'对应组不存在：{block["id"]}')
    return data['topics']


def owned_scenes():
    """分块页里列出的场景；它们不再在侧栏重复出现。"""
    return frozenset(code for topic in load_topics() for block in topic['blocks'] for code in block['scenes'])


def sidebar_blocks():
    """侧栏各主题下的分块入口，顺序即展示顺序。"""
    return copy.deepcopy({topic['zh']: [{'id': block['id'], 'zh': block['zh'], 'emoji': block['emoji']}
                                       for block in topic['blocks']] for topic in load_topics()})


def resolve(word, cards):
    """已有词回到同拼写的词卡；找不到或同形不同义时留空，不按拼写猜义。"""
    if not isinstance(word, str):
        return {**copy.deepcopy(word), 'card': None}
    card = cards.get(word.lower())
    if not card:
        return None
    return {'en': card['en'], 'ipa': card.get('ipa', ''), 'zh': card.get('zh', ''), 'emoji': card.get('emoji', ''),
            'card': card['id']}


def unambiguous(cards):
    """按拼写归组后只留释义一致的词头；同一个拼写下有不同释义的不进索引。"""
    grouped = {}
    for card in cards:
        grouped.setdefault(card['en'].lower(), []).append(card)
    return {spelling: rows[0] for spelling, rows in grouped.items() if len({row.get('zh') for row in rows}) == 1}


def attach(state, books):
    """给页面补上分块。场景词优先，教材词卡在 books 里；找不到的已有词不显示。"""
    cards = unambiguous(state['words'] + list(books.values()))
    scenes = {unit['code']: unit['id'] for unit in state['scenarios']}
    state['blocks'] = [{'id': topic['id'], 'zh': topic['zh'], 'blocks': [
        {**copy.deepcopy(block),
         'sections': [{**copy.deepcopy(section),
                       'words': [resolved for resolved in (resolve(word, cards) for word in section['words']) if resolved]}
                      for section in block['sections']],
         'scenes': [scenes[code] for code in block['scenes'] if code in scenes]}
        for block in topic['blocks']]} for topic in load_topics()]
