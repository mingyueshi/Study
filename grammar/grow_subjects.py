"""同一张照片，用人或作物作主语说两句英语。"""
import json

from .growing import TOPIC

DATA_PATH = TOPIC.path.with_name('english-grow-subjects.json')
# 两句话共用地点、方式或时间。每组的两个答案也互为另一句的干扰项。
FORMS = {
    'rice': ('grow', 'grows'),
    'strawberries': ('pick', 'are picked'),
    'potatoes': ('harvested', 'were harvested'),
}


def _scene(item, photos):
    key = item['id']
    TOPIC.require(TOPIC.fields(item, 'label', 'prompt', 'ending', 'compare')
                  and item['ending'].endswith('.'), f'{key} 缺少说明、共同句尾或对照')
    people, crop = item.get('person'), item.get('crop')
    TOPIC.require(all(TOPIC.fields(part, 'subject', 'answer', 'zh', 'hint') for part in (people, crop))
                  and people['hint'] != crop['hint'], f'{key} 缺少两组句首、答案、译文或不同的提示')
    TOPIC.require(crop['subject'].lower().split()[-1] == key and people['subject'] != crop['subject'],
                  f'{key} 需要分别从人和作物说起')
    TOPIC.require((people['answer'], crop['answer']) == FORMS[key], f'{key} 的词形与主语不符')
    rows = []
    for role, part in [('person', people), ('crop', crop)]:
        before = part['subject'] + ' '
        after = ' ' + (crop['subject'].lower() + ' ' if role == 'person' else '') + item['ending']
        # 校验核心动词，显示和点读时保留 are / were 与过去分词的组合。
        helper, space, word = part['answer'].rpartition(' ')
        line = TOPIC.sentence({'before': before + helper + space, 'word': word,
                               'after': after, 'zh': part['zh']}, key)
        choices = [{'text': option, 'hint': '' if option == part['answer'] else part['hint']}
                   for option in FORMS[key]]
        rows.append({**line, 'role': role, 'before': before, 'word': part['answer'], 'choices': choices})
    photo = TOPIC.photo(key, photos, '换句首')
    return {**item, 'rows': rows, 'photo': {**photo, 'caption': photo['alt']}}


def _prepare(data, photos):
    TOPIC.require(TOPIC.fields(data, 'intro', 'tip'), '换句首缺少引导或总结')
    items = TOPIC.list(data.get('scenes'), '换句首')
    TOPIC.require(tuple(item.get('id') for item in items) == tuple(FORMS), '换句首需要水稻、草莓和马铃薯三组实景')
    scenes = [_scene(item, photos) for item in items]
    return {**data, 'scenes': scenes, 'total': sum(len(scene['rows']) for scene in scenes)}


def prepare_subjects(photos):
    with DATA_PATH.open(encoding='utf-8') as source:
        return _prepare(json.load(source), photos)
