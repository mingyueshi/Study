"""比较做任务、做出成品、搭建和创作时使用的动词。"""
import json

from django.core.exceptions import ImproperlyConfigured

from . import verb_quiz
from .making import DATA_PATH as TOPIC_PATH
from .making import FAMILY, FORMS, PAIRS, VERB

DATA_PATH = TOPIC_PATH.with_name('english-make-quiz.json')


def _check_options(name, options):
    forms = {option.lower() for option in options}
    if len({FAMILY[form] for form in forms}) < 2:
        raise ImproperlyConfigured(f'{name} 至少要比较两种动词')
    # 如 make / build a model ship 都能成立。同一词形位置的近义表达留给对照和听辨。
    for alternatives in zip(FORMS['make'], FORMS['build'], FORMS['create']):
        if len(forms.intersection(alternatives)) > 1:
            raise ImproperlyConfigured(f'{name} 请将 make、build 和 create 的同类词形分开出题')


def validate_quiz(data, photos):
    # 主课图注可能包含目标词，练习改用只描述画面的替代文字。
    illustrations = {key: {**photo, 'caption': photo['alt']} for key, photo in photos.items()}
    return verb_quiz.validate_quiz(data, illustrations, family=FAMILY, verb=VERB, pairs=PAIRS,
                                   label='「做和创造」', check_options=_check_options)


def prepare_quiz(photos):
    with DATA_PATH.open(encoding='utf-8') as source:
        return validate_quiz(json.load(source), photos)
