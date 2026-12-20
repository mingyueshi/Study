"""从比赛项目、对手、分差和时间判断比赛用语。"""
import json

from django.core.exceptions import ImproperlyConfigured

from . import verb_quiz
from .winning import DATA_PATH as TOPIC_PATH
from .winning import FAMILY, PAIRS, VERB

DATA_PATH = TOPIC_PATH.with_name('english-win-quiz.json')


def _check_options(name, options):
    if len({FAMILY[word.lower()] for word in options}) < 2:
        raise ImproperlyConfigured(f'{name} 至少要比较两种动词')


def validate_quiz(data, photos):
    # 图片只提供场景，模拟比分来自题干，保留原图注给主课。
    illustrations = {key: {**photo, 'caption': photo['alt']} for key, photo in photos.items()}
    quiz = verb_quiz.validate_quiz(data, illustrations, family=FAMILY, verb=VERB, pairs=PAIRS,
                                   label='「比赛胜负」', check_options=_check_options)
    # beat 原形和过去式同形，按拼写检查十五种形式，不按四词各四种的总数判断。
    answers = {q['answer'].lower() for q in quiz['questions'] if q['kind'] != 'listen'}
    if answers != set(FAMILY):
        raise ImproperlyConfigured('比赛填空和改错要覆盖四个动词的全部词形')
    return quiz


def prepare_quiz(photos):
    with DATA_PATH.open(encoding='utf-8') as source:
        return validate_quiz(json.load(source), photos)
