"""英语专题开篇速查与课外对照。词形、词义和例句由各课选取。"""
import re

from django.core.exceptions import ImproperlyConfigured


_SYLLABLE = r'(?:[a-zæðŋθ\u0250-\u02af]ː?)+'
_IPA = re.compile(rf'[ˈˌ]?{_SYLLABLE}(?:[.ˈˌ]{_SYLLABLE})*')


def _chinese(value):
    return isinstance(value, str) and re.search(r'[\u4e00-\u9fff]', value)


def _example_valid(item):
    return (isinstance(item, dict) and isinstance(item.get('en'), str)
            and re.search(r'[a-zA-Z]', item['en']) and _chinese(item.get('zh')))


def overview_row(info, word, *, pos, example=None, key=None):
    if not (isinstance(info, dict) and isinstance(info.get('ipa'), str)
            and len(info['ipa'].split(' ')) == len(word.split())
            and all(_IPA.fullmatch(part) for part in info['ipa'].split(' '))
            and _chinese(info.get('meaning')) and _chinese(info.get('usage')) and _chinese(pos)):
        raise ImproperlyConfigured(f'{word} 的概览需要美式音标、词性、中文释义和用法')
    if example is None:
        example = info.get('example')
    if not _example_valid(example):
        raise ImproperlyConfigured(f'{word} 的概览需要中英文示例')
    return {'id': key or word, 'word': word, 'pos': pos, 'ipa': info['ipa'],
            'meaning': info['meaning'], 'usage': info['usage'], 'example': example}


def prepare_extensions(items):
    """每组用两句可点读的双语例句展示用法差异。"""
    if not isinstance(items, list) or not items:
        raise ImproperlyConfigured('进阶拓展需要至少一组对照')
    for item in items:
        if not (isinstance(item, dict) and _chinese(item.get('title')) and _chinese(item.get('text'))):
            raise ImproperlyConfigured('进阶拓展缺少标题或讲解')
        examples = item.get('examples')
        if not (isinstance(examples, list) and len(examples) == 2 and all(map(_example_valid, examples))
                and examples[0]['en'] != examples[1]['en']):
            raise ImproperlyConfigured('进阶拓展每组需要两个不同的双语例句')
    return items
