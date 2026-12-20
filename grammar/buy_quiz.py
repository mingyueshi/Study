"""从买卖双方、金额和时间辨别购物用语。"""
import json
from collections import Counter

from django.core.exceptions import ImproperlyConfigured

from . import verb_quiz
from .buying import DATA_PATH as TOPIC_PATH
from .buying import FAMILY, FORMS, PAIRS, VERB

DATA_PATH = TOPIC_PATH.with_name('english-buy-quiz.json')


def _check_options(name, options):
    if len({FAMILY[word.lower()] for word in options}) < 2:
        raise ImproperlyConfigured(f'{name} 至少要比较两种购物动词')


def validate_quiz(data, photos):
    # 练习只展示实景说明，主课图注可能提示该选什么动词。
    illustrations = {key: {**photo, 'caption': photo['alt']} for key, photo in photos.items()}
    quiz = verb_quiz.validate_quiz(data, illustrations, family=FAMILY, verb=VERB, pairs=PAIRS,
                                   label='「同一笔买卖怎么说？」', check_options=_check_options)
    questions = quiz['questions']
    # cost 的原形和过去式拼写相同，需分别安排题目。
    required = Counter(form for forms in FORMS.values() for form in forms)
    answers = Counter(q['answer'].lower() for q in questions if q['kind'] != 'listen')
    if required - answers:
        raise ImproperlyConfigured('购物练习的填空和改错要覆盖全部词形，cost 至少出现两次')
    images = [q['photo'] for q in questions if q['image']]
    if len(set(images)) != len(images):
        raise ImproperlyConfigured('购物练习的改错和听辨题应使用不同的照片')
    return quiz


def prepare_quiz(photos):
    with DATA_PATH.open(encoding='utf-8') as source:
        return validate_quiz(json.load(source), photos)
