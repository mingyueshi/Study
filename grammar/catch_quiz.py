"""从出发地、目的地和到站先后顺序辨别赶车用语。"""
import json

from django.core.exceptions import ImproperlyConfigured

from . import verb_quiz
from .catching import DATA_PATH as TOPIC_PATH
from .catching import FAMILY, PAIRS, VERB

DATA_PATH = TOPIC_PATH.with_name('english-catch-quiz.json')


def _check_options(name, options):
    if len({FAMILY[word.lower()] for word in options}) < 2:
        raise ImproperlyConfigured(f'{name} 至少要比较两种出行动词')


def validate_quiz(data, photos):
    # 车站实景只交代环境，不用主课的引导问题暗示答案。
    illustrations = {key: {**photo, 'caption': photo['alt']} for key, photo in photos.items()}
    quiz = verb_quiz.validate_quiz(data, illustrations, family=FAMILY, verb=VERB, pairs=PAIRS,
                                   label='「赶上这班车了吗？」', check_options=_check_options)
    questions = quiz['questions']
    answers = {q['answer'].lower() for q in questions if q['kind'] != 'listen'}
    if answers != set(FAMILY):
        raise ImproperlyConfigured('赶车练习的填空、改错题要覆盖五个动词的全部词形')
    images = [q['photo'] for q in questions if q['image']]
    if len(set(images)) != len(images):
        raise ImproperlyConfigured('赶车练习的改错和听辨题应使用不同的照片')
    return quiz


def prepare_quiz(photos):
    with DATA_PATH.open(encoding='utf-8') as source:
        return validate_quiz(json.load(source), photos)
