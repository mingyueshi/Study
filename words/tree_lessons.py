"""将家谱和辨析课接到现有词树的目录、搜索和词卡深链接上。"""
from django.urls import reverse

from . import contrasts, pedigrees

LESSON_ROOTS = {'family': '单词家谱', 'contrast': '拼读辨析'}


def lesson_root(key):
    if key == 'family':
        lessons = [
            {'id': 'family-' + tree['id'], 'zh': tree['id'], 'topic': tree['topic'],
             'hint': tree['hint'], 'words': tree['nodes'], 'children': []}
            for tree in pedigrees.load_data()['trees']
        ]
    else:
        lessons = [
            {'id': 'contrast-' + pair['id'], 'zh': ' / '.join(w['en'] for w in pair['words']),
             'topic': group['title'], 'kind': group['id'], 'hint': pair['hint'],
             'words': pair['words'], 'children': []}
            for group in contrasts.load_data()['groups'] for pair in group['pairs']
        ]
    return {'key': key, 'id': key, 'zh': LESSON_ROOTS[key], 'words': [], 'children': lessons}


def word_segments(word):
    """家谱中对照父词标出新字母，辨析中只标出正在比较的字母。"""
    en = word['en']
    if 'focus' in word:
        before, focus, after = en.partition(word['focus'])
        return [(before, False), (focus, True), (after, False)]
    return pedigrees.spelling_segments(word)


def lesson_context(root, lesson, selected, query, within):
    lessons = root['children']
    index = lessons.index(lesson)
    params = {'root': root['key'], 'branch': lesson['id']}
    if query:
        params['q'] = query
        if within:
            params['within'] = within
    nodes = {}
    for word in lesson['words']:
        en = word['en']
        node = {**word, 'selected': en == selected['en'], 'segments': word_segments(word),
                'url': reverse('words-tree', query={**params, 'word': en}, fragment='tree-panel'),
                'children': []}
        nodes[en] = node
        if word.get('parent'):
            nodes[word['parent']]['children'].append(node)
    return {
        'lesson': lesson, 'lesson_number': index + 1,
        'previous_lesson': lessons[index - 1] if index else None,
        'next_lesson': lessons[index + 1] if index + 1 < len(lessons) else None,
        'nodes': list(nodes.values()),
    }
