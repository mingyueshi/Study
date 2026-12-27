"""语境写词。先用新句独立作答，答后再从同一义项回到各张课程地图。"""
import json
import re
from collections import defaultdict
from urllib.parse import parse_qs, urlsplit

from django.conf import settings
from django.core.exceptions import ImproperlyConfigured
from django.templatetags.static import static

from . import morphology, pedigrees
from .compounds import get_compounds
from .families import load_spelling_root
from .tree_lessons import lesson_root
from .tree_mastery import MAPS, map_units, word_key
from .tree_practice import answer_mode, chinese, lesson, lookup, question, require, text

USAGE_MODES = {'family': '跨课共用词', 'spelling': '拼写家族', 'morphology': '词根词缀', 'base': '家谱词基',
               'contrast': '拼读辨析', 'compound': '复合词工坊'}
# 新句接在原题之后。补充题和原题共用分组与题号规则。
FOLLOW_UP = ('spelling-extra', 'morphology-extra', 'contrast', 'compound')
SOURCES = {source: settings.BASE_DIR / 'content_sources' / f'word-usage-{source}.json'
           for source in ('family', 'spelling', 'morphology', 'base', *FOLLOW_UP)}
FIELDS = {'word', 'ref', 'sentence', 'prompt', 'cue', 'hint', 'reason'}


def build_usage_questions(sources, previous):
    """题号不依赖题序或主入口。用三张图的义项键排除同形异义的回课链接。"""
    sentences = {q['speech'].casefold() for q in previous}
    lessons = defaultdict(dict)
    for root in MAPS:
        for unit in map_units(root).values():
            for card in unit['cards']:
                lessons[card['key']][card['lesson']] = unit['label']
    families = {tree['id']: {w['en']: w for w in tree['nodes']} for tree in pedigrees.load_data()['trees']}
    spelling = {group['id']: {w['en']: w for w in group['words']} for group in load_spelling_root()['children']}
    entries = {w['id']: w for category in morphology.load_data()['categories']
               for group in category['families'] for w in group['words']}
    pairs = {g['id']: g for g in lesson_root('contrast')['children']}
    contrast_lessons = defaultdict(dict)
    for group in pairs.values():
        for w in group['words']:
            url = lesson('contrast', branch=group['id'], word=w['en'])
            contrast_lessons[word_key(w['en'], 'contrast')][url] = '拼读辨析 · ' + group['zh']
            sentences.add(w['example']['en'].casefold())
    spellings = defaultdict(set)
    pictures = {}
    for q in previous:
        if answer_mode(q) == 'spell':
            root = parse_qs(urlsplit(q['url']).query)['root'][0]
            spellings[root, q['word']].add(q['url'])
            if root == 'compound' and q.get('recall_mode') == 'image':
                pictures[q['word']] = q
    sentences.update(w['example']['en'].casefold() for w in get_compounds())
    sentences.update(w['example']['en'].casefold() for nodes in families.values() for w in nodes.values())
    sentences.update(w['example']['en'].casefold() for w in entries.values())

    questions, seen = [], set()
    for source, data in sources.items():
        require(source in SOURCES and isinstance(data, dict) and set(data) == {'schema_version', 'questions'}
                and type(data['schema_version']) is int and data['schema_version'] == 1
                and isinstance(data['questions'], list) and data['questions'], '语境写词来源、版本或题目列表')
        # 分组只控制选题。词基与跨课词都以家谱定位，词义和题号仍取原课来源。
        mode = source.removesuffix('-extra')
        root = 'family' if mode == 'base' else mode
        for row in data['questions']:
            require(isinstance(row, dict) and set(row) in (FIELDS, FIELDS | {'scene', 'alt'})
                    and all(text(value) for value in row.values()), '语境写词字段')
            word, ref, sentence = row['word'], row['ref'], row['sentence']
            require(mode != 'base' or word == ref, f'语境写词需使用词基本身：{word}')
            key = word_key(word, root)
            links = lessons.get(key, {})
            if source in FOLLOW_UP:
                require((root, word) in spellings, f'换句练习缺少对应的拼写题：{word}')
                links = {**links, **contrast_lessons.get(key, {})}
            if root == 'compound':
                require(word == ref and set(row) == FIELDS, f'复合词应沿用看图写词的原图和词条：{word}')
                picture = lookup(pictures, ref, '语境写词工坊插图')
                links = {**links, picture['url']: '复合词工坊 · ' + word}
            require(links and key not in seen, f'语境写词原课缺失或义项重复：{key}')
            seen.add(key)
            require(re.fullmatch(r"[A-Z][A-Za-z ,’'\-]+[.?!]", sentence)
                    and re.findall(rf'\b{word}\b', sentence, re.I) == [word]
                    and sentence.casefold() not in sentences, f'语境写词需新句且只含一次目标词：{word}')
            sentences.add(sentence.casefold())
            target = re.sub(rf'\b{word}\b', '___', sentence)
            require(word not in target.lower(), f'挖空后仍有目标词：{word}')
            cue = row['cue']
            pattern = re.compile(rf'\b{re.escape(cue)}\b')
            hits = list(pattern.finditer(sentence))
            require(len(hits) == 1 and pattern.search(target), f'语境写词句中线索：{word}')
            require(all(chinese(row[field]) for field in ('prompt', 'hint', 'reason'))
                    and row['prompt'] != row['hint']
                    and all(word not in re.sub('[^a-z]', '', row[field].lower()) for field in ('prompt', 'hint')),
                    f'语境写词中文情境、提示泄题或缺少解析：{word}')

            extra = {}
            if 'scene' in row:
                scene = row['scene']
                require(re.fullmatch('[a-z]+(?:-[a-z]+)*', scene) and chinese(row['alt'])
                        and not re.search('[A-Za-z]', row['alt']) and word not in scene
                        and (settings.BASE_DIR / 'static' / 'words' / 'usage' / f'{scene}.svg').is_file(),
                        f'语境写词场景图或图注：{word}')
                extra.update(image=static(f'words/usage/{scene}.svg'), alt=row['alt'])
            if root == 'family':
                nodes = lookup(families, ref, '语境写词家谱')
                node = lookup(nodes, word, '语境写词家谱词')
                url = lesson(root, branch='family-' + ref, word=word)
                extra['relatives'] = list(nodes)
                if word != ref:
                    extra['base'] = ref
                note = node['note']
            elif root == 'spelling':
                node = lookup(lookup(spelling, ref, '语境写词拼写组'), word, '语境写词拼写词')
                url = lesson(root, branch=ref, word=word)
                note = f"{word} {node['ipa']}（{node['zh']}）。"
            elif root == 'compound':
                node = picture
                url = picture['url']
                extra.update(image=picture['image'], alt=picture['alt'])
                note = picture['explanation']
            elif root == 'contrast':
                group = lookup(pairs, ref, '语境写词辨析组')
                node = lookup({w['en']: w for w in group['words']}, word, '语境写词辨析词')
                url = lesson(root, branch=ref, word=word)
                require(url in spellings[root, word], f'换句练习应回到听写原组：{word}')
                require(all(not re.search(rf"\b{w['en']}\b", target, re.I) for w in group['words']),
                        f'语境写词题面包含辨析词：{word}')
                extra['sound_pair'] = [{field: w[field] for field in ('en', 'ipa', 'zh', 'example')}
                                       for w in group['words']]
                note = group['hint']
            else:
                node = lookup(entries, ref, '语境写词构词卡')
                url = lesson(root, entry=ref)
                note = f"{node['build']}（{node['zh']}）。"
                # 构词式展示原词块，遇到双写、去尾或大小写变化时也解释中间这一步。
                if re.sub('[^A-Za-z]', '', node['build'].partition('→')[0]) != word:
                    note += node['note']
            require(url in links, f'语境写词原课义项不符：{word}')
            q = question('usage', word, row['prompt'], [], row['hint'], row['reason'] + note,
                         url, ipa=node['ipa'], target=target, speech=sentence)
            q.update(id=f'usage-{root}-{word}', usage_mode=mode, skill='usage', cue=cue,
                     cue_start=hits[0].start(), **extra)
            if len(links) > 1:
                q['more_lessons'] = [{'label': label, 'url': link} for link, label in links.items()
                                     if link != url]
            questions.append(q)
    return questions


def get_usage_questions(previous):
    sources = {}
    for mode, path in SOURCES.items():
        try:
            sources[mode] = json.loads(path.read_text(encoding='utf-8'))
        except (OSError, ValueError) as exc:
            raise ImproperlyConfigured(f'无法读取语境写词课程 {path.name}') from exc
    return build_usage_questions(sources, previous)
