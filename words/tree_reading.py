"""短文里的单词家族。逐句中英对照，题目、回课和朗读均取自同一篇原文。"""
import json
import re
from collections import Counter
from functools import lru_cache

from django.conf import settings
from django.core.exceptions import ImproperlyConfigured

from . import pedigrees
from .tree_practice import chinese, lesson, question, require, text
from .tree_skills import SKILLS

SOURCE = settings.BASE_DIR / 'content_sources' / 'word-reading.json'
TOPICS = ('校园与学习', '家庭与生活', '自然与动物', '科学与实验', '运动与健康', '发明与探索')
PLAIN = {'en', 'zh'}
GAP = PLAIN | {'word', 'gloss', 'hint', 'reason', 'skill'}


def passage_questions(base, rows, family, title, title_zh):
    """每篇的题号按英文目标词固定，挪动原文顺序不影响历史记录。"""
    lines, questions = [], []
    for i, line in enumerate(rows, 1):
        location = f'{base} 第 {i} 句'
        require(isinstance(line, dict) and set(line) in (PLAIN, GAP), f'短文字段：{location}')
        en, zh = line['en'], line['zh']
        require(text(en) and re.fullmatch(r"[A-Z][A-Za-z0-9 ,’'\-]+[.!?]", en), f'短文英文：{location}')
        require(chinese(zh) and zh.endswith(('。', '！', '？')), f'短文译文：{location}')
        item = {'en': en, 'zh': zh, 'question': ''}
        lines.append(item)
        if 'word' not in line:
            continue
        word, gloss, hint, reason, skill = (line[k] for k in ('word', 'gloss', 'hint', 'reason', 'skill'))
        require(text(word) and word in family and word != base, f'短文家谱词：{location}')
        require(chinese(gloss) and not re.search('[a-zA-Z]', gloss), f'短文词义：{location}')
        require(chinese(hint) and chinese(reason) and text(skill) and skill in SKILLS, f'短文提示或讲解：{location}')
        require(re.findall(rf'\b{word}\b', en, re.I) == [word], f'目标词须在句中恰好出现一次：{location}')
        target = re.sub(rf'\b{word}\b', '___', en)
        url = lesson('family', branch='family-' + base, word=word)
        q = question('reading', word, f'用所给词的适当形式表示「{gloss}」。', [], hint, reason, url,
                     ipa=family[word]['ipa'], target=target, speech=en)
        q.update(base=base, passage=base, skill=skill, relatives=list(family))
        item['question'] = q['id']
        questions.append(q)
    require(len(questions) == len({q['word'] for q in questions}) == 3, f'每篇短文需要三个不同的目标词：{base}')
    # 既能按篇作答，也能在混合轮中单独遇到任一空。先答的题不能在解析里点出同篇其他答案。
    for q in questions:
        word = q['word']
        visible = [title, title_zh, *(line['zh'] for line in lines), *(other['hint'] for other in questions)]
        visible.extend(line['en'] for line in lines if line['question'] != q['id'])
        visible.extend(other['explanation'] for other in questions if other != q)
        require(not re.search(rf'(?<![a-z]){word}(?![a-z])', ' '.join(visible), re.I), f'短文提前给出答案：{word}')
    return lines, questions


def build_reading(data):
    require(isinstance(data, dict) and set(data) == {'schema_version', 'passages'}
            and data['schema_version'] == 1 and isinstance(data['passages'], list), '短文版本或结构')
    families = {tree['id']: {w['en']: w for w in tree['nodes']} for tree in pedigrees.load_data()['trees']}
    passages, questions, titles = {}, [], set()
    for row in data['passages']:
        require(isinstance(row, dict) and set(row) == {'base', 'topic', 'title', 'zh', 'lines'}, '短文字段')
        base, topic, title, zh, rows = (row[k] for k in ('base', 'topic', 'title', 'zh', 'lines'))
        require(text(base) and base in families and base not in passages, f'短文词基重复或不存在：{base}')
        require(topic in TOPICS and chinese(zh) and text(title) and re.fullmatch(r"[A-Z][A-Za-z0-9 ,’'?!\-]+", title)
                and title.casefold() not in titles, f'短文主题或标题：{base}')
        titles.add(title.casefold())
        require(isinstance(rows, list) and len(rows) >= 4, f'短文缺少上下文：{base}')
        lines, exercises = passage_questions(base, rows, families[base], title, zh)
        passages[base] = {'topic': topic, 'title': title, 'zh': zh, 'lines': lines}
        questions.extend(exercises)
    require(Counter(p['topic'] for p in passages.values()) == dict.fromkeys(TOPICS, 5), '每个主题需要五篇短文')
    require(len({q['id'] for q in questions}) == len(questions), '短文目标词重复')
    return passages, questions


@lru_cache(maxsize=1)
def load_data():
    try:
        data = json.loads(SOURCE.read_text(encoding='utf-8'))
    except (OSError, ValueError) as exc:
        raise ImproperlyConfigured(f'无法读取单词家族短文 {SOURCE.name}') from exc
    return build_reading(data)


def get_passages():
    return load_data()[0]


def get_reading_questions():
    return load_data()[1]
