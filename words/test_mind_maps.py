import json

from django.conf import settings
from django.core.exceptions import ImproperlyConfigured
from django.templatetags.static import static
from django.test import SimpleTestCase, TestCase, override_settings
from django.urls import reverse
from django.utils.html import escape

from . import mind_maps


class MindMapContentTests(SimpleTestCase):
    def test_three_maps_are_ready_for_photo_prompts_and_bilingual_examples(self):
        data = mind_maps.read_json(mind_maps.SOURCE)
        maps = mind_maps.validate(data)
        self.assertEqual([(chart['en'], len(chart['nodes'])) for chart in maps],
                         [('take', 6), ('School', 8), ('happy', 8)])
        self.assertEqual([n['id'] for n in maps[1]['nodes']],
                         ['teacher', 'student', 'read', 'write', 'book', 'notebook', 'classroom', 'library'])
        self.assertEqual(json.loads(json.dumps(maps)), maps)
        for chart in maps:
            for node in chart['nodes']:
                with self.subTest(chart=chart['id'], node=node['id']):
                    photo = node['photo']
                    self.assertTrue(photo['src'].startswith(static('english_')))
                    self.assertTrue(photo['url'].startswith('https://'))
                    self.assertTrue(photo['license_url'].startswith('https://'))
                    self.assertRegex(photo['alt'], '[一-龥]')
                    self.assertRegex(node['sentence'], '[A-Za-z]')
                    self.assertRegex(node['translation'], '[一-龥]')
                    self.assertNotRegex(node['hint'], '[A-Za-z]')

    def test_invalid_or_ambiguous_exercises_are_rejected(self):
        for field, value in [('id', '../take'), ('photo', '../classroom'),
                             ('ipa', ''), ('en', ''), ('note', None), ('translation', ' '), ('hint', 'take a bus')]:
            with self.subTest(field=field, value=value):
                data = mind_maps.read_json(mind_maps.SOURCE)
                data[0]['nodes'][0][field] = value
                with self.assertRaises(ImproperlyConfigured):
                    mind_maps.validate(data)
        for field in ('id', 'en'):
            with self.subTest(duplicate=field):
                data = mind_maps.read_json(mind_maps.SOURCE)
                nodes = data[-1]['nodes']
                nodes[1][field] = nodes[0][field]
                with self.assertRaises(ImproperlyConfigured):
                    mind_maps.validate(data)
        data = mind_maps.read_json(mind_maps.SOURCE)
        data[1]['nodes'].reverse()
        with self.assertRaisesRegex(ImproperlyConfigured, 'School'):
            mind_maps.validate(data)

    def test_school_has_one_phrase_for_each_action_and_object(self):
        data = mind_maps.read_json(mind_maps.SOURCE)
        patterns = data[1]['patterns']
        patterns['read-notebook']['phrase'] = 'a book'
        with self.assertRaisesRegex(ImproperlyConfigured, '缺少物品名'):
            mind_maps.validate(data)
        del patterns['read-notebook']
        with self.assertRaisesRegex(ImproperlyConfigured, '四种动宾搭配'):
            mind_maps.validate(data)

    def test_photo_must_be_local_and_carry_attribution_and_a_license(self):
        with self.assertRaises(ImproperlyConfigured):
            mind_maps.resolve_photo('alias/camera', {'alias': {'camera': {'topic': 'borrow'}}})
        photo = mind_maps.read_json(mind_maps.SOURCE.with_name('english-bring-photos.json'))['classroom']
        for field, value in [('file', '../classroom.jpg'), ('file', 'no-such-photo.jpg'), ('license', ''),
                             ('author', None), ('url', 'javascript:void(0)'), ('license_url', 'https://')]:
            with self.subTest(field=field, value=value), self.assertRaises(ImproperlyConfigured):
                mind_maps.resolve_photo('bring/classroom', {'bring': {'classroom': {**photo, field: value}}})


class MindMapPageTests(SimpleTestCase):
    def test_get_is_read_only_and_defaults_to_take(self):
        url = reverse('word-mind-maps')
        self.assertEqual(url, '/words/maps/')
        page = self.client.get(url)
        self.assertContains(page, '英语单词思维导图')
        self.assertEqual(page.context['study_area'], 'english')
        self.assertEqual(page.context['current']['id'], 'take')
        self.assertIsNone(page.context['selected'])
        self.assertNotIn(settings.SESSION_COOKIE_NAME, page.cookies)
        self.assertEqual(self.client.post(url).status_code, 405)

    @override_settings(ALLOWED_HOSTS=['study.example.com'], STATIC_URL='/study-assets/')
    def test_relative_navigation_and_local_photos_follow_the_site_configuration(self):
        for key in ('take', 'school', 'happy'):
            with self.subTest(key=key):
                page = self.client.get(reverse('word-mind-maps'), {'map': key},
                                       secure=True, HTTP_HOST='study.example.com')
                current = page.context['current']
                self.assertContains(page, f'data-map="{key}"')
                self.assertContains(page, f'data-say="{current["en"]}"')
                for chart in page.context['maps']:
                    self.assertContains(page, f'href="?map={chart["id"]}"')
                for node in current['nodes']:
                    photo = node['photo']
                    self.assertTrue(photo['src'].startswith('/study-assets/english_'))
                    self.assertContains(page, f'src="{photo["src"]}"')
                    self.assertContains(page, f'href="{escape(photo["url"])}"')
                    self.assertContains(page, f'href="{escape(photo["license_url"])}"')
                    self.assertContains(page, f'data-say="{escape(node["en"])}"')

    def test_node_selection_is_scoped_to_its_map(self):
        url = reverse('word-mind-maps')
        page = self.client.get(url, {'map': 'school', 'node': 'teacher'})
        self.assertEqual(page.context['current']['en'], 'School')
        self.assertEqual(page.context['selected']['en'], 'teacher')
        self.assertContains(page, 'data-selected="teacher"')
        for key, node, expected in [('happy', 'teacher', 'happy'), ('school', 'not-found', 'school'),
                                    ('unknown', 'teacher', 'take')]:
            with self.subTest(key=key, node=node):
                response = self.client.get(url, {'map': key, 'node': node})
                self.assertEqual(response.context['current']['id'], expected)
                self.assertIsNone(response.context['selected'])


class MindMapEntryTests(TestCase):
    def test_new_topic_sits_in_english_alongside_the_word_tree(self):
        page = self.client.get('/', {'area': 'english'})
        self.assertContains(page, '英语单词思维导图')
        self.assertContains(page, 'href="/words/maps/"')
        self.assertContains(page, 'href="/words/tree/"')
        self.assertNotContains(self.client.get('/', {'area': 'math'}), 'href="/words/maps/"')
