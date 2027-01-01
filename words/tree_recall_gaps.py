"""为分级是小学或初中、却还没有任何练习题的词义补「看释义写词」和「家谱填词」。题源只写情境和两级提示。"""
import json
import re

from django.conf import settings
from django.core.exceptions import ImproperlyConfigured

from . import morphology
from .families import load_spelling_root
from .tree_practice import chinese, lesson, lookup, question, require
from .tree_recall_family import build_family_questions
from .tree_skills import WORD_SKILLS

SOURCE = settings.BASE_DIR / 'content_sources' / 'word-recall-gaps.json'
FIELDS = {'clue', 'hint', 'hint2'}


def definition_question(w, row, url, explanation):
    """题面给出首字母和字母数，连同两级提示也不能拼出整词。"""
    en, zh = w['en'], w['zh']
    require(chinese(row['clue']) and chinese(row['hint']) and chinese(row['hint2'])
            and len({row['clue'], row['hint'], row['hint2']}) == 3, f'补题情境与两级提示：{en}')
    prompt = f"{row['clue']}请拼出「{zh}」，以 {en[0]} 开头，共 {len(en)} 个字母。"
    visible = prompt + row['hint'] + row['hint2']
    require(en not in re.sub('[^a-z]', '', visible.casefold()), f'补题提前给出答案：{en}')
    q = question('recall', en, prompt, [], row['hint'], explanation, url, ipa=w['ipa'])
    q.update(recall_mode='definition', hint2=row['hint2'])
    return q


def build_spelling_questions(rows):
    require(isinstance(rows, list) and rows, '补题缺少题目：word')
    spelling = {w['en']: (group, w) for group in load_spelling_root()['children'] for w in group['words']}
    questions = []
    for row in rows:
        require(isinstance(row, dict) and set(row) == FIELDS | {'word'}, '补题题目字段：word')
        group, w = lookup(spelling, row['word'], '补题拼写词')
        url = lesson('spelling', branch=group['id'], word=w['en'])
        explanation = f"{w['stem']} + {w['ending']} → {w['en']} {w['ipa']}（{w['zh']}）。词尾 -{w['ending']} 读 {group['ipa']}。"
        questions.append({**definition_question(w, row, url, explanation), 'skill': 'spelling'})
    return questions


def build_morphology_questions(rows):
    require(isinstance(rows, list) and rows, '补题缺少题目：entry')
    entries = {w['id']: w for category in morphology.load_data()['categories'] for family in category['families'] for w in family['words']}
    questions = []
    for row in rows:
        require(isinstance(row, dict) and set(row) == FIELDS | {'entry'}, '补题题目字段：entry')
        w = lookup(entries, row['entry'], '补题构词卡')
        questions.append({**definition_question(w, row, lesson('morphology', entry=w['id']), f"{w['build']}（{w['zh']}）。{w['note']}"),
                          'skill': next((key for key, words in WORD_SKILLS.items() if w['en'] in words), w['id'].split('-')[0])})
    return questions


def build_gap_questions(data):
    require(isinstance(data, dict) and set(data) == {'schema_version', 'spelling', 'morphology', 'family'}
            and type(data['schema_version']) is int and data['schema_version'] == 1, '补题版本或分组')
    questions = [*build_spelling_questions(data['spelling']), *build_morphology_questions(data['morphology'])]
    questions.extend(build_family_questions({'schema_version': 1, 'questions': data['family']}))
    clues = [row['clue'] for row in (*data['spelling'], *data['morphology'])]
    require(len(set(clues)) == len(clues), '补题情境重复')
    require(len({q['word'] for q in questions}) == len(questions), '补题目标重复')
    return questions


def get_gap_questions():
    try:
        data = json.loads(SOURCE.read_text(encoding='utf-8'))
    except (OSError, ValueError) as exc:
        raise ImproperlyConfigured(f'无法读取补题课程文件 {SOURCE.name}') from exc
    return build_gap_questions(data)
