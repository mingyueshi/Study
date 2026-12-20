"""从同一笔交易生成小票、选项和完整的点读句。"""
import json

from .buying import NUMBERS, TOPIC

DATA_PATH = TOPIC.path.with_name('english-buy-receipt.json')
ROLES = {'notebook': ('cost', 'cash', 'paid', 'time'), 'apple': ('cost', 'change', 'spent', 'time')}
ANSWERS = {'cost': 'total', 'cash': 'cash', 'paid': 'total', 'change': 'change', 'spent': 'total', 'time': 'time'}


def _question(row, values):
    role = row['id']
    answer = ANSWERS[role]
    hints = row.get('hints')
    TOPIC.require(TOPIC.fields(row, 'prompt', 'en', 'zh', 'why') and row['en'].isascii()
                  and row['en'].count('{}') == row['zh'].count('{}') == 1, f'{role} 需要一处金额或时长空格')
    # 实收与找零是额外的生活用语。其余句子各练一个目标动词。
    verbs = {'cost': 'cost', 'paid': 'paid', 'spent': 'spent', 'time': 'spent'}
    TOPIC.require(TOPIC.verb.findall(row['en'].lower()) == ([verbs[role]] if role in verbs else []),
                  f'{role} 的动词与小票问题不符')
    TOPIC.require(isinstance(hints, dict) and len(hints) == 2 and answer not in hints
                  and set(hints) <= values.keys() and all(TOPIC.text(s) for s in hints.values())
                  and len(set(hints.values())) == 2, f'{role} 需要两条不同的错项提示')
    before, after = row['en'].split('{}')
    choices = [{'id': key, 'text': values[key]['en'], 'hint': hint} for key, hint in {answer: '', **hints}.items()]
    return {**row, 'before': before, 'after': after, 'choices': choices, 'answer': answer,
            'example': {'before': before, 'after': after, 'word': values[answer]['en'],
                        'en': before + values[answer]['en'] + after, 'zh': row['zh'].replace('{}', values[answer]['zh'])}}


def _receipt(item, photos):
    key = item['id']
    TOPIC.require(TOPIC.fields(item, 'name', 'unit') and all(type(item.get(field)) is int
                  and 0 < item[field] < len(NUMBERS) for field in ('price', 'quantity', 'cash', 'minutes')),
                  f'{key} 小票需要商品、单位和正整数')
    total = item['quantity'] * item['price']
    change = item['cash'] - total
    TOPIC.require(change > 0 and change != total, f'{key} 应付、实收和找零必须不同且为正')
    amounts = {'total': total, 'cash': item['cash'], 'change': change}
    values = {k: {'en': f'{NUMBERS[n]} yuan', 'zh': f'{n} 元'} for k, n in amounts.items()}
    minutes = item['minutes']
    values['time'] = {'en': f"{NUMBERS[minutes]} minute{'s' if minutes != 1 else ''}", 'zh': f'{minutes} 分钟'}
    rows = TOPIC.list(item.get('rows'), '小票题目')
    TOPIC.require(tuple(row.get('id') for row in rows) == ROLES[key], f'{key} 需要四个对应的小票问题')
    return {**item, **amounts, 'photo': TOPIC.photo(key, photos, '购物小票'),
            'rows': [_question(row, values) for row in rows]}


def _prepare(data, photos):
    TOPIC.require(TOPIC.fields(data, 'intro', 'tip'), '小票缺少引导或小结')
    items = TOPIC.list(data.get('items'), '购物小票')
    TOPIC.require(tuple(item.get('id') for item in items) == tuple(ROLES), '需要笔记本和苹果两张小票')
    notebook, apple = [_receipt(item, photos) for item in items]
    # 对话和提示均依赖这组对照。第二次的找零恰好等于第一次的支出。
    TOPIC.require(notebook['quantity'] == 1 and apple['quantity'] == 2
                  and notebook['cash'] == apple['cash'] == notebook['minutes'] == 10
                  and notebook['total'] == apple['change'] == 6, '小票与购物对话的金额、数量或提示不符')
    return {**data, 'items': [notebook, apple], 'total': sum(len(item['rows']) for item in items)}


def prepare_receipt(photos):
    with DATA_PATH.open(encoding='utf-8') as source:
        return _prepare(json.load(source), photos)
