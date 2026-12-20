"""从句子的主语、时间和情境分辨种下、生长、采摘与收获。"""
import json

from django.core.exceptions import ImproperlyConfigured

from . import verb_quiz
from .growing import DATA_PATH as TOPIC_PATH
from .growing import FAMILY, FORMS, PAIRS, VERB

DATA_PATH = TOPIC_PATH.with_name('english-grow-quiz.json')


def _check_options(name, options):
    forms = {word.lower() for word in options}
    if len({FAMILY[word] for word in forms}) < 2:
        raise ImproperlyConfigured(f'{name} 至少要比较两种动词')
    # 如 pick strawberries 和 harvest strawberries 都可成立，留给双句对照讲侧重点。
    for a, b in [('plant', 'grow'), ('pick', 'harvest')]:
        if any(left in forms and right in forms for left, right in zip(FORMS[a], FORMS[b])):
            raise ImproperlyConfigured(f'{name} 请将 {a} 和 {b} 的同类词形分开出题')


def validate_quiz(data, photos):
    # 练习放大照片时只描述画面，避免主课的问题暗示答案。
    illustrations = {key: {**photo, 'caption': photo['alt']} for key, photo in photos.items()}
    quiz = verb_quiz.validate_quiz(data, illustrations, family=FAMILY, verb=VERB, pairs=PAIRS,
                                   label='「从种下到收获」', check_options=_check_options)
    answers = {q['answer'].lower() for q in quiz['questions'] if q['kind'] != 'listen'}
    if answers != set(FAMILY):
        raise ImproperlyConfigured('种植和收获的填空、改错题要覆盖四个动词的全部词形')
    return quiz


def prepare_quiz(photos):
    with DATA_PATH.open(encoding='utf-8') as source:
        return validate_quiz(json.load(source), photos)
