"""从付款人、收款人和商品三个角度复述同一笔买卖。"""
import json
from functools import lru_cache
from pathlib import Path
from string import Formatter

from django.shortcuts import render
from django.urls import reverse
from django.views.decorators.http import require_safe

from .verb_topic import VerbTopic

DATA_PATH = Path(__file__).resolve().parents[1] / 'content_sources' / 'english-buy.json'
PHOTO_PATH = DATA_PATH.with_name('english-buy-photos.json')
FORMS = {
    'buy': ('buy', 'buys', 'bought', 'buying'),
    'sell': ('sell', 'sells', 'sold', 'selling'),
    'pay': ('pay', 'pays', 'paid', 'paying'),
    'cost': ('cost', 'costs', 'cost', 'costing'),
    'spend': ('spend', 'spends', 'spent', 'spending'),
}
PAIRS = {
    'trade': ('buy', 'sell'), 'for': ('buy', 'pay'), 'price': ('pay', 'cost'),
    'money': ('pay', 'spend'), 'subject': ('cost', 'spend'), 'time': ('spend', 'spend'),
}
TOPIC = VerbTopic('同一笔买卖怎么说', DATA_PATH, FORMS, PAIRS)
WORDS, FAMILY, VERB = tuple(FORMS), TOPIC.family, TOPIC.verb
NUMBERS = ('zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen '
           'fifteen sixteen seventeen eighteen').split()
PEOPLE = {'Mia': '米娅', 'Ben': '本'}
COUNTS = (1, 2, 3)
BOOKS = {
    'farmer': ('4b-u1', 'We bought them from a local farmer.'),
    'fair': ('4b-u5', 'What shall we sell at the school fair?'),
}


def _slots(value):
    try:
        parts = list(Formatter().parse(value))
    except ValueError:
        TOPIC.require(False, '小摊例句中有未配对的括号')
    TOPIC.require(all(not spec and not conversion for _, _, spec, conversion in parts), '小摊只用简单占位符')
    return sorted(key for _, key, _, _ in parts if key is not None)


def _patterns(lines):
    # 检查主语和信息是否齐全，再展开商品、人物与金额。
    endings = {
        'buy': ('buyer', 'goods seller'), 'sell': ('seller', 'goods buyer'),
        'pay': ('buyer', 'seller amount item'), 'cost': ('product', 'buyer amount'),
        'spend': ('buyer', 'amount item'),
    }
    TOPIC.require(isinstance(lines, dict) and set(lines) == set(WORDS), '需要五种复述句')
    for verb, (subject, rest) in endings.items():
        row = lines[verb]
        expected = ['goods' if key in ('product', 'item') else key for key in [subject, *rest.split()]]
        TOPIC.require(TOPIC.fields(row, 'before', 'word', 'after', 'zh') and row['word'] == FORMS[verb][2]
                      and row['before'] == '{' + subject + '} ' and _slots(row['after']) == sorted(rest.split())
                      and _slots(row['zh']) == sorted(expected), f'{verb} 的人物、商品或金额不符')
    return lines


def _deal(lines, product, count, buyer, seller):
    price = product['price'] * count
    name = product['id'] if count == 1 else product['plural']
    goods = product['article'] + ' ' + name if count == 1 else NUMBERS[count] + ' ' + name
    en = {'buyer': buyer, 'seller': seller, 'amount': NUMBERS[price] + ' yuan',
          'goods': goods, 'item': 'the ' + name, 'product': 'The ' + name}
    zh = {'buyer': PEOPLE[buyer], 'seller': PEOPLE[seller], 'amount': f'{price} 元',
          'goods': '一两三'[count - 1] + product['unit'] + product['label']}
    sentences = []
    for word in WORDS:
        row = lines[word]
        sentences.append(TOPIC.sentence({
            'before': row['before'].format(**en), 'word': row['word'],
            'after': row['after'].format(**en), 'zh': row['zh'].format(**zh),
        }, word))
    return {'buyer': buyer, 'seller': seller, 'goods': zh['goods'], 'amount': zh['amount'], 'lines': sentences}


def _trade(data, photos):
    TOPIC.require(TOPIC.fields(data, 'intro', 'tip'), '小摊缺少操作说明')
    products = TOPIC.list(data.get('products'), '商品')
    TOPIC.require([row.get('id') for row in products] == ['notebook', 'pencil', 'apple'], '小摊需要三种商品')
    patterns = _patterns(data.get('lines'))
    cases = {}
    shelf = []
    for row in products:
        key = row['id']
        TOPIC.require(TOPIC.fields(row, 'label', 'unit', 'plural', 'article')
                      and row['article'] == ('an' if key == 'apple' else 'a') and row['plural'] == key + 's'
                      and type(row.get('price')) is int and 0 < row['price'] * max(COUNTS) < len(NUMBERS),
                      f'{key} 的单价、量词、冠词或复数有误')
        shelf.append({**row, 'photo': TOPIC.photo(key, photos, '小摊')})
        for count in COUNTS:
            for buyer, seller in (('Mia', 'Ben'), ('Ben', 'Mia')):
                cases[f'{key}-{count}-{buyer}'] = _deal(patterns, row, count, buyer, seller)
    tasks = TOPIC.list(data.get('tasks'), '听句摆摊')
    goals = []
    for task in tasks:
        case, verb = task.get('case'), task.get('verb')
        TOPIC.require(TOPIC.fields(task, 'case', 'verb', 'hint') and case in cases and verb in WORDS,
                      '听句摆摊需指向有效交易和动词')
        line = cases[case]['lines'][WORDS.index(verb)]
        TOPIC.require(sum(line['en'] == deal['lines'][WORDS.index(verb)]['en'] for deal in cases.values()) == 1,
                      '听句摆摊的交易必须唯一')
        goals.append({**task, 'line': line})
    TOPIC.require(len({task['case'] for task in goals}) == len(goals) == 3, '请设置三笔不同的听辨交易')
    return {**data, 'products': shelf, 'counts': COUNTS, 'cases': cases, 'goals': goals,
            'initial': cases['notebook-1-Mia'], 'reverse': cases['notebook-1-Ben']}


def _reading(data):
    items = TOPIC.list(data, '关联对话')
    TOPIC.require(tuple(row.get('id') for row in items) == (*BOOKS, 'shopping'), '需要两张词卡和购物对话')
    prepared = []
    for row in items:
        key = row['id']
        TOPIC.require(TOPIC.fields(row, 'title', 'question', 'tip'), '关联对话缺少提示')
        if key in BOOKS:
            unit, text = BOOKS[key]
            TOPIC.require(TOPIC.fields(row, 'anchor') and row['anchor'].startswith('w-'), '缺少词卡锚点')
            example = TOPIC.sentence(row.get('example'), key)
            TOPIC.require(example['en'] == text, f'{key} 需要保留词卡原句')
            url = reverse('collection', kwargs={'code': 'primary-english-second'}, fragment=row['anchor'],
                          query={'unit': unit, 'tab': 'words'})
            link = {'label': '看词卡', 'url': url}
        else:
            TOPIC.require(TOPIC.fields(row, 'en', 'zh') and row['en'] == "Here's your change. Four yuan.",
                          '需要保留购物对话中的找零原句')
            example = {'en': row['en'], 'zh': row['zh'], 'word': row['en'], 'family': 'pay'}
            link = {'label': '读对话', 'url': reverse('phrases', query={'scenario': 'u-shopping'}, fragment='phrase-groups')}
        prepared.append({**row, 'example': example, 'link': link})
    return prepared


def prepare_topic(data):
    from .buy_quiz import prepare_quiz
    from .buy_receipt import prepare_receipt

    topic = TOPIC.prepare(data, PHOTO_PATH, prepare_quiz)
    topic['quiz']['key'] = 'buy-quiz'
    trade = _trade(data.get('trade'), topic['photos'])
    receipt = prepare_receipt(topic['photos'])
    prices = {item['id']: item['price'] for item in trade['products']}
    TOPIC.require(all(item['price'] == prices[item['id']] for item in receipt['items']),
                  '小摊和小票中同一商品的单价不一致')
    return {**topic, 'overview_title': '五词速查', 'words_title': '五个词的用法',
            'trade': trade, 'receipt': receipt, 'reading': _reading(data.get('reading'))}


@lru_cache(maxsize=1)
def load_topic():
    return prepare_topic(json.loads(DATA_PATH.read_text(encoding='utf-8')))


@require_safe
def index(request):
    return render(request, 'english_buy/index.html', {**load_topic(), 'study_area': 'english'})
