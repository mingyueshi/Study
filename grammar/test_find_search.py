import json

from django.core.exceptions import ImproperlyConfigured
from django.template.loader import render_to_string
from django.test import SimpleTestCase

from . import find_search


class FindSearchTests(SimpleTestCase):
    def setUp(self):
        keys = [*find_search.TARGETS, *find_search.TARGETS.values()]
        self.photos = {key: {'id': key, 'src': f'{key}.jpg', 'caption': '原图注'} for key in keys}

    def test_place_target_and_combined_answers_use_the_same_two_nouns(self):
        scenes = find_search.prepare_search(self.photos)['scenes']
        self.assertEqual([scene['id'] for scene in scenes], ['bag', 'drawer', 'field'])
        for scene, (start, place, target) in zip(scenes, [
            ('I searched', 'my bag', 'my keys'),
            ('I searched', 'the drawer', 'my glasses'),
            ('We searched', 'the field', 'the ball'),
        ]):
            self.assertEqual(scene['place']['photo']['id'], scene['id'])
            self.assertEqual(scene['target']['photo']['id'], find_search.TARGETS[scene['id']])
            self.assertEqual({line['kind']: line['en'] for line in scene['lines']}, {
                'place': f'{start} {place}.', 'target': f'{start} for {target}.',
                'both': f'{start} {place} for {target}.',
            })
            for line in scene['lines']:
                pieces = [scene['blocks'][name] for name in line['parts'].split()]
                self.assertEqual(line['en'], ' '.join([start, *pieces]) + '.')
                self.assertEqual(line['en'], line['before'] + line['word'] + line['after'])
        self.assertTrue(all(photo['caption'] == '原图注' for photo in self.photos.values()))

    def test_photos_and_nine_complete_sentences_are_visible_without_scripts(self):
        lesson = find_search.prepare_search(self.photos)
        html = render_to_string('english_find/_search.html', {'search': lesson})
        self.assertIn('id="search"', html)
        self.assertEqual(html.count('data-search-game hidden'), 3)
        self.assertEqual(html.count('data-search-pick='), 9)
        self.assertEqual(html.count('data-search-answer='), 9)
        self.assertEqual(html.count('data-sp-say='), 9)
        for key in self.photos:
            self.assertIn(f'href="#credit-{key}"', html)
        for scene in lesson['scenes']:
            self.assertIn(f'id="search-{scene["id"]}"', html)
            for line in scene['lines']:
                self.assertIn(f'data-search-parts="{line["parts"]}"', html)
                self.assertIn(f'data-sp-say="{line["en"]}"', html)

    def test_rejects_missing_or_inconsistent_nouns_and_translations(self):
        for change, error in [
            (lambda data: data.pop('tip'), '说明或提示'),
            (lambda data: data['scenes'].pop(), '书包、抽屉和球场'),
            (lambda data: data['scenes'][0].pop('subject'), '主语'),
            (lambda data: data['scenes'][1]['target'].update(en='for my glasses'), '英文词块'),
            (lambda data: data['scenes'][1]['place'].update(en='the field'), '英文词块'),
            (lambda data: data['scenes'][2]['lines'].update(place='我在找球。'), '译文'),
            (lambda data: data['scenes'][0]['lines'].update(both='我搜了书包。'), '译文'),
        ]:
            data = json.loads(find_search.DATA_PATH.read_text(encoding='utf-8'))
            change(data)
            with self.subTest(error=error), self.assertRaisesMessage(ImproperlyConfigured, error):
                find_search._prepare(data, self.photos)
        self.photos.pop('keys')
        with self.assertRaisesMessage(ImproperlyConfigured, '没有对应照片'):
            find_search.prepare_search(self.photos)
