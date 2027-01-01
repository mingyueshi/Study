import json
from collections import Counter
from copy import deepcopy

from django.core.exceptions import ImproperlyConfigured
from django.test import SimpleTestCase, TestCase

from . import pedigrees
from .tree_lab import SOURCE, lab_url, load_data, validate


class WordLabDataTests(SimpleTestCase):
    def test_lesson_coverage_and_steps(self):
        labs, prefixes, suffixes = load_data()
        trees = pedigrees.load_data()['trees']
        self.assertEqual(list(labs), [tree['id'] for tree in trees])
        self.assertEqual((len(labs), len(prefixes), len(suffixes)), (100, 10, 26))
        self.assertEqual(list(Counter(lab['topic'] for lab in labs.values()).values()), [10] * 10)
        self.assertEqual(sum(len(lab['paths']) - 1 for lab in labs.values()), 417)
        self.assertEqual(sum(len(lab['errors']) for lab in labs.values()), 183)
        self.assertEqual(sum(isinstance(key, str) for lab in labs.values() for key in lab['paths']), 41)
        targets = set()
        for base, lesson in labs.items():
            self.assertIn(lesson['demo'], lesson['paths'])
            self.assertNotEqual(lesson['demo'], ('', ''))
            for pair, steps in lesson['paths'].items():
                with self.subTest(base=base, pair=pair):
                    self.assertEqual(steps[0][1]['en'], base)
                    result = steps[-1][1]['en']
                    self.assertNotIn(result, targets)
                    targets.add(result)
                    if isinstance(pair, str):
                        self.assertEqual(result, pair)
                        self.assertEqual(steps[-1][0], 'change')
                        self.assertTrue(steps[-1][1]['stage'])
                    else:
                        self.assertEqual(len(steps), 1 + sum(bool(part) for part in pair))
                    for (_, parent), (_, child) in zip(steps, steps[1:]):
                        self.assertEqual(child['parent'], parent['en'])
            for pair, (replacement, reason) in lesson['errors'].items():
                self.assertNotIn(pair, lesson['paths'])
                self.assertIn(replacement, lesson['paths'])
                self.assertTrue(reason)

    def test_reject_incomplete_foreign_and_duplicate_family_changes(self):
        source = json.loads(SOURCE.read_text(encoding='utf-8'))
        for edit in (
            lambda row: row.update(demo='beauty'),
            lambda row: row.update(demo='unknown'),
            lambda row: row.update(forms=[], changes=[]),
            lambda row: row.update(changes=[['imaginary', '形容词']]),
            lambda row: row.update(changes=[['beautiful', '重复']]),
            lambda row: row.update(changes=[['beautifully', '加 -er']]),
            lambda row: row.update(changes=[['beautifully', '<html>']]),
            lambda row: row.update(changes=[['beautifully']]),
            lambda row: row.update(changes=[['beautified', '过去式']]),
            lambda row: row.update(changes=None),
        ):
            data = deepcopy(source)
            beauty = next(row for row in data['lessons'] if row['base'] == 'beauty')
            edit(beauty)
            with self.assertRaises(ImproperlyConfigured):
                validate(data)

    def test_reject_mismatched_paths_mistakes_and_missing_components(self):
        source = json.loads(SOURCE.read_text(encoding='utf-8'))
        for edit in (
            lambda d: d['lessons'].append(d['lessons'][0]),
            lambda d: d['prefixes'].pop('un'),
            lambda d: d['suffixes'].update(abc='无示例'),
            lambda d: d['lessons'][0]['forms'].pop(1),
            lambda d: d['lessons'][0]['forms'].__setitem__(0, ['un', 'ly', 'unhappiness']),
            lambda d: d['lessons'][0]['forms'].append(['im', '', 'unhappy']),
            lambda d: d['lessons'][0]['forms'].append(['', 'ing', 'reading']),
            lambda d: d['lessons'][0]['mistakes'].append(['un', 'ness', 'happy', '矛盾的讲解']),
            lambda d: d['lessons'][0]['mistakes'].append(['un', 'ing', 'writer', '错误跳转']),
            lambda d: d['lessons'][0]['mistakes'].append(['un', 'ing', 'happy', '']),
        ):
            data = deepcopy(source)
            edit(data)
            with self.assertRaises(ImproperlyConfigured):
                validate(data)


class WordLabPageTests(TestCase):
    def test_default_lesson_and_step_marking(self):
        page = self.client.get('/words/tree/?root=lab')
        self.assertNotIn('sessionid', page.cookies)
        self.assertContains(page, 'data-lab-result="valid"')
        self.assertContains(page, 'data-lab-base="', count=100)
        self.assertContains(page, 'data-lab-step', count=3)
        self.assertContains(page, '<mark>un</mark>happy')
        self.assertContains(page, 'unhapp<mark>iness</mark>')
        self.assertContains(page, '辅音字母 p')
        self.assertContains(page, 'data-lab-say="unhappiness"')
        self.assertContains(page, 'branch=family-happy&amp;word=unhappiness')
        self.assertEqual([w['en'] for w in page.context['lab_steps']], ['happy', 'unhappy', 'unhappiness'])

    def test_base_only_and_both_orders_support_deep_links(self):
        for base, pair, words in [
            ('happy', ('', ''), ['happy']),
            ('happy', ('', 'ly'), ['happy', 'happily']),
            ('move', ('im', 'able'), ['move', 'movable', 'immovable']),
            ('use', ('re', 'able'), ['use', 'reuse', 'reusable']),
            ('read', ('un', 'able'), ['read', 'readable', 'unreadable']),
            ('run', ('', 'er'), ['run', 'runner']),
            ('imagine', ('', 'ation'), ['imagine', 'imagination']),
            ('communicate', ('mis', 'ion'), ['communicate', 'communication', 'miscommunication']),
            ('patient', ('im', 'ly'), ['patient', 'impatient', 'impatiently']),
        ]:
            with self.subTest(base=base, pair=pair):
                page = self.client.get(lab_url(base, pair))
                self.assertEqual([w['en'] for w in page.context['lab_steps']], words)
                self.assertEqual([part['selected'] for part in page.context['lab_parts']], [pair[0], base, pair[1]])
        page = self.client.get(lab_url('read', ('re', '')))
        self.assertContains(page, 'entry=prefix-re-reread')
        self.assertContains(page, 'data-lab-say="reed"')

    def test_steps_display_the_reading_from_the_morphology_card(self):
        for base, prefix, expected in [
            ('read', 're', '/ˌriːˈriːd/'), ('read', 'mis', '/ˌmɪsˈriːd/'), ('grow', 'out', '/ˌaʊtˈɡrəʊ/'),
        ]:
            with self.subTest(base=base, prefix=prefix):
                page = self.client.get(lab_url(base, (prefix, '')))
                self.assertEqual(page.context['lab_steps'][-1]['ipa'], expected)
                self.assertContains(page, f'<p class="lab-ipa" lang="en-GB">{expected}</p>', html=True)

    def test_special_changes_do_not_invent_affixes_or_link_sibling_words(self):
        for base, target, words, labels in [
            ('know', 'knew', ['know', 'knew'], ['词基', '过去式']),
            ('know', 'known', ['know', 'known'], ['词基', '表示已知']),
            ('know', 'unknown', ['know', 'known', 'unknown'], ['词基', '表示已知', '加 un-']),
            ('decide', 'decision', ['decide', 'decision'], ['词基', '名词形式']),
            ('beauty', 'beautifully', ['beauty', 'beautiful', 'beautifully'], ['词基', '加 -ful', '再加 -ly']),
            ('succeed', 'successful', ['succeed', 'success', 'successful'], ['词基', '名词形式', '加 -ful']),
            ('strong', 'strengthen', ['strong', 'strength', 'strengthen'], ['词基', '名词形式', '加 -en']),
            ('lead', 'led', ['lead', 'led'], ['词基', '过去式']),
        ]:
            with self.subTest(target=target):
                url = lab_url(base, target)
                page = self.client.get(url)
                self.assertEqual(page.context['lab_change'], target)
                if base in ('know', 'decide'):
                    self.assertContains(page, '这组词要单独观察')
                    self.assertNotContains(page, '可以在上面选择词缀')
                else:
                    self.assertContains(page, '可以在上面选择词缀')
                self.assertEqual([part['selected'] for part in page.context['lab_parts']], ['', base, ''])
                self.assertEqual([w['en'] for w in page.context['lab_steps']], words)
                self.assertEqual([w['stage'] for w in page.context['lab_steps']], labels)
                selected = next(row for row in page.context['lab_choices'][base] if row['word'] == target)
                self.assertTrue(selected['change'])
                self.assertEqual(selected['url'], url)
                self.assertContains(page, f'branch=family-{base}&amp;word={target}')

    def test_correction_to_special_change_and_invalid_parameters(self):
        for base, suffix, target in [('know', 'ed', 'knew'), ('lead', 'ed', 'led'),
                                     ('beauty', 'ly', 'beautifully'), ('strong', 'en', 'strengthen')]:
            wrong = self.client.get(lab_url(base, ('', suffix)))
            self.assertEqual(wrong.context['lab_result'], 'invalid')
            self.assertEqual(wrong.context['lab_correction']['url'], lab_url(base, target))
        for extra in ({'change': 'knew', 'prefix': 'un'}, {'change': 'led'}, {'change': '<foo>'}):
            page = self.client.get('/words/tree/', {'root': 'lab', 'base': 'know', **extra})
            self.assertTrue(page.context['lab_fallback'])
            self.assertEqual(page.context['lab_word']['en'], 'unhappiness')
            self.assertNotContains(page, '<foo>')

    def test_explicit_error_unknown_and_out_of_range_are_distinct(self):
        wrong = self.client.get(lab_url('happy', ('im', '')))
        self.assertContains(wrong, 'data-lab-result="invalid"')
        self.assertNotContains(wrong, 'data-lab-step')
        corrected = self.client.get(wrong.context['lab_correction']['url'])
        self.assertEqual(corrected.context['lab_word']['en'], 'unhappy')
        unknown = self.client.get(lab_url('happy', ('re', '')))
        self.assertContains(unknown, 'data-lab-result="unknown"')
        self.assertContains(unknown, '暂未收录')
        self.assertNotContains(unknown, 'data-lab-suggestion')
        self.assertNotContains(unknown, 'data-lab-say=')
        bad = self.client.get('/words/tree/', {'root': 'lab', 'base': 'ghost', 'prefix': '<x>'})
        self.assertTrue(bad.context['lab_fallback'])
        self.assertEqual(bad.context['lab_word']['en'], 'unhappiness')
        self.assertNotContains(bad, '<x>')
