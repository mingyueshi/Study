from copy import deepcopy

from django.core.exceptions import ImproperlyConfigured
from django.test import SimpleTestCase, TestCase

from . import contrasts
from .tree_lessons import lesson_root, word_segments


class ContrastDataTests(SimpleTestCase):
    def test_all_six_kinds_and_40_pairs(self):
        lessons = lesson_root('contrast')['children']
        self.assertEqual(len(lessons), 40)
        self.assertEqual({lesson['kind'] for lesson in lessons}, contrasts.KINDS)
        pairs = {lesson['id']: lesson for lesson in lessons}
        self.assertEqual(pairs['contrast-snow-cow']['kind'], 'ending')
        self.assertEqual(pairs['contrast-right-write']['kind'], 'homophone')
        self.assertEqual(pairs['contrast-bread-meat']['kind'], 'letters')
        self.assertEqual(pairs['contrast-cap-cape']['kind'], 'final-e')
        self.assertEqual(pairs['contrast-ship-sheep']['kind'], 'vowel')
        self.assertEqual(pairs['contrast-knee-knife']['kind'], 'silent')

    def test_highlighted_ending_includes_final_consonants(self):
        data = deepcopy(contrasts.load_data())
        words = next(p['words'] for g in data['groups'] for p in g['pairs'] if p['id'] == 'food-good')
        self.assertEqual([w['sound'] for w in words], ['uːd', 'ʊd'])
        words[0]['sound'] = 'uː'
        with self.assertRaises(ImproperlyConfigured):
            contrasts.validate(data)

    def test_reject_ambiguous_questions_and_bad_marking(self):
        for key, change in [
            ('ending', {'focus': 'no'}), ('letters', {'sound': 'ʒ'}),
            ('homophone', {'ipa': '/rɪt/'}), ('vowel', {'focus': 'x'}),
            ('final-e', {'en': 'gap'}), ('silent', {'sound': 'k'}),
            ('homophone', {'example': {'en': 'Write right here.', 'zh': '写在这里。'}}),
        ]:
            with self.subTest(key=key, change=change):
                data = deepcopy(contrasts.load_data())
                group = next(g for g in data['groups'] if g['id'] == key)
                group['pairs'][0]['words'][0].update(change)
                with self.assertRaises(ImproperlyConfigured):
                    contrasts.validate(data)


class TreeLessonTests(TestCase):
    def test_care_tree_and_word_links_work_without_script(self):
        page = self.client.get('/words/tree/?root=family')
        self.assertEqual(page.context['active_branch'], 'family-care')
        self.assertEqual(page.context['lesson_number'], 1)
        self.assertContains(page, 'data-relative=', count=7)
        self.assertNotContains(page, 'data-contrast-quiz')
        self.assertNotIn('sessionid', page.cookies)
        link = next(w['url'] for w in page.context['nodes'] if w['en'] == 'carelessness')
        detail = self.client.get(link)
        self.assertEqual(detail.context['selected_word']['parent'], 'careless')
        self.assertContains(detail, 'careless<mark>ness</mark>')
        self.assertContains(detail, 'data-relative-card="carelessness">')
        self.assertContains(detail, '?q=carelessness')

    def test_pedigree_changes_and_links(self):
        words = {w['en']: w for lesson in lesson_root('family')['children'] for w in lesson['words']}
        for word, changes in [
            ('carefully', ['ly']), ('unhappy', ['un']), ('happiness', ['iness']), ('runner', ['ner']),
            ('happily', ['ily']), ('unhappily', ['ily']), ('creative', ['ive']), ('activate', ['ate']),
            ('movable', ['able']), ('reusable', ['able']), ('recyclable', ['able']), ('writer', ['er']),
            ('readability', ['ability']), ('spoken', ['o', 'en']), ('dishwasher', ['dish', 'er']),
            ('regrew', ['e']), ('understandably', ['bly']), ('danceable', ['able']),
        ]:
            with self.subTest(word=word):
                parts = word_segments(words[word])
                self.assertEqual(''.join(s for s, _ in parts), word)
                self.assertEqual([s for s, changed in parts if changed], changes)
        read = self.client.get('/words/tree/?branch=family-read')
        self.assertContains(read, 'data-relative="read" data-pronounce="reed"')
        self.assertContains(read, 'href="?root=family&amp;branch=family-write#tree-workspace"')

    def test_homophones_use_sentence_and_preserve_pair_in_search(self):
        page = self.client.get('/words/tree/?root=contrast&q=write')
        rows = page.context['search_results']
        self.assertEqual(len(rows), 2)
        self.assertEqual(len({row['url'] for row in rows}), 2)
        detail = self.client.get(rows[0]['url'])
        self.assertEqual(detail.context['active_branch'], 'contrast-right-write')
        self.assertContains(detail, 'data-kind="homophone"')
        self.assertContains(detail, 'data-contrast-word="write" aria-current="true"')
        self.assertContains(detail, '听句子')
        self.assertContains(detail, 'data-choice=', count=2)
        self.assertContains(detail, 'Turn right at the corner.')
        self.assertContains(detail, '把你的名字写在这里。')

    def test_scoped_search_fallback_and_word_only_deep_links(self):
        page = self.client.get('/words/tree/?root=family&within=family-care&q=粗心')
        self.assertTrue(page.context['search_results'])
        for row in page.context['search_results']:
            self.assertIn('within=family-care', row['url'])
        self.assertEqual(self.client.get('/words/tree/?root=family&word=UNHAPPY').context['active_branch'],
                         'family-happy')
        self.assertEqual(self.client.get('/words/tree/?root=contrast&branch=bad').context['active_branch'],
                         'contrast-snow-cow')
        page = self.client.get('/words/tree/?branch=contrast-write-wrist&word=write')
        self.assertEqual(page.context['lesson']['kind'], 'silent')
        self.assertContains(page, '不单独发音')
        self.assertRedirects(self.client.get('/words/tree/?word=write'), '/words/?word=write',
                             fetch_redirect_response=False)
