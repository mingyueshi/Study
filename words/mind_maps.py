"""英语单词思维导图共用一份课程和已有专题的本地实景照片。"""
import json
import re

from django.conf import settings
from django.core.exceptions import ImproperlyConfigured, ValidationError
from django.core.validators import URLValidator
from django.shortcuts import render
from django.templatetags.static import static
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_GET

SOURCE = settings.BASE_DIR / 'content_sources' / 'english-mind-maps.json'
MAP_SIZES = {
    'take': 6, 'school': 8, 'happy': 8, 'play': 6, 'sun': 6, 'water': 8,
    'light': 6, 'tree': 8, 'breakfast': 6,
    'hand': 6, 'move': 6, 'home': 8,
    'baby': 8, 'food': 8, 'shape': 8,
    'weather': 8, 'job': 8, 'rhyme': 8,
    'sea': 8, 'material': 8, 'habitat': 8,
    'body': 8, 'opposite': 8, 'tool': 8,
    'letter': 8, 'menu': 8, 'music': 8,
    'hidden': 8, 'wear': 8, 'builder': 8,
    'double': 8, 'sport': 8, 'cook': 8,
    'vowel': 8, 'travel': 8, 'change': 8,
    'silent': 8, 'group': 8, 'visit': 8,
    'join': 8, 'cover': 8, 'season': 8,
}
AUDIO_PARTNER_MAPS = {
    'letter', 'menu', 'music', 'hidden', 'wear', 'builder',
    'double', 'sport', 'cook', 'vowel', 'travel', 'change',
    'silent', 'group', 'visit', 'join', 'cover', 'season',
}
COVER_MAPS = {'body', 'opposite', 'tool'} | AUDIO_PARTNER_MAPS
CONNECT_MAPS = {'sea', 'material', 'habitat'} | COVER_MAPS
LISTEN_MAPS = {'weather', 'job', 'rhyme'} | CONNECT_MAPS
SPELLING_MAPS = {'baby', 'food', 'shape'} | LISTEN_MAPS
PARTNER_MAPS = {'hand', 'move', 'home'} | SPELLING_MAPS
PHOTO_MAPS = {'light', 'tree', 'breakfast'} | PARTNER_MAPS
ROW_PAIR_MAPS = {'sun', 'water'} | PHOTO_MAPS
QUIZ_MAPS = {'play'} | ROW_PAIR_MAPS
SCHOOL_WORDS = ('teacher', 'student', 'read', 'write', 'book', 'notebook', 'classroom', 'library')
MAP_FIELDS = ('id', 'en', 'zh', 'ipa', 'question', 'label', 'guide')
NODE_FIELDS = ('id', 'en', 'zh', 'ipa', 'group', 'hint', 'note', 'sentence', 'translation', 'photo')
PHOTO_FIELDS = ('alt', 'author', 'url', 'license', 'license_url')
KEY = r'[a-z][a-z0-9-]*'
https_url = URLValidator(schemes=['https'])


def require(condition, message):
    if not condition:
        raise ImproperlyConfigured(f'英语单词思维导图数据异常：{message}')


def check_fields(item, fields, location):
    require(isinstance(item, dict), location)
    for field in fields:
        value = item.get(field)
        require(isinstance(value, str) and value.strip() and not re.search(r'[<>\r\n]', value),
                f'{location} 的 {field}')


def check_prompt(chart, field, label):
    key = chart['id']
    check_fields(chart, (field,), key)
    cue = chart[field]
    require(re.search('[一-龥]', cue) and not re.search('[A-Za-z]', cue),
            f'{key} {label}指引需要中文，不能透露英文答案')


def read_json(path):
    try:
        return json.loads(path.read_text(encoding='utf-8'))
    except (OSError, ValueError) as exc:
        raise ImproperlyConfigured(f'无法读取英语单词思维导图课程文件 {path.name}') from exc


def resolve_photo(ref, manifests):
    require(re.fullmatch(f'{KEY}/{KEY}', ref), f'照片引用 {ref}')
    topic, key = ref.split('/')
    if topic not in manifests:
        manifests[topic] = read_json(SOURCE.with_name(f'english-{topic}-photos.json'))
    manifest = manifests[topic]
    require(isinstance(manifest, dict), f'{topic} 照片清单')
    item = manifest.get(key)
    check_fields(item, ('file', *PHOTO_FIELDS), f'照片 {ref}')
    filename = item['file']
    require(re.fullmatch(r'[a-zA-Z0-9_-]+\.(?:jpe?g|webp|png)', filename), f'照片文件名 {ref}')
    src = f'english_{topic.replace("-", "_")}/photos/{filename}'
    require((SOURCE.parents[1] / 'static' / src).is_file(), f'缺少本地照片 {src}')
    fields = PHOTO_FIELDS
    if 'author_url' in item:
        check_fields(item, ('author_url',), f'照片 {ref}')
        fields += ('author_url',)
    try:
        for field in fields:
            if field == 'url' or field.endswith('_url'):
                https_url(item[field])
    except ValidationError as exc:
        raise ImproperlyConfigured(f'思维导图照片 {ref} 的出处、署名和许可链接需要 HTTPS') from exc
    return {'src': static(src), **{field: item[field] for field in fields}}


def sentence_quiz(row, location):
    """只挖掉目标词里的指定部分，保留例句中原有的空格和标点。"""
    quiz = row.get('quiz')
    check_fields(quiz, ('answer',), f'{location} 补句')
    others = quiz.get('others')
    require(isinstance(others, list) and len(others) == 2, f'{location} 需要两个干扰项')
    answer = quiz['answer']
    options = [answer, *others]
    require(all(isinstance(text, str) and re.fullmatch(r"[a-z]+(?: [a-z]+)*", text)
                for text in options) and len(set(options)) == 3, f'{location} 需要三个不同的英文选项')
    term, sentence = row['en'], row['sentence']
    matches = list(re.finditer(r'\b' + re.escape(term) + r'\b', sentence))
    require(len(matches) == 1 and term.count(answer) == 1, f'{location} 无法唯一定位补句答案')
    start = matches[0].start() + term.index(answer)
    return {'answer': answer, 'others': others, 'before': sentence[:start], 'after': sentence[start + len(answer):]}


def validate(data):
    """检查深链接和练习依赖的节点身份，返回可直接渲染、序列化的数据。"""
    require(isinstance(data, list) and len(data) == len(MAP_SIZES), '导图数量')
    manifests, maps = {}, []
    for chart, (key, size) in zip(data, MAP_SIZES.items()):
        check_fields(chart, MAP_FIELDS, key)
        require(chart['id'] == key and chart['en'].casefold() == key, f'中心词 {key}')
        if key in PHOTO_MAPS:
            check_prompt(chart, 'photo_prompt', '看图回忆')
        if 'listen_prompt' in chart:
            require(key in LISTEN_MAPS, f'{key} 不支持听音找图')
            check_prompt(chart, 'listen_prompt', '听音找图')
        require(('audio_partner_prompt' in chart) == (key in AUDIO_PARTNER_MAPS), f'{key} 听音配对配置不符')
        if key in AUDIO_PARTNER_MAPS:
            check_prompt(chart, 'audio_partner_prompt', '听音配对')
        rows = chart.get('nodes')
        require(isinstance(rows, list) and len(rows) == size, f'{key} 需要 {size} 个分支')
        if key == 'school':
            patterns = chart.get('patterns')
            pairs = {f'{verb}-{obj}' for verb in ('read', 'write') for obj in ('book', 'notebook')}
            require(isinstance(patterns, dict) and set(patterns) == pairs, 'School 需要四种动宾搭配')
            for pair, pattern in patterns.items():
                check_fields(pattern, ('phrase', 'activity', 'explanation'), f'School {pair}')
                require(pair.split('-')[1] in pattern['phrase'].split(), f'School {pair} 缺少物品名')
        nodes, ids, words, clues, photos = [], set(), set(), set(), set()
        for index, row in enumerate(rows):
            check_fields(row, NODE_FIELDS, f'{key} 分支 {index + 1}')
            node_id, word = row['id'], row['en'].strip().casefold()
            require(re.fullmatch(KEY, node_id) and node_id not in ids, f'{key} 分支 ID 无效或重复：{node_id}')
            require(word not in words, f'{key} 重复英文选项：{word}')
            require(row['zh'].strip() not in clues, f'{key} 重复中文线索')
            require(re.search('[一-龥]', row['hint']) and not re.search('[A-Za-z]', row['hint']),
                    f'{key}/{node_id} 需要中文提示')
            if key == 'school':
                require(node_id == word == SCHOOL_WORDS[index], f'School 造句位置 {index + 1}')
            photo = resolve_photo(row['photo'], manifests)
            require(photo['url'] not in photos, f'{key} 分支照片重复')
            require(('quiz' in row) == (key in QUIZ_MAPS), f'{key}/{node_id} 补句配置不符')
            node = {**row, 'photo': photo}
            if key in QUIZ_MAPS:
                node['quiz'] = sentence_quiz(row, f'{key}/{node_id}')
            if key in SPELLING_MAPS:
                require(node['quiz']['answer'] == node['en'] and re.fullmatch('[a-z]+', node['en']),
                        f'{key}/{node_id} 自己拼写需要挖掉一个完整的英文单词')
            ids.add(node_id)
            words.add(word)
            clues.add(row['zh'].strip())
            photos.add(photo['url'])
            nodes.append(node)
        for index, node in enumerate(nodes):
            location = f"{key}/{node['id']} 找搭档"
            require(('compound' in node) == (key == 'join' and index < size // 2),
                    f'{location} 合成词只在 join 左列登记')
            require(('partner' in node) == (key in PARTNER_MAPS), f'{location} 配置不符')
            if key in PARTNER_MAPS:
                partner = node['partner']
                check_fields(partner, ('id', 'prompt'), location)
                opposite = nodes[(index + size // 2) % size]
                require(partner['id'] == opposite['id'], f'{location} 应与同行分支互指')
                require(re.search('[一-龥]', partner['prompt']) and not re.search('[A-Za-z]', partner['prompt']),
                        f'{location} 需要中文问题，不能透露英文答案')
                if key in AUDIO_PARTNER_MAPS and index < size // 2:
                    require(re.search(r"\b" + re.escape(opposite['en']) + r"\b", node['sentence']),
                            f'{location} 听音配对的左列例句需要同时包含两个词')
        if key == 'join':
            half = size // 2
            for left, right in zip(nodes[:half], nodes[half:]):
                compound = left['compound']
                check_fields(compound, ('en', 'zh', 'photo', 'sentence', 'translation'), 'join 合成词')
                term = compound['en']
                require(term == left['en'] + right['en'] and term not in words,
                        f'join/{term} 要把同行两词从左到右合写成一个新词')
                require(re.search('[一-龥]', compound['zh']) and compound['zh'] not in clues,
                        f'join/{term} 需要独立的中文释义')
                require(re.search(r"\b" + re.escape(term) + r"\b", compound['sentence'])
                        and re.search('[一-龥]', compound['translation']),
                        f'join/{term} 需要包含合成词的英文例句和中文译文')
                photo = resolve_photo(compound['photo'], manifests)
                require(photo['url'] not in photos, f'join/{term} 需要单独的合成词照片')
                words.add(term)
                clues.add(compound['zh'])
                photos.add(photo['url'])
                left['compound'] = {**compound, 'photo': photo}
        if key == 'silent':
            # 不按拼写猜读音。用课程标注的目标辅音，核对每对词的点击位置。
            letters = []
            for node in nodes:
                term = node['en']
                check_fields(node, ('silent_letter',), f'silent/{term}')
                letter = node['silent_letter']
                require(re.fullmatch('[b-df-hj-np-tv-z]', letter) and term.count(letter) == 1,
                        f'silent/{term} 的目标辅音字母必须只出现一次')
                letters.append(letter)
            half = size // 2
            require(letters[:half] == letters[half:] and len(set(letters)) == half,
                    'silent 的目标辅音字母必须同行相同、不同行不同')
        if key == 'group':
            half = size // 2
            for animal, collective in zip(nodes[:half], nodes[half:]):
                check_fields(animal, ('plural',), 'group 动物复数')
                require(re.fullmatch('[a-z]+', animal['plural']), 'group 动物复数需要一个单词')
                phrase = f"a {collective['en']} of {animal['plural']}"
                require(re.search(r"\b" + re.escape(phrase) + r"\b", collective['sentence'].lower()),
                        f'group 例句缺少词组 {phrase}')
                animal['group_phrase'] = collective['group_phrase'] = phrase
        if key == 'vowel':
            frames = []
            for node in nodes:
                term = node['en']
                vowels = re.findall('[aeiou]', term)
                require(len(vowels) == 1 and term[0] != vowels[0] and term[-1] != vowels[0],
                        f'vowel/{term} 词中需要恰好一个元音字母')
                node['vowel_letter'] = vowels[0]
                frames.append(term.replace(vowels[0], '_'))
            half = size // 2
            require(frames[:half] == frames[half:] and len(set(frames)) == half,
                    'vowel 只换一个元音字母，且每个词只能有一个搭档')
        if key == 'double':
            # 逐位检查，三个相同字母连写也会产生两个可能的起点。
            for node in nodes:
                term = node['en']
                pairs = [a + b for a, b in zip(term, term[1:]) if a == b]
                require(len(pairs) == 1, f'double/{term} 需要且只能有一对相邻的相同字母')
                node['double_letters'] = pairs[0]
            half = size // 2
            letters = [node['double_letters'] for node in nodes]
            require(letters[:half] == letters[half:] and len(set(letters)) == half,
                    'double 的双写字母必须同行相同、不同行不同')
        if key == 'hidden':
            # 只有一组连续的三个字母能配上同行短词，反向从整列选也须唯一。
            half = size // 2
            for short, long in zip(nodes[:half], nodes[half:]):
                term = short['en']
                matches = [row['en'] for row in nodes[half:] if term in row['en']]
                require(len(term) == 3 and len(long['en']) > 3 and matches == [long['en']]
                        and long['en'].find(term) == long['en'].rfind(term),
                        f"hidden/{term} 需要在唯一的同行长词中连续出现一次")
        maps.append({**chart, 'nodes': nodes})
    return maps


@never_cache
@require_GET
def page(request):
    maps = validate(read_json(SOURCE))
    key, node_id = request.GET.get('map', 'take'), request.GET.get('node')
    current = next((chart for chart in maps if chart['id'] == key), maps[0])
    selected = None
    if node_id and key == current['id']:
        selected = next((row for row in current['nodes'] if row['id'] == node_id), None)
    return render(request, 'words/mind_maps.html', {
        'credits': current['nodes'] + [n['compound'] for n in current['nodes'] if 'compound' in n],
        'can_spell': current['id'] in SPELLING_MAPS,
        'can_listen': current['id'] in LISTEN_MAPS,
        'can_cover': current['id'] in COVER_MAPS,
        'can_connect': current['id'] in CONNECT_MAPS,
        'row_pairs': current['id'] in ROW_PAIR_MAPS,
        'study_area': 'english', 'maps': maps, 'current': current, 'selected': selected,
    })
