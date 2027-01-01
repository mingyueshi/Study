"""独立写词。听写复用原课音标与辨析，题干来自单独编写的语境。"""
import json
import re

from django.conf import settings
from django.core.exceptions import ImproperlyConfigured

from .families import load_spelling_root
from .tree_lessons import lesson_root
from .tree_practice import chinese, lesson, lookup, require, sentence_question

SOURCE = settings.BASE_DIR / 'content_sources' / 'word-recall-audio.json'
RECALL_MODES = {'audio': '听音写词', 'image': '看图写词', 'definition': '看释义写词', 'family': '家谱填词'}


def build_audio_questions(data):
    require(isinstance(data, dict) and set(data) == {'schema_version', 'questions', 'notes'}
            and isinstance(data['notes'], dict)
            and type(data['schema_version']) is int and data['schema_version'] == 1
            and isinstance(data['questions'], list) and data['questions'],
            '听音写词版本或题目列表')
    groups = {group['id']: group for group in [
        *lesson_root('contrast')['children'], *load_spelling_root()['children'],
    ]}
    homophones = {w['en'] for group in groups.values() if group.get('kind') == 'homophone' for w in group['words']}
    sentences = {w['example']['en'].casefold() for group in groups.values() for w in group['words'] if 'example' in w}
    seen, questions, notes = set(), [], data['notes']
    for branch, note in notes.items():
        require(lookup(groups, branch, '听写辨析').get('kind') == 'homophone' and chinese(note),
                f'同音词辨析：{branch}')
    for row in data['questions']:
        require(isinstance(row, dict) and set(row) == {'word', 'branch', 'sentence', 'prompt', 'hint'},
                '听音写词字段')
        branch, en = row['branch'], row['word']
        group = lookup(groups, branch, '听音写词分组')
        items = {w['en']: w for w in group['words']}
        w = lookup(items, en, '听音写词目标')
        require(en not in seen, f'听写目标重复：{en}')
        seen.add(en)
        skill = group.get('kind', 'spelling')
        require(en not in homophones or skill == 'homophone', f'同音词应听语境：{en}')
        if skill == 'spelling':
            root = 'spelling'
            note = f"{w['stem']} + {w['ending']} → {en}。末尾的 {w['ending']} 在这里读 {group['ipa']}。"
        else:
            root = 'contrast'
            peer = next(item for key, item in items.items() if key != en)
            if skill == 'vowel' and {peer['sound'], w['sound']} in ({'ɪ', 'iː'}, {'ʊ', 'uː'}):
                skill = 'long-short'
            note = f"对照 {peer['en']} {peer['ipa']}（{peer['zh']}）。{notes.get(branch, group['hint'])}"
        explanation = f"{en} {w['ipa']}（{w['zh']}）。{note}"
        require(chinese(row['hint']) and en not in re.sub('[^a-z]', '', row['hint'].lower())
                and not any(re.search(rf'(?<![a-z]){key}(?![a-z])', row['hint'], re.I) for key in items),
                f'听写提示提前给出本组单词：{en}')
        q = sentence_question('recall', row, [en], explanation, lesson(root, branch=branch, word=en), ipa=w['ipa'])
        sentence = q['speech'].casefold()
        require(sentence not in sentences, f'重复听写语境：{en}')
        sentences.add(sentence)
        q.update(choices=[], recall_mode='audio', skill=skill)
        questions.append(q)
    require(notes.keys() <= {row['branch'] for row in data['questions']}, '未使用的听写辨析')
    return questions


def get_audio_questions():
    try:
        data = json.loads(SOURCE.read_text(encoding='utf-8'))
    except (OSError, ValueError) as exc:
        raise ImproperlyConfigured(f'无法读取听写课程 {SOURCE.name}') from exc
    return build_audio_questions(data)


def get_recall_questions(previous):
    from .tree_recall_clues import get_clue_questions
    from .tree_recall_extra import get_extra_recall_questions
    from .tree_recall_family import get_family_questions
    from .tree_recall_gaps import get_gap_questions

    sentences = {q['speech'].casefold() for q in previous if '___' in q['target']}
    questions = [*get_audio_questions(), *get_clue_questions(), *get_family_questions()]
    questions.extend(get_extra_recall_questions())
    questions.extend(get_gap_questions())
    for q in questions:
        require(q['recall_mode'] in RECALL_MODES and not q['choices'] and q['answer'] == q['word'],
                f"独立写词作答方式：{q['id']}")
        if q['target']:
            sentence = q['speech'].casefold()
            require(sentence not in sentences, f"独立写词重复语境：{q['word']}")
            sentences.add(sentence)
    return questions
