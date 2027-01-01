import json
from copy import deepcopy
from xml.etree import ElementTree

from django.conf import settings
from django.core.exceptions import ImproperlyConfigured
from django.test import RequestFactory, SimpleTestCase, TestCase

from .compounds import SOURCE, compound_context, compound_url, get_compounds, validate


class CompoundDataTests(SimpleTestCase):
    def test_course_and_pairing_coverage(self):
        rows = get_compounds()
        self.assertEqual(len(rows), 100)
        self.assertEqual(len({row['topic'] for row in rows}), 10)
        self.assertEqual(len({row['en'] for row in rows}), 100)
        parts = {row[side]: row[side + '_ipa'] for row in rows for side in ('left', 'right')}
        self.assertEqual(len(parts), 128)
        self.assertEqual([parts[w] for w in ('bow', 'wind', 'house')], ['/bəʊ/', '/wɪnd/', '/haʊs/'])
        factory = RequestFactory()
        for row in rows:
            with self.subTest(word=row['en']):
                request = factory.get('/', {'left': row['left'], 'right': row['right']})
                result = compound_context(request)
                self.assertEqual(result['compound'], row)
                self.assertTrue(row['left_zh'] and row['right_zh'])
                self.assertIn(row['en'], row['example']['en'].lower())
                self.assertNotIn(row, result['compound_nearby'])
        kinds = {row['en']: row['kind'] for row in rows}
        self.assertEqual(kinds['classroom'], 'plain')
        self.assertEqual(kinds['rainbow'], 'image')
        self.assertEqual(kinds['butterfly'], 'special')

    def test_local_illustrations(self):
        folder = settings.BASE_DIR / 'static' / 'words' / 'compounds'
        for row in get_compounds():
            with self.subTest(word=row['en']):
                svg = ElementTree.parse(folder / (row['en'] + '.svg')).getroot()
                self.assertEqual(svg.tag, '{http://www.w3.org/2000/svg}svg')
                self.assertEqual(svg.get('viewBox'), '0 0 320 240')

    def test_reject_broken_words_and_unusable_examples(self):
        source = json.loads(SOURCE.read_text(encoding='utf-8'))
        for edit in (
            lambda d, rows: d.update(schema_version=0),
            lambda d, rows: d['parts'].pop('flower'),
            lambda d, rows: d['parts'].update(unused='多余词块'),
            lambda d, rows: d['part_ipa'].pop('flower'),
            lambda d, rows: d['part_ipa'].update(unused='/ɪ/'),
            lambda d, rows: d['part_ipa'].update(flower='ˈflaʊə'),
            lambda d, rows: rows.append(rows[0]),
            lambda d, rows: rows[0].update(en='sun'),
            lambda d, rows: rows[0].pop('ipa'),
            lambda d, rows: rows[0].update(ipa='/辅音/'),
            lambda d, rows: rows[0].update(kind='unknown'),
            lambda d, rows: rows[0].update(note=''),
            lambda d, rows: rows[0].update(zh=rows[1]['zh']),
            lambda d, rows: rows[0].update(example={'en': 'Sunflowers grow here.', 'zh': '这里长着向日葵。'}),
            lambda d, rows: rows[0]['example'].pop('zh'),
            lambda d, rows: rows[0]['example'].update(en='This is a sunflower. 这是向日葵。'),
        ):
            data = deepcopy(source)
            edit(data, data['groups'][0]['words'])
            with self.assertRaises(ImproperlyConfigured):
                validate(data)


class CompoundPageTests(TestCase):
    def test_default_and_word_links(self):
        page = self.client.get('/words/tree/?root=compound')
        self.assertNotIn('sessionid', page.cookies)
        self.assertContains(page, 'data-compound-link="', count=100)
        self.assertContains(page, 'data-compound-result="valid"')
        self.assertContains(page, 'data-compound-say="sunflower"')
        self.assertContains(page, 'words/compounds/sunflower.svg')
        self.assertContains(page, 'word=sunlight#tree-workspace')
        for en in ('sunflower', 'snowman', 'classroom', 'toothbrush', 'bookshelf', 'rainbow', 'butterfly'):
            with self.subTest(en=en):
                page = self.client.get(compound_url(en))
                word = page.context['compound']
                self.assertEqual(word['en'], en)
                self.assertContains(page, word['example']['zh'])
                for field in ('ipa', 'left_ipa', 'right_ipa'):
                    self.assertContains(page, f'<span class="compound-ipa" lang="en-GB">{word[field]}</span>',
                                        count=1, html=True)
                self.assertContains(page, word['kind_name'])
                self.assertContains(page, f'data-compound-say="{word["example"]["en"]}"')

    def test_pair_unknown_and_bad_query(self):
        page = self.client.get('/words/tree/?root=compound&left=Sun&right=LIGHT')
        self.assertEqual(page.context['compound']['en'], 'sunlight')
        page = self.client.get('/words/tree/?root=compound&left=sun&right=brush&mode=split')
        self.assertIsNone(page.context['compound'])
        self.assertContains(page, 'data-compound-result="unknown"')
        self.assertContains(page, '暂未收录')
        self.assertNotContains(page, 'data-compound-say=')
        self.assertNotContains(page, 'class="compound-ipa"')
        self.assertNotContains(page, 'data-split-game')
        nearby = {row['en'] for row in page.context['compound_nearby']}
        self.assertTrue({'sunflower', 'toothbrush'} <= nearby)
        for params in ({'word': '<x>'}, {'left': 'sun'}, {'left': 'sun', 'right': '<x>'}):
            page = self.client.get('/words/tree/', {'root': 'compound', **params})
            self.assertTrue(page.context['compound_fallback'])
            self.assertEqual(page.context['compound']['en'], 'sunflower')
            self.assertNotContains(page, '<x>')

    def test_split_choices_and_readable_answer(self):
        page = self.client.get(compound_url('butterfly', split=True))
        self.assertContains(page, 'data-split-at="6"')
        self.assertContains(page, 'data-cut="', count=8)
        self.assertContains(page, '<details data-split-answer>')
        self.assertContains(page, 'data-meaning="蝴蝶"', count=1)
        self.assertContains(page, '整词指蝴蝶')
        self.assertContains(page, '<span class="compound-ipa" lang="en-GB">/ˈbʌtəflaɪ/</span>', count=1, html=True)
        self.assertEqual(len(set(page.context['compound_options'])), 3)
        self.assertNotContains(page, 'data-compound-form')
        following = self.client.get(page.context['compound_next'])
        self.assertTrue(following.context['compound_split'])
        self.assertNotEqual(following.context['compound']['en'], 'butterfly')
