"""看清是哪种物质，比较变化前后再选动词。"""
import json

from django.core.exceptions import ImproperlyConfigured

from . import verb_quiz
from .melting import DATA_PATH as TOPIC_PATH
from .melting import FAMILY, PAIRS, VERB

DATA_PATH = TOPIC_PATH.with_name('english-melt-quiz.json')


def _check_options(name, options):
    if len({FAMILY[word.lower()] for word in options}) < 2:
        raise ImproperlyConfigured(f'{name} 至少要比较两种变化')


def validate_quiz(data, photos):
    # 练习只展示实景说明，主课图注可能提示应选的动词。
    illustrations = {key: {**photo, 'caption': photo['alt']} for key, photo in photos.items()}
    quiz = verb_quiz.validate_quiz(data, illustrations, family=FAMILY, verb=VERB, pairs=PAIRS,
                                   label='「冰和盐“化了”都用 melt 吗？」', check_options=_check_options)
    questions = quiz['questions']
    answers = {q['answer'].lower() for q in questions if q['kind'] != 'listen'}
    if answers != set(FAMILY):
        raise ImproperlyConfigured('冰和盐练习的填空和改错要覆盖全部词形')
    images = [q['photo'] for q in questions if q['image']]
    if len(set(images)) != len(images):
        raise ImproperlyConfigured('冰和盐练习的改错和听辨应使用不同的照片')
    return quiz


def prepare_quiz(photos):
    with DATA_PATH.open(encoding='utf-8') as source:
        return validate_quiz(json.load(source), photos)
