"""同一件物品可以对应不同动作，搭配由句子里的情境决定。"""
import json
import re

from .making import TOPIC

DATA_PATH = TOPIC.path.with_name('english-make-tasks.json')
# 拼图既可以拿来拼，也可以亲手制作一副，保留同一张图下的两种表达。
TASKS = {
    'homework': ('do',), 'bed': ('make',), 'dishes': ('do',), 'cake': ('make',),
    'puzzle': ('do', 'make'), 'ship': ('make',),
}


def _scene(scene, photos):
    key = scene['id']
    TOPIC.require(TOPIC.fields(scene, 'label'), f'{key} 缺少实景名称')
    rows = TOPIC.list(scene.get('rows'), scene['label'])
    TOPIC.require(tuple(row.get('word') for row in rows) == TASKS[key], f'{key} 的搭配与情境不符')
    result = []
    for row in rows:
        line = TOPIC.sentence(row, scene['label'])
        TOPIC.require(TOPIC.fields(row, 'clue', 'hint', 'why') and row['hint'] != row['why'],
                      f'{key} 需要情境、误选提示和答后讲解')
        TOPIC.require(re.search(rf'\b{key}\b', line['after']), f'{key} 例句要含有图中物品')
        result.append(line)
    photo = TOPIC.photo(key, photos, '实景搭配')
    # 放大图只描述画面，词卡原图注可能提前透露答案。
    return {**scene, 'photo': {**photo, 'caption': photo['alt']}, 'rows': result}


def _prepare(data, photos):
    TOPIC.require(TOPIC.fields(data, 'intro', 'tip'), '实景搭配缺少活动说明或小结')
    items = TOPIC.list(data.get('scenes'), '实景搭配')
    TOPIC.require(tuple(item.get('id') for item in items) == tuple(TASKS), '实景搭配应含六张不同的照片')
    scenes = [_scene(item, photos) for item in items]
    return {**data, 'scenes': scenes, 'total': sum(len(scene['rows']) for scene in scenes)}


def prepare_tasks(photos):
    with DATA_PATH.open(encoding='utf-8') as source:
        return _prepare(json.load(source), photos)
