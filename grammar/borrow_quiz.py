"""借还练习。四个动作各占六题，共用四词专题的作答与回看结构。"""
import json

from django.core.exceptions import ImproperlyConfigured

from . import verb_quiz
from .borrow import DATA_PATH as TOPIC_PATH
from .borrow import FAMILY, PAIRS, VERB

DATA_PATH = TOPIC_PATH.with_name('english-borrow-quiz.json')


def _check_options(name, options):
    # 约定借期时 Can I borrow / keep it for a week? 都可能成立，单选题分开练。
    if {'borrow', 'keep'} <= {FAMILY[option.lower()] for option in options}:
        raise ImproperlyConfigured(f'{name} 本组单选题把 borrow 和 keep 分开练习')


def validate_quiz(data, photos):
    return verb_quiz.validate_quiz(data, photos, family=FAMILY, verb=VERB, pairs=PAIRS,
                                   label='「借」', check_options=_check_options)


def prepare_quiz(photos):
    with DATA_PATH.open(encoding='utf-8') as source:
        return validate_quiz(json.load(source), photos)
