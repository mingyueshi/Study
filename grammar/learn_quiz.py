"""从教与学的角色、练习的动作和得到的信息辨别四个动词。"""
import json

from django.core.exceptions import ImproperlyConfigured

from . import verb_quiz
from .learn import DATA_PATH as TOPIC_PATH
from .learn import FAMILY, PAIRS, VERB

DATA_PATH = TOPIC_PATH.with_name('english-learn-quiz.json')


def _check_options(name, options):
    families = {FAMILY[option.lower()] for option in options}
    if len(families) < 2:
        raise ImproperlyConfigured(f'{name} 至少要比较两种动词')
    # 说学语言时 learn English 和 study English 都能成立，留给对照和听辨。
    if {'learn', 'study'} <= families:
        raise ImproperlyConfigured(f'{name} 请将 learn 和 study 分开出题')


def validate_quiz(data, photos):
    # 练习只显示画面说明，保留主课图注中的引导问题给原活动。
    illustrations = {key: {**photo, 'caption': photo['alt']} for key, photo in photos.items()}
    return verb_quiz.validate_quiz(data, illustrations, family=FAMILY, verb=VERB, pairs=PAIRS,
                                   label='「学与教」', check_options=_check_options)


def prepare_quiz(photos):
    with DATA_PATH.open(encoding='utf-8') as source:
        return validate_quiz(json.load(source), photos)
