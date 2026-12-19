"""场景教学材料只随页面提供。初中、高中、高中以上拓展不创建词典义项或掌握目标。"""
import json

from django.conf import settings

from .directory import SCENE_TOPICS


SOURCE = settings.BASE_DIR / 'content_sources' / 'scene-english'
SCENES = {f'u-{code}' for codes in SCENE_TOPICS.values() for code in codes}
# 学段顺序即页面上「全部」里的排列顺序。
STAGES = ('junior', 'senior', 'college')


def add_scene_materials(state):
    """原词的搭配锁定场景、目标和已核对的中文版本，失效时不展示。"""
    targets = json.loads((SOURCE / 'targets.json').read_text(encoding='utf-8'))
    primary = {}
    extensions = []
    for unit in state['scenarios']:
        code = unit['code']
        if code not in SCENES:
            continue
        material = json.loads((SOURCE / f'{code}.json').read_text(encoding='utf-8'))
        primary[unit['id']] = material['primary']
        for stage in STAGES:
            for en, ipa, zh, emoji, *pairs in material[stage]:
                extensions.append({
                    'id': f'{code}-{en}', 'scenario': unit['id'], 'stage': stage,
                    'en': en, 'ipa': ipa, 'zh': zh, 'emoji': emoji, 'phrases': pairs,
                })
    for word in state['words']:
        if not word['zh'] or targets.get(word['en']) != [word['target_id'], word['chinese_version_id']]:
            continue
        pairs = primary.get(word['scenario'], {}).get(word['en'])
        if pairs:
            word['phrases'] = pairs
    state['extensions'] = extensions
