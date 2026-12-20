"""「说」的选词、实景改错与听辨。"""
import json

from django.core.exceptions import ImproperlyConfigured

from . import verb_quiz
from .speaking import DATA_PATH as TOPIC_PATH
from .speaking import FAMILY, PAIRS, VERB

DATA_PATH = TOPIC_PATH.with_name('english-speaking-quiz.json')


def _check_options(name, options):
    if {'talk', 'speak'} <= {FAMILY[opt.lower()] for opt in options}:
        raise ImproperlyConfigured(f'{name} 不要在单选题中同时给出 talk 和 speak')


def validate_quiz(data, photos):
    return verb_quiz.validate_quiz(data, photos, family=FAMILY, verb=VERB, pairs=PAIRS,
                                   label='「说」', check_options=_check_options)


def prepare_quiz(photos):
    with DATA_PATH.open(encoding='utf-8') as source:
        return validate_quiz(json.load(source), photos)
