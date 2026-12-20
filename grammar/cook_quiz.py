"""从食物所在的位置、加热方式和句子结构辨析厨房用语。"""
import json

from django.core.exceptions import ImproperlyConfigured

from . import verb_quiz
from .cooking import DATA_PATH as TOPIC_PATH
from .cooking import FAMILY, FORMS, PAIRS, VERB

DATA_PATH = TOPIC_PATH.with_name('english-cook-quiz.json')


def _check_options(name, options):
    forms = {word.lower() for word in options}
    verbs = {FAMILY[word] for word in forms}
    if len(verbs) < 2:
        raise ImproperlyConfigured(f'{name} 至少要比较两种动词')
    # I cooked the potatoes. 和 I boiled the potatoes. 可以描述同一件事。
    if 'cook' in verbs:
        for method in verbs - {'cook'}:
            if any(a in forms and b in forms for a, b in zip(FORMS['cook'], FORMS[method])):
                raise ImproperlyConfigured(f'{name} 请将 cook 和 {method} 的同类词形分开出题')


def validate_quiz(data, photos):
    illustrations = {key: {**photo, 'caption': photo['alt']} for key, photo in photos.items()}
    quiz = verb_quiz.validate_quiz(data, illustrations, family=FAMILY, verb=VERB, pairs=PAIRS,
                                   label='「厨房里的英语」', check_options=_check_options)
    answers = {q['answer'].lower() for q in quiz['questions'] if q['kind'] != 'listen'}
    if answers != set(FAMILY):
        raise ImproperlyConfigured('厨房练习的填空、改错题要覆盖五个动词的全部词形')
    return quiz


def prepare_quiz(photos):
    with DATA_PATH.open(encoding='utf-8') as source:
        return validate_quiz(json.load(source), photos)
