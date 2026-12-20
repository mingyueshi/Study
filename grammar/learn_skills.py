"""同一项本领，分别说想学、请人教和自己练。"""
import json

from .learn import TOPIC

DATA_PATH = TOPIC.path.with_name('english-learn-skills.json')
# 只改变动作的形式，后面的名词和冠词始终保留。
ACTIONS = {
    'swim': ('swim', 'swimming', ''),
    'bike': ('ride', 'riding', ' a bike'),
    'guitar': ('play', 'playing', ' the guitar'),
}
# 只给两种错项提供提示。避免把 learn swimming 作为错项。
PATTERNS = {
    'learn': ('I want to learn ', '.', 'to', ('me', 'base')),
    'teach': ('Can you teach ', '?', 'me', ('to', 'ing')),
    'practice': ('I practice ', ' every week.', 'ing', ('me', 'to')),
}


def _scene(item, hints, photos, index):
    key = item['id']
    base, ing, tail = ACTIONS[key]
    forms = {'base': base, 'to': 'to ' + base, 'me': 'me to ' + base, 'ing': ing}
    TOPIC.require(TOPIC.fields(item, 'label', 'note') and TOPIC.fields(item.get('lines'), *PATTERNS),
                  f'{key} 缺少本领名称、拼写说明或译文')
    rows = []
    for i, (role, (before, end, answer, wrong)) in enumerate(PATTERNS.items()):
        zh = item['lines'][role]
        TOPIC.require(item['label'] in zh, f'{key} 的 {role} 译文和本领不一致')
        options = list(wrong)
        options.insert((i + index) % 3, answer)
        after = tail + end
        rows.append({
            'role': role, 'before': before, 'word': forms[answer], 'after': after, 'zh': zh,
            'en': before + forms[answer] + after,
            'options': [{'id': name, 'text': forms[name], 'hint': hints[role].get(name, '')} for name in options],
        })
    photo = TOPIC.photo(key, photos, '学本领')
    return {**item, 'base': base, 'ing': ing, 'rows': rows, 'photo': {**photo, 'caption': item['label']}}


def _prepare(data, photos):
    TOPIC.require(TOPIC.fields(data, 'intro', 'tip') and isinstance(data.get('hints'), dict), '学本领缺少说明或提示')
    for role, (_, _, _, wrong) in PATTERNS.items():
        hints = data['hints'].get(role)
        TOPIC.require(TOPIC.fields(hints, *wrong) and set(hints) == set(wrong) and len(set(hints.values())) == 2,
                      f'{role} 的两种误选需要不同提示')
    scenes = TOPIC.list(data.get('scenes'), '学本领')
    TOPIC.require(tuple(item.get('id') for item in scenes) == tuple(ACTIONS), '学本领需要游泳、骑车和弹吉他')
    return {'intro': data['intro'], 'tip': data['tip'],
            'scenes': [_scene(item, data['hints'], photos, i) for i, item in enumerate(scenes)]}


def prepare_skills(photos):
    with DATA_PATH.open(encoding='utf-8') as source:
        return _prepare(json.load(source), photos)
