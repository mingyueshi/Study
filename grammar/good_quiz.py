"""比较「好」的句法位置、固定搭配和语气，保留每个错项自己的提示。"""
import json

from django.core.exceptions import ImproperlyConfigured

from . import verb_quiz
from .good import DATA_PATH as TOPIC_PATH
from .good import FAMILY, PAIRS, WORD

DATA_PATH = TOPIC_PATH.with_name('english-good-quiz.json')
# 同根副词可作干扰项。完整例句仍用 WORD 校验，答案只考本课的五个词。
OPTIONS = {**FAMILY, 'nicely': 'nice', 'finely': 'fine', 'greatly': 'great'}


def _check_options(name, options):
    if len({option[0].isupper() for option in options}) != 1:
        raise ImproperlyConfigured(f'{name} 不能用首字母大小写暗示答案')


def validate_quiz(data, photos):
    illustrations = {key: {**photo, 'caption': photo['alt']} for key, photo in photos.items()}
    quiz = verb_quiz.validate_quiz(data, illustrations, family=OPTIONS, verb=WORD, pairs=PAIRS,
                                   label='「英语里怎样说好」', check_options=_check_options)
    questions = quiz['questions']
    for question in questions:
        if question['kind'] != 'listen' and question['answer'].lower() != question['family']:
            raise ImproperlyConfigured(f'{question["id"]} 应把目标词放在空位中')
    images = [q['photo'] for q in questions if q['image']]
    if len(images) != len(set(images)):
        raise ImproperlyConfigured('说「好」的改错和听辨应使用不同的照片')
    return quiz


def prepare_quiz(photos):
    with DATA_PATH.open(encoding='utf-8') as source:
        return validate_quiz(json.load(source), photos)
