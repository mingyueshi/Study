"""从路径、朝向和停留位置辨别五个指路动词。"""
import json

from django.core.exceptions import ImproperlyConfigured

from . import verb_quiz
from .directions import DATA_PATH as TOPIC_PATH
from .directions import FAMILY, PAIRS, VERB

DATA_PATH = TOPIC_PATH.with_name('english-directions-quiz.json')


def _check_options(name, options):
    if len({FAMILY[word.lower()] for word in options}) < 2:
        raise ImproperlyConfigured(f'{name} 至少要比较两种指路动词')


def validate_quiz(data, photos):
    # 实景只交代地点，路线和人物的行动由题干或听辨句说明。
    illustrations = {key: {**photo, 'caption': photo['alt']} for key, photo in photos.items()}
    quiz = verb_quiz.validate_quiz(data, illustrations, family=FAMILY, verb=VERB, pairs=PAIRS,
                                   label='「听懂路线，学会指路」', check_options=_check_options)
    answers = {q['answer'].lower() for q in quiz['questions'] if q['kind'] != 'listen'}
    if answers != set(FAMILY):
        raise ImproperlyConfigured('指路练习的填空、改错题要覆盖五个动词的全部词形')
    return quiz


def prepare_quiz(photos):
    with DATA_PATH.open(encoding='utf-8') as source:
        return validate_quiz(json.load(source), photos)
