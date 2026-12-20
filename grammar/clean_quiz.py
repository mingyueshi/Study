"""从任务、工具和时间线索分辨整理、清洁和具体做法。"""
import json

from django.core.exceptions import ImproperlyConfigured

from . import verb_quiz
from .cleaning import DATA_PATH as TOPIC_PATH
from .cleaning import FAMILY, FORMS, PAIRS, VERB

DATA_PATH = TOPIC_PATH.with_name('english-clean-quiz.json')


def _check_options(name, options):
    forms = {word.lower() for word in options}
    if len({FAMILY[word] for word in forms}) < 2:
        raise ImproperlyConfigured(f'{name} 至少要比较两种动词')
    # clean 和具体做法可能都能描述同一个动作，如 clean / wipe the table。
    for action in ('wash', 'wipe', 'sweep'):
        if any(general in forms and specific in forms for general, specific in zip(FORMS['clean'], FORMS[action])):
            raise ImproperlyConfigured(f'{name} 请将 clean 和 {action} 的同类词形分开出题')


def validate_quiz(data, photos):
    illustrations = {key: {**photo, 'caption': photo['alt']} for key, photo in photos.items()}
    quiz = verb_quiz.validate_quiz(data, illustrations, family=FAMILY, verb=VERB, pairs=PAIRS,
                                   label='「整理和清洁」', check_options=_check_options)
    answers = {q['answer'].lower() for q in quiz['questions'] if q['kind'] != 'listen'}
    if answers != set(FAMILY):
        raise ImproperlyConfigured('整理和清洁的填空、改错题要覆盖五个动词的全部词形')
    return quiz


def prepare_quiz(photos):
    with DATA_PATH.open(encoding='utf-8') as source:
        return validate_quiz(json.load(source), photos)
