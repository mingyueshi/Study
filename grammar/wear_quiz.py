"""穿衣练习。用动作前后和宾语分清穿、戴、脱及给人穿衣。"""
import json

from django.core.exceptions import ImproperlyConfigured

from . import verb_quiz
from .wear import DATA_PATH as TOPIC_PATH
from .wear import FAMILY, PAIRS, VERB

DATA_PATH = TOPIC_PATH.with_name('english-wear-quiz.json')


def _check_options(name, options):
    # 提醒别人穿戴时 Wear a hat 和 Put on a hat 都可能成立。本套单选分开出题。
    if {'put-on', 'wear'} <= {FAMILY[option.lower()] for option in options}:
        raise ImproperlyConfigured(f'{name} 请将 put on 和 wear 分开练习')


def validate_quiz(data, photos):
    # 原图注可能请学生“戴上”手套，而改错要练习“脱下”。练习里只保留画面说明。
    illustrations = {key: {**photo, 'caption': photo['alt']} for key, photo in photos.items()}
    return verb_quiz.validate_quiz(data, illustrations, family=FAMILY, verb=VERB, pairs=PAIRS,
                                   label='「穿」', check_options=_check_options)


def prepare_quiz(photos):
    with DATA_PATH.open(encoding='utf-8') as source:
        return validate_quiz(json.load(source), photos)
