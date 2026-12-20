"""五感练习。结合感官线索、主语和时间选择合适的动词。"""
import json

from django.core.exceptions import ImproperlyConfigured

from . import verb_quiz
from .senses import DATA_PATH as TOPIC_PATH
from .senses import FAMILY, PAIRS, VERB

DATA_PATH = TOPIC_PATH.with_name('english-senses-quiz.json')


def _check_options(name, options):
    # 每题都要辨别感官，不能只靠在同一个词的几种时态间选择。
    if len({FAMILY[option.lower()] for option in options}) < 2:
        raise ImproperlyConfigured(f'{name} 至少要比较两种感官动词')


def validate_quiz(data, photos):
    # 题图只描述看得见的内容，气味、味道、声音和触感由题目或录音交代。
    illustrations = {key: {**photo, 'caption': photo['alt']} for key, photo in photos.items()}
    return verb_quiz.validate_quiz(data, illustrations, family=FAMILY, verb=VERB, pairs=PAIRS,
                                   label='「五感」', check_options=_check_options)


def prepare_quiz(photos):
    with DATA_PATH.open(encoding='utf-8') as source:
        return validate_quiz(json.load(source), photos)
