"""词以类聚与其他入口的双向链接。只按整词匹配课程索引，不把教材词或场景词并入课程。"""
from functools import reduce
from operator import or_

from django.db.models import Q
from django.urls import reverse

from . import tree_connections
from .stages import plain_head

LABEL = '词以类聚'
MAX_LINKS = 2
NEARBY = 8


def course_word(text):
    """课程索引里的英文词头；词组、中文或未收录时返回空串。"""
    head = str(text or '').strip().lower()
    if not head or not head.isascii() or ' ' in head or head not in tree_connections.course_index():
        return ''
    return head


def tree_link(text):
    """从其他页面回到一词多学的链接，未收录时为空。"""
    head = course_word(text)
    if not head:
        return None
    return {'label': LABEL, 'word': head, 'url': tree_connections.tree_url('explore', 'tree-results', q=head)}


def mind_map_links(head):
    """以这个词头为节点的思维导图，至多两张。深链接与导图页用同一份校验后的数据。"""
    from . import mind_maps

    head = plain_head(head)
    links = []
    for chart in mind_maps.validate(mind_maps.read_json(mind_maps.SOURCE)):
        for node in chart['nodes']:
            if node['en'].casefold() == head:
                links.append({'label': '思维导图 · ' + chart['zh'],
                              'url': reverse('word-mind-maps', query={'map': chart['id'], 'node': node['id']})})
    return links[:MAX_LINKS]


def outside_word(text):
    """场景单词或教材词卡里有的单个英文词，返回收录的写法；都没有时为空串。"""
    head = plain_head(text)
    if not head:
        return ''
    from catalog.models import published_items

    from .models import ScenarioWord

    word = ScenarioWord.objects.filter(en__iexact=head).values_list('en', flat=True).first()
    if word:
        return word.lower()
    for item in published_items().filter(kind='word', source_key__startswith='primary:english:'):
        if item.source_key.rpartition(':')[2].casefold() == head:
            return head
    return ''


def nearby_heads(text):
    """课程里与它拼写相近的词头：一个的开头是另一个（至少三个字母），或前四个字母相同。"""
    head = plain_head(text)
    if len(head) < 3:
        return []

    def shared(en):
        common = 0
        for a, b in zip(en, head):
            if a != b:
                break
            common += 1
        return common

    def close(en):
        common = shared(en)
        return common >= 4 or common == min(len(en), len(head)) >= 3

    return sorted((en for en in tree_connections.course_index() if en != head and close(en)),
                  key=lambda en: (-shared(en), -len(en), en))[:NEARBY]


def nearby_links(text):
    index = tree_connections.course_index()
    return [{'en': en, 'zh': next(iter(index[en].values()))['zh'],
             'url': tree_connections.tree_url('explore', 'tree-results', q=en)} for en in nearby_heads(text)]


def outside_links(head):
    """一词多学页的其他入口：场景单词、教材词卡、思维导图和查词典。只按这个词头查询。"""
    from catalog.models import Placement, published_items

    from .models import ScenarioWord

    links = []
    scenes = ScenarioWord.objects.filter(en__iexact=head).select_related('scenario').order_by('scenario__order', 'order', 'pk')
    names = list(dict.fromkeys(word.scenario.zh for word in scenes))[:MAX_LINKS]
    if names:
        links.append({'label': '场景单词 · ' + '、'.join(names),
                      'url': reverse('scenario-words', query={'word': head})})
    # 教材词卡的首字母有大写，按两种写法匹配词尾。
    spellings = {head, head.capitalize()}
    items = list(published_items().filter(kind='word', source_key__startswith='primary:english:')
                 .filter(reduce(or_, (Q(source_key__endswith=':' + text) for text in spellings)))
                 .order_by('source_key')[:MAX_LINKS])
    placements = {p.item_id: p for p in Placement.objects.filter(
        item_id__in=[item.pk for item in items]).select_related('unit')}
    for item in items:
        unit = getattr(placements.get(item.pk), 'unit', None)
        links.append({'label': '教材词卡 · ' + (' '.join(unit.title.split()) if unit else item.title),
                      'url': reverse('item', args=[item.pk])})
    links.extend(mind_map_links(head))
    links.append({'label': '查词典', 'url': reverse('dictionary', query={'q': head, 'scope': 'english'})})
    return links
