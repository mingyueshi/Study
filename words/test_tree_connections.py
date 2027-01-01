from collections import defaultdict
from urllib.parse import parse_qsl, urlsplit

from django.test import TestCase

from . import compounds, tree_lab
from .tree import iter_paths, load_morphology_root, load_spelling_root, lesson_root, select_word
from .tree_connections import course_index, explore_context, related_links
from .tree_practice import get_questions


class TreeConnectionTests(TestCase):
    """词卡和一词多学页会读已发布的教材编排来标学段，需要测试库。"""

    def test_every_link_reopens_the_correct_lesson_example_or_exercise(self):
        roots = [load_spelling_root(), load_morphology_root(), lesson_root('contrast'), lesson_root('family')]
        paths = {r['key']: {p[-1]['id']: p for p in iter_paths([r])} for r in roots}
        targets = {q['id']: q for q in get_questions()}
        labs = tree_lab.load_data()[0]
        pairs = {w['en']: w for w in compounds.get_compounds()}
        expected = defaultdict(set)
        for key, branches in paths.items():
            for path in branches.values():
                for w in path[-1]['words']:
                    expected[w['en']].add(key)
        self.assertEqual((len(expected), sum(len(modes) > 1 for modes in expected.values())), (1461, 128))
        actual = defaultdict(set)
        linked_questions = set()
        for en, senses in course_index().items():
            for row in senses.values():
                self.assertTrue(row['zh'], en)
                self.assertEqual(len(row['links']), len({link['url'] for link in row['links']}))
                for link in row['links']:
                    url = urlsplit(link['url'])
                    mode = link['mode']
                    params = dict(parse_qsl(url.query, keep_blank_values=True))
                    self.assertEqual((url.path, params['root']), ('/words/tree/', mode))
                    self.assertEqual(url.fragment, 'tree-panel' if mode in paths else 'tree-workspace')
                    if mode in paths:
                        path, card = select_word(paths[mode], params.get('branch'), params.get('word'), params.get('entry'))
                        self.assertEqual(card['en'], en)
                        if mode == 'morphology':
                            self.assertEqual(card['morph_id'], params['entry'])
                        else:
                            self.assertEqual(path[-1]['id'], params['branch'])
                        actual[en].add(mode)
                    elif mode == 'lab':
                        base = params['base']
                        route = params.get('change') or (params['prefix'], params['suffix'])
                        path = labs[base]['paths'][route]
                        self.assertIn(en, (base, path[-1][1]['en']))
                        self.assertEqual(link['url'], tree_lab.lab_url(base, route))
                    elif mode == 'compound':
                        w = pairs[params['word']]
                        self.assertIn(en, (w['en'], w['left'], w['right']))
                    else:
                        q = targets[params['question']]
                        self.assertEqual((q['kind'], q['word']), (params['kind'], en))
                        linked_questions.add(q['id'])
        self.assertEqual(actual, expected)
        self.assertEqual(linked_questions, targets.keys())
        for en, modes in expected.items():
            if len(modes) < 2:
                continue
            for source in modes:
                destinations = {link['mode'] for link in related_links(en, source)}
                self.assertNotIn(source, destinations)
                if en in ('train', 'lock', 'test'):
                    self.assertIn('explore', destinations)
                    self.assertFalse(destinations & (modes - {source}))
                else:
                    self.assertTrue(modes - {source} <= destinations, (en, source))

    def test_homographs_are_separate_and_exercises_follow_the_original_lesson(self):
        entries = explore_context('TRAIN', 1)['matches']
        noun, verb = [r for r in entries if r['en'] == 'train']
        self.assertIn('火车', noun['zh'])
        self.assertIn('训练', verb['zh'])
        self.assertEqual([link['mode'] for link in noun['links']], ['spelling', 'practice', 'practice'])
        self.assertEqual([link['mode'] for link in verb['links']], ['family', 'lab', 'practice'])
        self.assertNotIn('lab', {link['mode'] for link in related_links('lock', 'spelling')})
        self.assertEqual(len(course_index()['ring']), 2)
        self.assertNotIn('compound', {link['mode'] for link in related_links('ring', 'spelling')})

    def test_chinese_search_multiple_entries_pagination_and_missing_terms(self):
        self.assertEqual(explore_context('向日葵', 1)['matches'][0]['en'], 'sunflower')
        first = explore_context('prediction', None)['matches'][0]
        self.assertEqual(sum(link['mode'] == 'morphology' for link in first['links']), 3)
        page = self.client.get('/words/tree/?root=explore&q=a&page=2')
        self.assertEqual(page.context['matches'].number, 2)
        self.assertContains(page, '上一页')
        self.assertContains(page, '下一页')
        page = self.client.get('/words/tree/', {'root': 'explore', 'q': '<abc>', 'page': 'bad'})
        self.assertContains(page, '还没找到「&lt;abc&gt;」')
        self.assertNotContains(page, '<abc>')

    def test_word_card_links_are_shared_between_server_and_browser(self):
        for params, word in [({'word': 'write', 'root': 'spelling'}, 'write'),
                             ({'entry': 'prefix-re-rewrite'}, 'rewrite')]:
            page = self.client.get('/words/tree/', params)
            links = page.context['selected_related']
            self.assertEqual(links, page.context['link_map'][word])
            self.assertContains(page, '还可以这样学')
            for link in links:
                self.assertContains(page, link['title'])
        self.assertContains(self.client.get('/words/tree/?root=compound&word=sunflower'), '学一学 sun')
        self.assertContains(self.client.get('/words/tree/?root=lab&base=write&prefix=re'), 'question=apply-rewrite')


class TreeExplorePageTests(TestCase):
    """一词多学页命中单个词头时会查场景单词和教材词卡，需要测试库。"""

    def test_scope_uses_canonical_link_without_changing_local_search(self):
        params = {'root': 'spelling', 'branch': 'spelling-at', 'within': 'spelling-at', 'q': '  WRITE '}
        local = self.client.get('/words/tree/', params)
        self.assertEqual(local.context['match_count'], 0)
        result = self.client.get('/words/tree/', {**params, 'scope': 'all'})
        self.assertRedirects(result, '/words/tree/?root=explore&q=WRITE#tree-results', fetch_redirect_response=False)
        page = self.client.get(result.url)
        self.assertEqual(page.context['matches'][0]['en'], 'write')
        for text in ('拼写家族 · -ite', 'right / write', 'write / wrist', 'write → rewrite',
                     'question=homophone-write', 'question=spell-write'):
            self.assertContains(page, text)
        self.assertNotContains(page, 'data-bank-url')
        self.assertEqual(self.client.post('/words/tree/?root=explore').status_code, 405)
