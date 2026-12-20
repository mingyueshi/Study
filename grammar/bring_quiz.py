"""「拿」的练习。方向、拿着走和往返是观察同一件事的不同角度。"""
import json

from django.core.exceptions import ImproperlyConfigured

from . import verb_quiz
from .bring import DATA_PATH as TOPIC_PATH
from .bring import FAMILY, PAIRS, VERB

DATA_PATH = TOPIC_PATH.with_name('english-bring-quiz.json')


def _check_options(name, options):
    # 在取东西的请求中 bring 和 fetch 都可能成立。拿去某处也可能同时是 take 和 carry。
    families = {FAMILY[option.lower()] for option in options}
    for a, b in (('bring', 'fetch'), ('take', 'carry')):
        if {a, b} <= families:
            raise ImproperlyConfigured(f'{name} 不要把 {a} 和 {b} 放在同一道单选题里')


def validate_quiz(data, photos):
    return verb_quiz.validate_quiz(data, photos, family=FAMILY, verb=VERB, pairs=PAIRS,
                                   label='「拿」', check_options=_check_options)


def prepare_quiz(photos):
    with DATA_PATH.open(encoding='utf-8') as source:
        return validate_quiz(json.load(source), photos)
