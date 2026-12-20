"""在同一道菜里对照请求做事的原形和修饰食物的过去分词。"""
import json

from .cooking import TOPIC

DATA_PATH = TOPIC.path.with_name('english-cook-menu.json')
SCENES = {
    'eggs': ('boil', 'egg'), 'fried': ('fry', 'egg'),
    'buns': ('steam', 'buns'), 'baked': ('bake', 'potato'),
}


def _scene(item, photos):
    key = item['id']
    family, food = SCENES[key]
    TOPIC.require(TOPIC.fields(item, 'label', 'compare') and item.get('food') == food,
                  f'{key} 需要对应的食物、菜名和对照')
    noun = item['food']
    # 这四个规则动词的过去分词与过去式同形。菜名和点餐句共用同一个词形。
    base, _, participle, ing = TOPIC.forms[family]
    dish = TOPIC.phrase({'id': family, 'en': f'{participle} {noun}', 'zh': item['label']})
    action_food = {'egg': 'an egg', 'buns': 'some buns', 'potato': 'a potato'}[noun]
    amount, quantity = ('some', '几个') if noun == 'buns' else ('a', '一个')
    serving = {'en': f"{amount} {dish['en']}", 'zh': quantity + item['label']}
    rows = []
    for role, before, word, after in [
        ('action', 'Can you ', base, f' {action_food} for me?'),
        ('order', f"I'd like {amount} ", participle, f' {noun}, please.'),
    ]:
        row = item.get(role)
        TOPIC.require(TOPIC.fields(row, 'zh', 'form_hint', 'ing_hint') and row['form_hint'] != row['ing_hint'],
                      f'{key} 的 {role} 缺少译文或两条不同的提示')
        line = TOPIC.sentence({'before': before, 'word': word, 'after': after, 'zh': row['zh']}, key)
        choices = [{'word': form, 'hint': '' if form == word else row['form_hint']} for form in (base, participle)]
        choices.append({'word': ing, 'hint': row['ing_hint']})
        rows.append({**line, 'role': role, 'choices': choices})
    TOPIC.require(rows[0]['zh'] != rows[1]['zh'] and serving['zh'] in rows[1]['zh'],
                  f'{key} 的译文要区分请人做菜和点菜，保留数量与菜名')
    photo = TOPIC.photo(key, photos, '英文菜单')
    return {**item, 'family': family, 'dish': dish, 'serving': serving, 'rows': rows,
            'photo': {**photo, 'caption': photo['alt']}}


def _prepare(data, photos):
    TOPIC.require(TOPIC.fields(data, 'intro', 'tip'), '英文菜单需要引导和总结')
    items = TOPIC.list(data.get('scenes'), '英文菜单')
    TOPIC.require(tuple(item.get('id') for item in items) == tuple(SCENES), '菜单应有四道菜，顺序和照片对应')
    scenes = [_scene(item, photos) for item in items]
    return {**data, 'scenes': scenes, 'total': sum(len(scene['rows']) for scene in scenes)}


def prepare_menu(photos):
    with DATA_PATH.open(encoding='utf-8') as source:
        return _prepare(json.load(source), photos)
