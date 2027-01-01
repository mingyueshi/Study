"""词以类聚的课程、构词实验和专项练习。"""
from collections import Counter
from random import sample

from django.contrib.auth.views import redirect_to_login
from django.shortcuts import redirect, render
from django.urls import reverse
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_GET

from .compounds import compound_context
from .crosslinks import course_word, nearby_links, outside_links, outside_word
from .families import ROOT_KEY as SPELLING_ROOT_KEY, load_spelling_root
from .morphology import ROOT_KEY as MORPHOLOGY_ROOT_KEY, load_data as load_morphology_data, load_morphology_root
from .tree_bank import practice_bank, practice_passages
from .tree_connections import PRACTICE_KINDS, compound_links, explore_context, related_links, tree_url
from .tree_growth import personal_questions
from .tree_lab import lab_context
from .tree_lab_demos import demo_context
from .tree_lessons import LESSON_ROOTS, lesson_context, lesson_root
from .tree_practice import get_questions
from .tree_recall import RECALL_MODES
from .tree_review import INTERVALS, review_history
from .tree_skills import SKILLS
from .tree_usage import USAGE_MODES
from .stages import Stages, textbook_index


def practice_context(request, personal=None):
    questions = get_questions()
    kind = request.GET.get('kind', '')
    if personal or kind not in PRACTICE_KINDS:
        kind = 'all'
    sizes = ('5', '10', '20', 'all')
    size = request.GET.get('size', '')
    pool = [q for q in questions if kind == 'all' or q['kind'] == kind]
    # 自测入口用序号定位，网址不带出单词。旧个人清单仍支持题号链接。
    selected = request.GET.get('question')
    plan = request.GET.get('plan') if personal else None
    if personal:
        indexed = {q['id']: q for q in pool}
        pool = [indexed[qid] for qid in personal]
        if plan == 'retest' or 'step' in request.GET:
            selected = next((qid for i, qid in enumerate(personal, 1)
                             if str(i) == request.GET.get('step')), personal[0])
    filters = {'recall': RECALL_MODES, 'usage': USAGE_MODES}
    pickers = {}
    for key, labels in filters.items():
        counts = Counter(q[key + '_mode'] for q in questions if q['kind'] == key)
        pickers[key] = [('all', '全部', counts.total()),
                        *((code, name, counts[code]) for code, name in labels.items() if counts[code])]
    mode = request.GET.get('mode')
    if mode not in filters.get(kind, {}):
        mode = 'all'
    if mode != 'all':
        pool = [q for q in pool if q[kind + '_mode'] == mode]
    passages = practice_passages()
    first = next((q for q in pool if q['id'] == selected), None)
    if first is None and kind == 'reading':
        passage = request.GET.get('passage')
        if passage not in passages and passage != 'all':
            passage = 'strong'
        first = next((q for q in pool if q['passage'] == passage), None)
    first = first or pool[0]
    sample_passage = None
    if first['kind'] == 'reading':
        article = passages[first['passage']]
        gaps = {q['id']: q['target'] for q in questions if q.get('passage') == first['passage']}
        sample_passage = {**article, 'lines': [
            {**line, 'masked': gaps.get(line['question'], line['en'])} for line in article['lines']
        ]}
    choices = sample(first['choices'], len(first['choices']))
    if first['kind'] == 'build' and ''.join(choices) == first['answer']:
        choices.reverse()
    index = pool.index(first)
    cue = first.get('cue', '')
    offset = first.get('cue_start', 0)
    return {
        'review_history': review_history(request.user), 'review_skills': SKILLS, 'review_intervals': INTERVALS,
        'practice_bank_url': reverse('words-tree-bank', args=[practice_bank().version]),
        'questions': questions, 'practice_kind': kind, 'practice_size': size if size in sizes else '10',
        'practice_sizes': sizes, 'personal': personal[index:] + personal[:index] if personal else None,
        'personal_plan': plan, 'plan_title': '隔天自测' if plan == 'retest' else '个人复习清单',
        'next_step': (index + 1) % len(pool) + 1,
        'practice_mode': mode, 'practice_pickers': pickers,
        'sample_mode': filters.get(first['kind'], {}).get(first.get(first['kind'] + '_mode')),
        'cue_before': first['speech'][:offset], 'cue_after': first['speech'][offset + len(cue):],
        'practice_kinds': [
            {'key': key, 'name': name, 'count': sum(key == 'all' or q['kind'] == key for q in questions)}
            for key, name in PRACTICE_KINDS.items()
        ],
        'sample_question': first, 'sample_kind': PRACTICE_KINDS[first['kind']], 'sample_choices': choices,
        'passages': passages, 'sample_passage': sample_passage,
        'sample_reasons': sample(first['reasons'], len(first['reasons'])) if first['kind'] == 'correct' else [],
        'next_question': pool[(index + 1) % len(pool)],
    }


def iter_paths(nodes, parents=()):
    for node in nodes:
        path = (*parents, node)
        yield path
        yield from iter_paths(node['children'], path)


def iter_words(nodes):
    for path in iter_paths(nodes):
        yield from path[-1]['words']


def select_word(paths, branch, word, entry_id):
    """精确词条优先。同形词先看指定家族，再按课程顺序查找。"""
    if entry_id:
        for path in paths.values():
            for row in path[-1]['words']:
                if row.get('morph_id') == entry_id:
                    return path, row
    if not word:
        return paths.get(branch, ()), None

    target = word.casefold()
    first_match = None
    for path in paths.values():
        for row in path[-1]['words']:
            if row['en'].casefold() != target:
                continue
            if not branch or any(node['id'] == branch for node in path):
                return path, row
            if first_match is None:
                first_match = (path, row)
    return first_match or (paths.get(branch, ()), None)


def search_words(paths, query, within):
    """保留同形词在不同家族中的各条结果，完整匹配排在前面。"""
    if not query:
        return [], 0
    needle = query.casefold()
    matches = []
    for path in paths.values():
        if within and not any(node['id'] == within for node in path):
            continue
        for word in path[-1]['words']:
            en, zh = word['en'].casefold(), word['zh'].casefold()
            if needle in en or needle in zh:
                matches.append((needle not in (en, zh), path, word))
    matches.sort(key=lambda match: match[0])
    results = []
    for _, path, word in matches[:30]:
        params = {'root': path[0]['key'], 'q': query}
        if within:
            params['within'] = within
        if word.get('morph_id'):
            params['entry'] = word['morph_id']
        else:
            params.update(word=word['en'], branch=path[-1]['id'])
        results.append({'en': word['en'], 'zh': word['zh'], 'path': ' › '.join(node['zh'] for node in path),
                        'url': reverse('words-tree', query=params, fragment='tree-panel')})
    return results, len(matches)


@never_cache
@require_GET
def tree_page(request):
    word = request.GET.get('word', '').strip()[:60]
    branch = request.GET.get('branch', '').strip()[:80]
    root_key = request.GET.get('root', '')
    entry_id = request.GET.get('entry', '').strip()[:100]
    query = request.GET.get('q', '').strip()[:60]
    within = request.GET.get('within', '').strip()[:80]

    if request.GET.get('scope') == 'all':
        return redirect(tree_url('explore', 'tree-results', q=query))
    if root_key == 'explore':
        # 查询正好是收录的词头时，另列场景单词、教材词卡、思维导图和查词典；这些词表不并入课程索引。
        # 查询是还没收录的课内词时，同样给出入口，并列出课程里拼写相近的词。
        stages = Stages(textbook_index())
        indexed = course_word(query)
        head = indexed or outside_word(query)
        return render(request, 'words/tree.html', {
            'selected_root': {'key': root_key, 'zh': '一词多学'}, 'is_explore': True, 'stages': stages,
            **explore_context(query, request.GET.get('page'), request.GET.get('stage', ''), stages),
            'outside': outside_links(head) if head else [],
            'nearby': [{**link, 'stage': stages.of(link['en'])} for link in nearby_links(query)]
            if head and not indexed else [],
        })
    if root_key == 'compound':
        context = compound_context(request)
        word_card = context['compound']
        return render(request, 'words/tree.html', {
            'selected_root': {'key': root_key, 'zh': '复合词工坊'}, 'is_compound': True,
            'stages': Stages(textbook_index()),
            'compound_related': compound_links(word_card) if word_card else [], **context,
        })
    if root_key == 'lab':
        context = lab_context(request)
        context.update(demo_context(request, context))
        result = context['lab_word']
        # 实验室已保留原有的家谱或构词卡直达链接。
        source = 'morphology' if result and result.get('entry') else 'family'
        return render(request, 'words/tree.html', {
            'selected_root': {'key': root_key, 'zh': '构词实验室'}, 'is_lab': True,
            'stages': Stages(textbook_index()),
            'lab_related': related_links(result['en'], root_key, exclude=source) if result else [], **context,
        })
    if root_key == 'practice':
        personal = None
        if request.GET.get('plan') in ('personal', 'retest'):
            if not request.user.is_authenticated:
                return redirect_to_login(request.get_full_path())
            personal = personal_questions(request.user, request.GET['plan'])
            if not personal:
                return redirect(reverse('words-tree-growth', fragment='personal'))
        return render(request, 'words/tree.html', {
            'selected_root': {'key': root_key, 'zh': '专项练习'}, 'is_practice': True,
            **practice_context(request, personal),
        })

    # 兼容省略 root 的家族链接。过去单独的 word 链接指向场景词。
    if not root_key:
        if branch == SPELLING_ROOT_KEY or branch.startswith('spelling-'):
            root_key = SPELLING_ROOT_KEY
        elif entry_id or branch == MORPHOLOGY_ROOT_KEY or branch.startswith('morph-'):
            root_key = MORPHOLOGY_ROOT_KEY
        elif branch.partition('-')[0] in LESSON_ROOTS:
            root_key = branch.partition('-')[0]
    if word and root_key not in (SPELLING_ROOT_KEY, MORPHOLOGY_ROOT_KEY, *LESSON_ROOTS):
        return redirect(reverse('scenario-words', query={'word': word}))

    is_morphology = root_key == MORPHOLOGY_ROOT_KEY
    if root_key in LESSON_ROOTS:
        root = lesson_root(root_key)
    else:
        root = load_morphology_root() if is_morphology else load_spelling_root()
    paths = {path[-1]['id']: path for path in iter_paths([root])}
    path, selected_word = select_word(paths, branch, word, entry_id)
    if root_key in LESSON_ROOTS:
        if len(path) < 2:
            path = (root, root['children'][0])
        selected_word = selected_word or path[-1]['words'][0]
    path_ids = [node['id'] for node in path]
    if within not in paths:
        within = ''
    results, match_count = search_words(paths, query, within)
    active_branch = path_ids[-1] if len(path_ids) > 1 else ''
    clear_params = {'root': root['key']}
    if active_branch:
        clear_params['branch'] = active_branch
    if selected_word:
        if selected_word.get('morph_id'):
            clear_params['entry'] = selected_word['morph_id']
        else:
            clear_params['word'] = selected_word['en']
    morphology_payload = None
    if is_morphology:
        morphology_payload = {
            'entries': list(iter_words([root])),
            'families': [{'id': family['id'], 'kind': family['kind'], 'form': family['zh'],
                          'forms': family['forms'], 'meaning': family['meaning']}
                         for category in root['children'] for family in category['children']],
        }
    lesson, link_map = {}, {}
    if root_key in LESSON_ROOTS:
        lesson = lesson_context(root, path[-1], selected_word, query, within)
        for node in lesson['nodes']:
            node['related'] = related_links(node['en'], root_key)
    else:
        # 两棵树原地换卡，只下发本树需要的关联，不随页加载题库或工坊素材。
        for item in iter_words([root]):
            en = item['en']
            if links := related_links(en, root['key']):
                link_map[en] = links
    # 学段标识按页面上的词下发一份，脚本换卡和词墙共用；课内讲解页直接在模板里取。
    stages = Stages(textbook_index())
    shown = [] if lesson else [item['en'] for item in iter_words([root])]
    stage_map = {en: badge for en in shown if (badge := stages.of(en))}
    return render(request, 'words/tree.html', {
        **lesson,
        'stages': stages, 'stage_map': stage_map,
        'selected_root': root, 'path_ids': path_ids, 'active_branch': active_branch,
        'word_query': word.lower(), 'query': query, 'within': within, 'search_results': results, 'match_count': match_count,
        'clear_search_url': reverse('words-tree', query=clear_params, fragment='tree-panel' if selected_word else 'tree-workspace'),
        'selected_word': selected_word, 'is_spelling': root['key'] == SPELLING_ROOT_KEY, 'is_morphology': is_morphology,
        'morphology_data': load_morphology_data() if is_morphology else None,
        'morphology_payload': morphology_payload, 'link_map': link_map,
        'selected_related': link_map.get(selected_word['en']) if selected_word else None,
    })
