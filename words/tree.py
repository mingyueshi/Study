"""词以类聚。拼写家族和词根词缀树分别从课程文件读取例词。"""

from django.shortcuts import redirect, render
from django.urls import reverse
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_GET

from .families import ROOT_KEY as SPELLING_ROOT_KEY, load_spelling_root
from .morphology import ROOT_KEY as MORPHOLOGY_ROOT_KEY, load_data as load_morphology_data, load_morphology_root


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

    # 兼容省略 root 的家族链接。过去单独的 word 链接指向场景词。
    if not root_key:
        if branch == SPELLING_ROOT_KEY or branch.startswith('spelling-'):
            root_key = SPELLING_ROOT_KEY
        elif entry_id or branch == MORPHOLOGY_ROOT_KEY or branch.startswith('morph-'):
            root_key = MORPHOLOGY_ROOT_KEY
    if word and root_key not in (SPELLING_ROOT_KEY, MORPHOLOGY_ROOT_KEY):
        return redirect(reverse('scenario-words', query={'word': word}))

    is_morphology = root_key == MORPHOLOGY_ROOT_KEY
    root = load_morphology_root() if is_morphology else load_spelling_root()
    paths = {path[-1]['id']: path for path in iter_paths([root])}
    path, selected_word = select_word(paths, branch, word, entry_id)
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
    return render(request, 'words/tree.html', {
        'selected_root': root, 'path_ids': path_ids, 'active_branch': active_branch,
        'query': query, 'within': within, 'search_results': results, 'match_count': match_count,
        'clear_search_url': reverse('words-tree', query=clear_params, fragment='tree-panel' if selected_word else 'tree-workspace'),
        'selected_word': selected_word, 'is_spelling': not is_morphology, 'is_morphology': is_morphology,
        'morphology_data': load_morphology_data() if is_morphology else None,
        'morphology_payload': morphology_payload,
    })
