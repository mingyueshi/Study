"""从目标、搜索范围和结果判断“找”的用法。"""
import json

from django.core.exceptions import ImproperlyConfigured

from . import verb_quiz
from .finding import DATA_PATH as TOPIC_PATH
from .finding import FAMILY, PAIRS, VERB

DATA_PATH = TOPIC_PATH.with_name('english-find-quiz.json')


def _check_options(name, options):
    # find 和 find out 都可以接某些信息，look for 和 search for 也有重合。
    # 单选分开出题，允许通过听辨、对照组和拼句比较它们。
    families = {FAMILY[option.lower()] for option in options}
    for a, b in [('find', 'find-out'), ('look-for', 'search')]:
        if {a, b} <= families:
            raise ImproperlyConfigured(f'{name} 请将 {a} 和 {b} 分开出题')


def validate_quiz(data, photos):
    illustrations = {key: {**photo, 'caption': photo['alt']} for key, photo in photos.items()}
    quiz = verb_quiz.validate_quiz(data, illustrations, family=FAMILY, verb=VERB, pairs=PAIRS,
                                  label='「找」', check_options=_check_options)
    for question in quiz['questions']:
        # “___ out”填 find 会让朗读和回看指向 find out，而选项只显示 find。
        if question['kind'] != 'listen' and VERB.search(question['sentence']).group() != question['answer']:
            raise ImproperlyConfigured(f'{question["id"]} 空位应覆盖整个目标动词或短语')
    return quiz


def prepare_quiz(photos):
    with DATA_PATH.open(encoding='utf-8') as source:
        return validate_quiz(json.load(source), photos)
