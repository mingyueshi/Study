import json
import re
from collections import Counter

from django.conf import settings
from django.core.exceptions import ImproperlyConfigured
from django.test import SimpleTestCase, TestCase
from django.urls import reverse
from django.utils.html import escape

from config.test_helpers import assert_home_contains
from . import good


class GoodTests(SimpleTestCase):
    def test_opening_table_describes_adjectives_and_adverbs(self):
        url = reverse('english-good')
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
        self.assertNotIn(settings.SESSION_COOKIE_NAME, response.cookies)
        self.assertEqual(self.client.head(url).status_code, 200)
        self.assertEqual(self.client.post(url).status_code, 405)
        self.assertContains(response, '返回英语语法', count=1)
        html = response.content.decode()
        overview = html.split('id="overview"', 1)[1].split('</table>', 1)[0]
        self.assertNotIn('过去式', overview)
        self.assertNotIn('第三人称单数', overview)
        anchors = ('overview', 'studio', 'words', 'replies', 'pairs', 'phrases', 'reading', 'quiz', 'extensions')
        positions = [html.index(f'id="{key}"') for key in anchors]
        self.assertEqual(positions, sorted(positions))
        rows = response.context['overview']
        self.assertEqual([(r['word'], r['ipa']) for r in rows], [
            ('good', 'ɡʊd'), ('nice', 'naɪs'), ('well', 'wel'), ('fine', 'faɪn'), ('great', 'ɡreɪt'),
        ])
        cards = response.context['words']['cards']
        for row, card in zip(rows, cards):
            self.assertIn('形容词', row['pos'])
            self.assertEqual('副词' in row['pos'], row['word'] in ('well', 'fine'))
            self.assertEqual(row['example']['id'], row['word'])
            self.assertEqual([label for label, form in card['forms']], ['原级', '比较级', '最高级'])
            self.assertNotContains(response, f'data-sp-say="{escape(card["wrong"]["bad"])}"')
            self.assertEqual({ex['family'] for ex in card['examples']}, {row['word']})
        self.assertEqual(Counter(p['id'] for p in response.context['phrases']), dict.fromkeys(good.WORDS, 5))
        self.assertEqual(len(response.context['extensions']), 2)

    def test_shuffled_tiles_rebuild_all_nine_spoken_examples(self):
        scenes = good.load_topic()['studio']
        self.assertEqual([scene['photo']['id'] for scene in scenes], ['swim', 'guitar', 'art'])
        for scene in scenes:
            for line, word in zip(scene['lines'], ['good', 'well', 'great']):
                self.assertEqual(line['example']['word'], word)
                self.assertEqual(line['example']['en'], ' '.join(line['parts']) + line['end'])
        self.assertEqual(scenes[0]['lines'][1]['example']['en'], 'Mia swims well.')

    def test_original_dialogues_translations_and_links_match_textbook(self):
        book = good.DATA_PATH.with_name('english-data.js').read_text(encoding='utf-8')
        for row in good.load_topic()['reading']:
            with self.subTest(story=row['id']):
                story = book.split(f"id: '{row['id']}'", 1)[1].split('    ],', 1)[0]
                self.assertIn(f"zh: '{row['title']}'", story)
                source = row['source']
                original = source['en'].replace("'", "\\'")
                self.assertTrue(any(f"who: '{row['speaker']}'" in line
                                    and f"en: '{original}', zh: '{source['zh']}'" in line
                                    for line in story.splitlines()))
                self.assertIn(f"unit={row['id'].rsplit('-', 1)[0]}&tab=texts#dialogue-", row['url'])
                self.assertNotEqual(source['en'], row['extra']['en'])

    def test_deep_links_photos_reviews_and_related_reading(self):
        response = self.client.get('/english-good/')
        html = response.content.decode()
        ids = re.findall(r'\sid="([^"]+)"', html)
        self.assertEqual(len(ids), len(set(ids)))
        self.assertContains(response, 'data-sp-question=', count=30)
        self.assertContains(response, 'data-sp-quiz="good-quiz"')
        for row in response.context['quiz']['questions']:
            self.assertIn(row['target'], ids)
        for key, photo in response.context['photos'].items():
            self.assertIn(f'credit-{key}', ids)
            self.assertContains(response, f'href="#credit-{key}"')
            self.assertContains(response, photo['src'])
        for link in response.context['links']:
            self.assertContains(response, f'href="{escape(link["url"])}"')
            if link.get('anchor'):
                self.assertContains(self.client.get(link['url']), f'id="{link["anchor"]}"')

    def test_invalid_sources_rejected(self):
        for change, message in [
            (lambda d: d['cards'][0]['forms'].__setitem__(1, 'gooder'), '不规则比较级'),
            (lambda d: d['cards'][1]['examples'][0].update(word='great'), '例句与词卡不符'),
            (lambda d: d['studio'][0]['lines'][0]['parts'].remove('good'), '独立词块'),
            (lambda d: d['studio'][0]['lines'][0].update(end=None), '游泳池第 1 句 标点'),
            (lambda d: d['studio'][1]['lines'][0].update(end='?'), '标点'),
            (lambda d: d['studio'][2]['lines'].pop(), '三种说法'),
            (lambda d: d['phrases'].append(d['phrases'][0]), '不能重复'),
            (lambda d: d['reading'][0].update(anchor='missing'), '原文定位'),
            (lambda d: d['pairs'][1]['a'].update(photo='missing'), '没有对应照片'),
            (lambda d: d['cards'][3].pop('pos'), '讲解或纠错'),
        ]:
            data = json.loads(good.DATA_PATH.read_text(encoding='utf-8'))
            change(data)
            with self.subTest(message=message), self.assertRaisesMessage(ImproperlyConfigured, message):
                good.prepare_topic(data)


class GoodNavigationTests(TestCase):
    def test_entries_from_english_and_grammar(self):
        assert_home_contains(self, 'href="/english-good/"', 'href="/english-cut/"', area='english')
        for route, query in [('grammar', {}), ('grammar', {'chapter': 'basics'}),
                             ('grammar', {'chapter': 'adjectives'}), ('english-mnemonics', {})]:
            with self.subTest(route=route, query=query):
                page = self.client.get(reverse(route), query)
                self.assertContains(page, 'href="/english-good/"', count=1)
                if query.get('chapter') == 'adjectives':
                    self.assertContains(page, 'href="/english-senses/"')
                else:
                    self.assertContains(page, 'href="/english-cut/"')
