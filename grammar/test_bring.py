import json

from django.conf import settings
from django.core.exceptions import ImproperlyConfigured
from django.test import SimpleTestCase, TestCase
from django.urls import reverse
from django.utils.html import escape

from config.test_helpers import assert_home_contains
from . import bring


class BringTopicTests(SimpleTestCase):
    def test_overview_before_trips_uses_the_cards_and_phrases(self):
        response = self.client.get(reverse('english-bring'))
        html = response.content.decode()
        self.assertLess(html.index('id="overview"'), html.index('id="trips"'))
        self.assertLess(html.index('href="#overview"'), html.index('href="#trips"'))
        section = html.split('id="overview"', 1)[1].split('</section>', 1)[0]
        self.assertEqual(section.count('scope="col"'), 6)
        self.assertEqual(section.count('scope="row"'), 4)
        self.assertEqual(section.count('data-sp-say='), 12)
        self.assertEqual(section.count('class="overview-pos">v. 动词'), 4)
        rows = response.context['overview']
        self.assertEqual([(row['word'], row['ipa']) for row in rows], [
            ('bring', 'brɪŋ'), ('take', 'teɪk'), ('carry', 'ˈker.i'), ('fetch', 'fetʃ'),
        ])
        for row, markup in zip(rows, section.split('<th scope="row">')[1:]):
            word = row['word']
            example = next(p for p in response.context['phrases'] if p['id'] == word)
            for text in (word, bring.FORMS[word][2], example['en']):
                self.assertIn(f'data-sp-say="{escape(text)}"', markup)
            for text in (f"/{row['ipa']}/", row['meaning'], row['usage'], example['zh']):
                self.assertIn(escape(text), markup)

    def test_trip_keeps_the_same_route_when_the_speaker_changes(self):
        url = reverse('english-bring')
        response = self.client.get(url)
        self.assertContains(response, 'bring、take、carry、fetch 都是「拿」吗？')
        self.assertContains(response, '返回英语语法', count=1)
        self.assertContains(response, 'data-sidebar-layout=".sp-sidebar"')
        self.assertNotIn(settings.SESSION_COOKIE_NAME, response.cookies)
        self.assertEqual(self.client.post(url).status_code, 405)
        self.assertEqual(self.client.head(url).status_code, 200)
        for trip in response.context['trips']:
            item, start, end = bring.TRIPS[trip['id']]
            self.assertEqual([side['photo']['id'] for side in trip['sides']], [start, end])
            for who, verb in zip(trip['sides'], ('take', 'bring')):
                sentence = who['example']
                self.assertEqual(sentence['word'], verb)
                self.assertIn(item, sentence['en'])
                self.assertContains(response, f'data-sp-say="{escape(sentence["en"])}"')
        self.assertContains(response, 'data-trip-side=', count=4)
        self.assertContains(response, 'data-trip-pick=', count=8)

    def test_credits_and_examples_match_the_exercises(self):
        response = self.client.get(reverse('english-bring'))
        topic = response.context
        self.assertEqual(len(topic['photos']), 12)
        self.assertNotContains(response, 'english_speaking/photos/')
        for key, photo in topic['photos'].items():
            self.assertContains(response, photo['src'])
            self.assertContains(response, f'id="credit-{key}"', count=1)
            self.assertContains(response, f'href="#credit-{key}"')
            for field in ('url', 'license_url'):
                self.assertContains(response, f'href="{escape(photo[field])}"')
        for card in topic['words']['cards']:
            self.assertEqual([item['word'] for item in card['examples']], list(bring.FORMS[card['id']]))
            for label, form in card['forms']:
                self.assertContains(response, f'aria-label="朗读{label} {form}"')
            self.assertNotContains(response, f'data-sp-say="{escape(card["wrong"]["bad"])}"')
        self.assertEqual(len(topic['phrases']), 16)
        self.assertEqual(len(topic['pairs']['items']), 6)
        self.assertEqual(len(topic['quiz']['questions']), 24)
        self.assertContains(response, 'data-sp-quiz="bring-quiz"')
        for question in topic['quiz']['questions']:
            self.assertContains(response, f'id="{question["target"]}"', count=1)

    def test_snow_story_separates_original_lines_from_the_new_reply(self):
        response = self.client.get(reverse('english-bring'))
        self.assertContains(response, '/books/primary-english-first/?unit=4a-u3&amp;tab=texts')
        book = bring.DATA_PATH.with_name('english-data.js').read_text(encoding='utf-8')
        story = book.split("id: '4a-u3-d3'", 1)[1].split("id: '4a-u4-d1'", 1)[0].replace("\\'", "'")
        reading = response.context['reading']
        for line in reading['lines']:
            self.assertIn(f"en: '{line['en']}', zh: '{line['zh']}'", story)
            self.assertContains(response, f'data-sp-say="{escape(line["en"])}"')
        self.assertNotIn(reading['reply']['en'], story)
        self.assertContains(response, '试着续写一句')
        self.assertContains(response, 'data-sp-say="Liu Fei brings the snow to us!"')

    def test_rejects_inconsistent_places_forms_and_references(self):
        for change, error in [
            (lambda d: d['cards'][0].pop('overview'), '概览'),
            (lambda d: d['cards'][1]['overview'].update(ipa='/teɪk/'), '概览'),
            (lambda d: d['cards'][2]['overview'].update(meaning='carry'), '概览'),
            (lambda d: d['cards'][3]['overview'].update(usage=''), '概览'),
            (lambda d: d['trips'].reverse(), '两条路线'),
            (lambda d: d['trips'][0]['sides'].reverse(), '方向'),
            (lambda d: d['trips'][0]['sides'][1]['sentence'].update(after=' the cake here.'), '物品'),
            (lambda d: d['cards'][2]['examples'][2].update(word='carryed'), '唯一的目标动词'),
            (lambda d: d['pairs'][2]['a'].update(en='carried a box'), '对照的词形'),
            (lambda d: d['pairs'][0]['a'].update(photo='none'), '没有对应照片'),
            (lambda d: d['phrases'][0].update(en='bring it here and carry it'), '搭配与动词'),
            (lambda d: d['reading']['lines'].pop(), '雪天课文'),
            (lambda d: d['reading']['reply'].update(word='takes'), '补写'),
        ]:
            data = json.loads(bring.DATA_PATH.read_text(encoding='utf-8'))
            change(data)
            with self.subTest(error=error), self.assertRaisesMessage(ImproperlyConfigured, error):
                bring.prepare_topic(data)


class BringEntryTests(TestCase):
    def test_catalogue_grammar_and_mnemonic_entries(self):
        links = ('href="/english-bring/"', 'href="/english-speaking/"')
        assert_home_contains(self, *links, area='english')
        for route, params in [('grammar', {}), ('grammar', {'chapter': 'basics'}), ('english-mnemonics', {})]:
            with self.subTest(route=route, params=params):
                response = self.client.get(reverse(route), params)
                for link in links:
                    self.assertContains(response, link)
        self.assertContains(self.client.get(reverse('english-mnemonics')), 'id="bring-take"', count=1)
