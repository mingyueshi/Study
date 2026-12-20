"""开、关与上锁。用动作前后的变化辨别门窗和电器的说法。"""
import json
import re

from django.core.exceptions import ImproperlyConfigured

from . import verb_quiz
from .opening import DATA_PATH as TOPIC_PATH
from .opening import FAMILY, PAIRS, VERB

DATA_PATH = TOPIC_PATH.with_name('english-open-quiz.json')


def _check_options(name, options):
    if len({FAMILY[word.lower()] for word in options}) < 2:
        raise ImproperlyConfigured(f'{name} 至少要比较两种动作')


def validate_quiz(data, photos):
    # 图注可能给出动词提示，改错和听辨只保留实景说明。
    illustrations = {key: {**photo, 'caption': photo['alt']} for key, photo in photos.items()}
    quiz = verb_quiz.validate_quiz(data, illustrations, family=FAMILY, verb=VERB, pairs=PAIRS,
                                   label='「关上门就锁好了吗？」', check_options=_check_options)
    questions = quiz['questions']
    answers = {q['answer'].lower() for q in questions if q['kind'] != 'listen'}
    if answers != set(FAMILY):
        raise ImproperlyConfigured('开关练习的填空和改错要覆盖全部词形')
    images = [q['photo'] for q in questions if q['image']]
    if len(set(images)) != len(images):
        raise ImproperlyConfigured('开关练习的改错和听辨应使用不同的照片')
    # 本组短语的两个词相邻，后接名词宾语。代词插入短语中间的练习由语序活动单独处理。
    for q in questions:
        if re.search(r'\bturn(?:s|ed|ing)? (?:on|off) (?:it|them)\b', q['sentence'], re.I):
            raise ImproperlyConfigured(f"{q['id']} 的代词应放在 turn 和 on 或 off 之间")
    return quiz


def prepare_quiz(photos):
    with DATA_PATH.open(encoding='utf-8') as source:
        return validate_quiz(json.load(source), photos)
