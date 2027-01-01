"""词以类聚与其他入口的双向链接。只按整词匹配课程索引，不把教材词或场景词并入课程。"""
from django.urls import reverse

from . import tree_connections

LABEL = '词以类聚'
MAX_LINKS = 2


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


def outside_links(head):
    """一词多学页的其他入口：场景单词、教材词卡和查词典。只按这个词头查询。"""
    from catalog.models import Placement, published_items

    from .models import ScenarioWord

    links = []
    scenes = ScenarioWord.objects.filter(en__iexact=head).select_related('scenario').order_by('scenario__order', 'order', 'pk')
    names = list(dict.fromkeys(word.scenario.zh for word in scenes))[:MAX_LINKS]
    if names:
        links.append({'label': '场景单词 · ' + '、'.join(names),
                      'url': reverse('scenario-words', query={'word': head})})
    items = list(published_items().filter(kind='word', source_key__startswith='primary:english:',
                                          source_key__endswith=':' + head).order_by('source_key')[:MAX_LINKS])
    placements = {p.item_id: p for p in Placement.objects.filter(
        item_id__in=[item.pk for item in items]).select_related('unit')}
    for item in items:
        unit = getattr(placements.get(item.pk), 'unit', None)
        links.append({'label': '教材词卡 · ' + (' '.join(unit.title.split()) if unit else item.title),
                      'url': reverse('item', args=[item.pk])})
    links.append({'label': '查词典', 'url': reverse('dictionary', query={'q': head, 'scope': 'english'})})
    return links
