"""根据要保留的部分和成品形状辨析备菜动作。"""
import json

from django.core.exceptions import ImproperlyConfigured

from . import verb_quiz
from .cutting import DATA_PATH as TOPIC_PATH
from .cutting import FAMILY, FORMS, PAIRS, VERB

DATA_PATH = TOPIC_PATH.with_name('english-cut-quiz.json')


def _check_options(name, options):
    forms = {word.lower() for word in options}
    if len({FAMILY[word] for word in forms}) < 2:
        raise ImproperlyConfigured(f'{name} 至少要比较两种动作')
    # cut 可泛指多种切法。cut 原形和过去式同形，两种位置都要检查。
    for action in ('slice', 'chop', 'dice'):
        if any(a in forms and b in forms for a, b in zip(FORMS['cut'], FORMS[action])):
            raise ImproperlyConfigured(f'{name} 请将 cut 和 {action} 的同类词形分开出题')


def validate_quiz(data, photos):
    illustrations = {key: {**photo, 'caption': photo['alt']} for key, photo in photos.items()}
    quiz = verb_quiz.validate_quiz(data, illustrations, family=FAMILY, verb=VERB, pairs=PAIRS,
                                   label='「切片、切块、切丁」', check_options=_check_options)
    questions = quiz['questions']
    answers = {q['answer'].lower() for q in questions if q['kind'] != 'listen'}
    if answers != set(FAMILY):
        raise ImproperlyConfigured('切法练习的填空和改错要覆盖全部词形')
    images = [q['photo'] for q in questions if q['image']]
    if len(set(images)) != len(images):
        raise ImproperlyConfigured('切法练习的改错和听辨应使用不同的照片')
    return quiz


def prepare_quiz(photos):
    with DATA_PATH.open(encoding='utf-8') as source:
        return validate_quiz(json.load(source), photos)
