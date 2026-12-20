"""把李老师的原话转达给别人。引语和转述句共享动作、听话人和肯否。"""
import json
import re
from pathlib import Path

from django.core.exceptions import ImproperlyConfigured

DATA_PATH = Path(__file__).resolve().parents[1] / 'content_sources' / 'english-speaking-relay.json'
PEOPLE = ('us', 'me', 'the team')
# 以原形开头，避免拼出 told us to meets / to to meet 这样的句子。
VERBS = {'gate': 'meet', 'coach': 'warm up', 'library': 'run'}


def _require(valid, message):
    if not valid:
        raise ImproperlyConfigured(f'传话接力：{message}')


def _chinese(value):
    return isinstance(value, str) and re.search(r'[\u4e00-\u9fff]', value)


def _sentence(word, after, zh):
    return {'before': 'Mr Li ', 'word': word, 'after': after, 'en': f'Mr Li {word}{after}', 'zh': zh}


def _pair(scene, who, name, link):
    action = scene['action']
    if scene['negative']:
        command, meaning = "Don't " + action, '别' + scene['zh']
    else:
        command, meaning = action.capitalize(), scene['zh']
    tiles = ['told', who, link, action]
    return {
        'direct': _sentence('said', f' to {who}, "{command}."', f'李老师对{name}说：“{meaning}。”'),
        'report': _sentence('told', f' {who} {link} {action}.', f'李老师叫{name}{meaning}。'),
        'tiles': tiles,
    }


def _prepare(data, photos):
    _require(isinstance(data, dict) and _chinese(data.get('prompt')), '缺活动提示')
    people = data.get('people')
    _require(isinstance(people, dict) and people.keys() == set(PEOPLE)
             and all(map(_chinese, people.values())) and len(set(people.values())) == len(PEOPLE),
             '需分别解释 us、me 和 the team')
    hints = data.get('hints')
    _require(isinstance(hints, dict) and hints.keys() == {'verb', 'person', 'to', 'not to', 'action'}
             and all(map(_chinese, hints.values())), '缺组句提示')
    scenes = data.get('scenes')
    _require(isinstance(scenes, dict) and scenes.keys() == VERBS.keys(), '需有集合、热身和图书馆三个情境')
    frames = {}
    choices = []
    for key, verb in VERBS.items():
        _require(key in photos, f'缺少照片 {key}')
        scene = scenes[key]
        _require(isinstance(scene, dict) and _chinese(scene.get('label')) and _chinese(scene.get('zh'))
                 and isinstance(scene.get('action'), str) and re.fullmatch(verb + r'( [a-z]+)+', scene['action'])
                 and not scene['zh'].startswith(('别', '不要')) and scene.get('negative') is (key == 'library'),
                 f'{key} 需给出动作原形、中文及肯否，只有图书馆用否定指令')
        link = 'not to' if scene['negative'] else 'to'
        _require(_chinese(scene.get('why')) and re.search(rf'\b{link}\b', scene['why']), f'{key} 缺少 {link} 的讲解')
        choices.append({'id': key, 'label': scene['label'], 'photo': photos[key]})
        frames[key] = {'pairs': {who: _pair(scene, who, people[who], link) for who in PEOPLE}, 'why': scene['why']}
    return {
        'prompt': data['prompt'], 'scenes': choices, 'people': [(who, people[who]) for who in PEOPLE],
        'activity': {'frames': frames, 'hints': hints},
    }


def prepare_relay(photos):
    with DATA_PATH.open(encoding='utf-8') as source:
        return _prepare(json.load(source), photos)
