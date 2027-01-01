import re
import unicodedata

from django.core.paginator import Paginator
from django.db.models import Q, Count
from django.http import Http404, JsonResponse
from django.shortcuts import render, get_object_or_404, reverse
from django.template.loader import render_to_string
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_GET
from django.views.decorators.vary import vary_on_headers
from .english_word_links import english_word_expressions, english_word_links
from .forms import CatalogFilter
from .entry_registry import ENGLISH_TOPIC_GROUPS, entry_for, special_entries
from learning.models import Progress
from learning.services import effective_status
from lexicon.chinese import safe_word_item, safe_search, request_resolver, LessonResolver, presentation_tokens
from .models import ENGLISH_RELATION_TAGS, Grade, Module, Placement, Subject, TextbookEdition, TextbookBook, \
    ContentItem, published_items, published_textbook_books, published_units


def published_books():
    """已发布教材同步册（鸭子接口：code/name/kind/subject/subtitle）。"""
    books = list(published_textbook_books().select_related('module__subject', 'textbook__grade', 'textbook__edition'))
    books.sort(key=lambda b: (b.order, b.name))
    return books


def filter_books(request):
    """目录筛选（Python 侧按对象属性过滤；册数量级小，清晰优先）。"""
    params = request.GET.copy()
    if 'grade' not in params and request.user.is_authenticated and request.user.grade_id:
        params['grade'] = request.user.grade.code
    form = CatalogFilter(params)
    books = published_books()
    if not form.is_valid():
        return form, []
    grade, subject, edition, q = (form.cleaned_data[k] for k in ('grade', 'subject', 'edition', 'q'))
    if grade:
        books = [b for b in books if b.textbook.grade_id == grade.pk]
    if subject:
        books = [b for b in books if b.subject.code == subject.code]
    if edition:
        books = [b for b in books if b.textbook.edition_id == edition.pk]
    if q:
        matching = safe_search(published_items(), q, request_resolver(request))
        matched_units = set(published_units().filter(placements__item__in=matching).values_list('pk', flat=True))
        books = [b for b in books if q.lower() in b.name.lower()
                 or matched_units & set(b.units.values_list('pk', flat=True))]
    return form, books


def units_of_books(books):
    """筛选后册集合覆盖的单元查询集。"""
    return published_units().filter(textbook_book__in=[b.pk for b in books])


def _entry_cards(modules, counts, params):
    """首页入口卡装配：模块卡与专题卡（entry_registry.special_entries）同形，
    模板一个循环渲染；新增玩法只改注册表，不动模板。"""
    params = params.copy()
    params.pop('area', None)  # 专题筛选不跟着进模块页链接
    query = ('?' + params.urlencode()) if params else ''
    cards = []
    for module in modules:
        entry = entry_for(module.code)
        url = reverse(entry['route_name']) if entry else reverse('module', args=[module.code])
        if not entry and query:
            # 普通模块页延续当前筛选（原模板 {% querystring %} 的行为）。
            url += query
        count = counts.get(module.pk, 0)
        cards.append({
            'key': module.code, 'url': url, 'icon': module.icon, 'color_code': module.subject.code,
            'subject_label': module.subject.name, 'area': module.subject.code,
            'name': module.name, 'blurb': module.description,
            'badge': f'{count} 本学习册' if count else (entry['tag'] if entry else '暂无匹配学习册'),
        })
    cards.extend(special_entries())
    return cards


def _area_url(params, area):
    """单选筛选的切换链接：替换 area 参数，保留书架的其他筛选。"""
    params = params.copy()
    if area:
        params['area'] = area
    else:
        params.pop('area', None)
    return ('?' + params.urlencode()) if params else reverse('home')


def _area_chips(params, cards, selected):
    """单选筛选 chips：全部 + 按卡片出现顺序的分组计数。"""
    chips = [{'area': '', 'label': '全部', 'count': len(cards),
              'url': _area_url(params, ''), 'on': not selected}]
    seen = {}
    for card in cards:
        key = card['area']
        if key not in seen:
            seen[key] = {'area': key, 'label': card['subject_label'], 'count': 0,
                         'url': _area_url(params, key), 'on': key == selected}
            chips.append(seen[key])
        seen[key]['count'] += 1
    return chips


def _topic_text(text):
    return unicodedata.normalize('NFKC', text).casefold().replace('’', "'")


def _english_groups(cards, selected):
    groups = [{'key': '', 'label': '全部英语', 'count': len(cards)}]
    results = cards
    for key, label, entries in ENGLISH_TOPIC_GROUPS:
        members = [card for card in cards if card['key'] in entries]
        if key == selected:
            results = members
        if members or key == selected:
            groups.append({'key': key, 'label': label, 'count': len(members)})
    return groups, results


def _search_topics(cards, query):
    """先查整个学科，再分页。标题中的单词排在简介和例句命中之前。"""
    from grammar.navigation import load_navigation

    terms = re.findall(r"[a-z]+(?:'[a-z]+)?|[\u4e00-\u9fff]+|[0-9]+", _topic_text(query))
    if not terms:
        return []
    # 短词按完整单词查找，避免搜 in 时命中所有以 -ing 结尾的词。
    short_words = {term for term in terms if re.fullmatch('[a-z]{1,3}', term)}
    keywords = set(terms) - short_words
    examples = {}
    if any(card['area'] == 'english' for card in cards):
        examples = {item['route']: f"{item['focus']} {item['sample']}" for item in load_navigation()['directory']}
    titles, others = [], []
    for card in cards:
        title = _topic_text(card['name'])
        fields = (title, card['subject_label'], card['blurb'], card['badge'], examples.get(card['key'], ''))
        text = _topic_text(' '.join(fields))
        words = set(re.findall(r"[a-z]+(?:'[a-z]+)?", text))
        if short_words <= words and all(term in text for term in keywords):
            matches = titles if all(term in title for term in terms) else others
            matches.append(card)
    return titles + others


@never_cache
@require_GET
@vary_on_headers('Accept')
def home(request):
    # 书架已下线（教材同步册的专属书架在各模块页），首页只剩模块卡与专题卡；
    # 已发布册数仍用于模块卡角标与可读内容统计，筛选仅保留在 API 层。
    books = published_books()
    modules = list(Module.objects.filter(is_active=True).select_related('subject'))
    counts = {}
    for book in books:
        counts[book.module_id] = counts.get(book.module_id, 0) + 1
    params = request.GET.copy()
    params.pop('page', None)
    params.pop('topics', None)
    params.pop('group', None)
    params.pop('topic', None)
    all_cards = _entry_cards(modules, counts, params)
    area = params.get('area', '')
    if area == 'exploration':
        area = 'science'
    selected = area if area in {card['area'] for card in all_cards} else ''
    filtered = [card for card in all_cards if not selected or card['area'] == selected]
    topic = request.GET.get('topic', '').strip()[:80]
    if topic:
        filtered = _search_topics(filtered, topic)
        params['topic'] = topic
    search_params = params.copy()
    search_params.pop('topic', None)
    groups = []
    group = ''
    if selected == 'english':
        group = request.GET.get('group', '')
        if group not in {key for key, _, _ in ENGLISH_TOPIC_GROUPS}:
            group = ''
        groups, filtered = _english_groups(filtered, group)
        if group:
            search_params['group'] = group
    # 12 张在 2、3、4、6 列下都能排满整行。
    page = Paginator(filtered, 12).get_page(request.GET.get('page'))

    def page_url(number):
        query = params.copy()
        if group:
            query['group'] = group
        query['page'] = number
        return '?' + query.urlencode() + '#modules-title'

    next_url = page_url(page.next_page_number()) if page.has_next() else ''
    if request.headers.get('Accept') == 'application/json':
        return JsonResponse({
            'html': render_to_string('catalog/_entry_cards.html', {'entry_cards': page.object_list}),
            'next_url': next_url,
            'total': page.paginator.count,
        }, json_dumps_params={'ensure_ascii': False})

    digest = None
    incentive = None
    if request.user.is_authenticated:
        from .learning_digest import learning_digest
        from incentives.services import home_summary
        digest = learning_digest(request.user)
        incentive = home_summary(request.user)
    return render(request, 'catalog/home.html', {
        'entry_cards': page.object_list,
        'entry_page': page,
        'entry_total': len(all_cards),
        'area_chips': _area_chips(params, all_cards, selected),
        'topic_query': topic,
        'topic_groups': groups,
        'topic_group': group,
        'search_params': search_params.lists(),
        'previous_url': page_url(page.previous_page_number()) if page.has_previous() else '',
        'next_url': next_url,
        'digest': digest,
        'incentive': incentive,
        'item_count': published_items().filter(placements__unit__in=units_of_books(books)).count(),
    })


@never_cache
@require_GET
def module_detail(request, code):
    module = get_object_or_404(Module, code=code, is_active=True)
    module.entry = entry_for(module.code)
    collections = [b for b in published_books() if b.module_id == module.pk]
    return render(request, 'catalog/module.html', {
        'module': module, 'collections': collections,
    })


# 教材单元词卡按单元顺序取一组明快底色，跨册循环使用。
UNIT_CARD_COLORS = ('#4d96ff', '#9b5de5', '#00a8a8', '#f15bb5', '#fee440', '#43aa8b')

# 学习目录单元卡图标：取自教材原型数据（content_sources/english-data.js），新册补录。
ENGLISH_UNIT_EMOJI = {
    '4a-u1': '⚽', '4a-u2': '🏠', '4a-u3': '🌦️', '4a-u4': '🍂', '4a-u5': '🚌', '4a-u6': '🗺️',
    '4b-u1': '👩‍⚕️', '4b-u2': '😊', '4b-u3': '🌟', '4b-u4': '🌻', '4b-u5': '🎨', '4b-u6': '👕',
}


def english_link_pronunciations(placements):
    """关联词读音索引：词头 -> 已核对 IPA（来自 primary-english/primary-words 生效记录）。

    关联词芯片的音标与词卡本体同源——运行时批量查词库，缺失的如实留空，
    不用数据里缓存的历史音标冒充。
    """
    headwords = set()
    for placement in placements:
        for link in english_word_links(placement.item):
            if isinstance(link, dict) and str(link.get('en') or '').strip():
                headwords.add(link['en'].strip())
    index = {}
    if not headwords:
        return index
    from lexicon.models import active_records
    rows = active_records().filter(
        release__source__code__in=('primary-english', 'primary-words'),
        headword__in=headwords,
    ).select_related('binding__pronunciation')
    for record in rows:
        pron = record.binding.pronunciation
        if pron is None or not pron.is_reviewed:
            continue
        reading = (pron.editorial_value or record.pronunciation_value or '').strip()
        if reading:
            index.setdefault(record.headword, reading)
    return index


def attach_english_link_chips(placements):
    """给教材词卡附上关联词读音和所在单元的搭配、对话。"""
    from words.crosslinks import tree_link

    pronunciations = english_link_pronunciations(placements)
    expression_units = {}
    for placement in placements:
        chips = []
        for link in english_word_links(placement.item):
            if not isinstance(link, dict) or not str(link.get('en') or '').strip():
                continue
            chips.append({
                'type': link.get('type') if link.get('type') in ENGLISH_RELATION_TAGS else 'group',
                'tag': ENGLISH_RELATION_TAGS.get(link.get('type'), ENGLISH_RELATION_TAGS['group']),
                'en': link['en'], 'zh': link.get('zh') or '',
                'ipa': pronunciations.get(link['en'].strip(), ''),
            })
        placement.link_chips = chips
        placement.expressions = english_word_expressions(placement.item, expression_units)
        # 词头在词以类聚里有讲解时给一个入口；只按整词匹配，不改动词卡内容。
        payload = placement.item.source_payload if isinstance(placement.item.source_payload, dict) else {}
        placement.tree_link = tree_link(payload.get('en') or placement.item.title)
    return placements


def english_word_marks(request, placements, resolver):
    records = {}
    if request.user.is_authenticated:
        progress = Progress.objects.filter(user=request.user, item_id__in=resolver.items).only(
            'item', 'status', 'revision', 'seen_lexicon')
        records = {row.item_id: row for row in progress}
    marks = {}
    for placement in placements:
        record = records.get(placement.item_id)
        links = resolver.by_content.get(placement.item_id, [])
        placement.mark_status = effective_status(record, resolver) if record else Progress.Status.NEW
        marks[str(placement.item_id)] = {
            'revision': record.revision if record else 0,
            'presentation': presentation_tokens(links),
            'available': all(resolver.payloads[link.pk]['available'] for link in links),
        }
    return marks


@never_cache
@require_GET
def collection_detail(request, code):
    book = published_textbook_books().filter(code=code).select_related(
        'module', 'textbook__grade', 'textbook__edition').first()
    if not book:
        raise Http404('学习册不存在或未发布。')
    is_english = book.module.code == 'english'
    word_filter = Q(placements__item__status='published', placements__item__module=book.module)
    if is_english:
        word_filter &= Q(placements__item__kind=ContentItem.Kind.WORD)
    units = list(book.units.annotate(word_count=Count('placements', filter=word_filter)))
    unit_code = request.GET.get('unit')
    # 模板里的单元与选中单元共用同一批实例（英语分支要在单元对象上挂词卡底色）。
    for index, unit in enumerate(units):
        unit.color = UNIT_CARD_COLORS[index % len(UNIT_CARD_COLORS)]
        if book.module_id and book.module.code == 'english':
            unit.emoji = ENGLISH_UNIT_EMOJI.get(unit.code, '📖')
            match = re.search(r'Unit\s*(\d+)', unit.title)
            unit.unit_no = match.group(1) if match else str(index + 1)
    selected_unit = next((u for u in units if u.code == unit_code), None) if unit_code else (units[0] if units else None)
    if unit_code and selected_unit is None:
        raise Http404('单元不存在。')
    placements = selected_unit.placements.select_related('item').filter(item__status='published', item__module=book.module) if selected_unit else []
    tab = request.GET.get('tab', '')
    dialogue_items = []
    if is_english:
        # 英语教材同步 = 单词 + 课文两个视图；课文段按编排顺序整段呈现。
        tab = tab if tab in ('words', 'texts') else 'words'
        if selected_unit:
            dialogue_items = [p.item for p in placements.filter(item__kind=ContentItem.Kind.DIALOGUE)]
            placements = placements.filter(item__kind=ContentItem.Kind.WORD)
    # 英语词卡一次呈现整个单元，筛选计数与连读取同一批词。
    if is_english:
        placements = list(placements)
    page = Paginator(placements, max(len(placements), 1) if is_english else 30).get_page(request.GET.get('page'))
    resolver = LessonResolver([p.item for p in page])
    for placement in page:
        safe_word_item(placement.item, resolver)
    marks = {}
    if is_english and tab == 'words':
        attach_english_link_chips(list(page))
        marks = english_word_marks(request, page, resolver)
    return render(request, 'catalog/collection.html', {
        'book': book, 'units': units, 'selected_unit': selected_unit, 'page': page,
        'is_english': is_english, 'tab': tab, 'dialogue_items': dialogue_items, 'word_marks': marks,
    })


@never_cache
@require_GET
def catalog_api(request):
    form, books = filter_books(request)
    if not form.is_valid():
        return JsonResponse({'errors': form.errors.get_json_data()}, status=400)
    page = Paginator(books, 30).get_page(request.GET.get('page'))
    return JsonResponse({
        'schema_version': 1,
        'grades': list(Grade.objects.values('code', 'name', 'stage__code')),
        'subjects': list(Subject.objects.values('code', 'name')),
        'editions': list(TextbookEdition.objects.values('code', 'name', 'subject__code', 'publisher', 'version')),
        'modules': list(Module.objects.filter(is_active=True).values('code', 'name', 'subject__code', 'interactive_ready')),
        'collections': [{'code': b.code, 'name': b.name, 'module': b.module.code, 'kind': b.kind,
                         'textbook': b.textbook.code} for b in page],
        'page': page.number, 'pages': page.paginator.num_pages, 'total': page.paginator.count,
    })


@never_cache
@require_GET
def items_api(request):
    form, books = filter_books(request)
    if not form.is_valid():
        return JsonResponse({'errors': form.errors.get_json_data()}, status=400)
    items = published_items().filter(placements__unit__in=units_of_books(books)).select_related('module')
    code = request.GET.get('collection')
    if code:
        book = next((b for b in books if b.code == code), None)
        if not book:
            return JsonResponse({'results': [], 'page': 1, 'pages': 0, 'total': 0})
        items = items.filter(placements__unit__in=book.units.all())
    q = form.cleaned_data['q']
    if q:
        items = safe_search(items, q, request_resolver(request))
    page = Paginator(items.distinct(), 30).get_page(request.GET.get('page'))
    resolver = request_resolver(request) if q else LessonResolver(list(page))
    return JsonResponse({'results': [{'id': str(i.pk), 'title': i.title, 'summary': i.summary, 'kind': i.kind, 'module': i.module.code} for i in [safe_word_item(x, resolver) for x in page]],
                         'page': page.number, 'pages': page.paginator.num_pages, 'total': page.paginator.count})


@never_cache
@require_GET
def item_api(request, pk):
    item = get_object_or_404(published_items().select_related('module'), pk=pk)
    resolver = LessonResolver([item])
    safe_word_item(item, resolver)
    references = [resolver.payloads[l.pk] for l in resolver.by_content.get(item.pk, [])]
    return JsonResponse({'lexical_references': references, 'lexicon_schema_version': 2, 'word_selections': getattr(item, 'word_selections', []), 'word_selection': getattr(item, 'word_selection', None), 'id': str(item.pk), 'title': item.title, 'summary': item.summary, 'body': item.body,
                         'sections': item.sections, 'kind': item.kind, 'module': item.module.code, 'schema_version': item.schema_version})
