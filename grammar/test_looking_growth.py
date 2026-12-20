import json

from django.core.exceptions import ImproperlyConfigured
from django.template.loader import render_to_string
from django.test import SimpleTestCase

from . import looking_growth as growth


class LookingGrowthTests(SimpleTestCase):
    def setUp(self):
        self.photos = {key: {'src': f'english_looking/photos/{key}.jpg', 'alt': key}
                       for key in ('root', 'sprout', 'flower')}

    def test_book_quotes_and_observer_sentence_are_distinct(self):
        section = growth.prepare_growth(self.photos)
        book = growth.DATA_PATH.with_name('english-data.js').read_text(encoding='utf-8')
        chant = book.split("id: '4b-u4-d1'", 1)[1].split("id: '4b-u4-d2'", 1)[0]
        self.assertEqual([stage['verb'] for stage in section['stages']], ['look', 'see', 'watch'])
        self.assertEqual([stage['original'] for stage in section['stages']], [True, False, True])
        for stage in section['stages']:
            self.assertEqual(stage['before'] + stage['word'] + stage['after'], stage['en'])
            quote = f"en: '{stage['en']}', zh: '{stage['zh']}'"
            self.assertEqual(quote in chant, stage['original'])

    def test_without_script_all_photos_and_sentences_survive(self):
        section = growth.prepare_growth(self.photos)
        html = render_to_string('english_looking/_growth.html', {'growth': section})
        self.assertIn('href="/books/primary-english-second/?unit=4b-u4&amp;tab=texts"', html)
        self.assertEqual(html.count('课文原句'), 2)
        self.assertEqual(html.count('看图补句'), 1)
        for stage in section['stages']:
            self.assertIn(f'data-lk-say="{stage["en"]}"', html)
            self.assertIn(f'<figure data-growth-photo="{stage["photo"]}">', html)
            self.assertIn(f'href="#credit-{stage["photo"]}"', html)
        for phase in ('predict', 'find', 'compare', 'speak'):
            self.assertIn(f'data-growth-task="{phase}" hidden', html)

    def test_rejects_missing_photos_wrong_order_and_misattribution(self):
        for key in self.photos:
            with self.subTest(key=key), self.assertRaisesMessage(ImproperlyConfigured, f'缺实景照片 {key}'):
                growth.prepare_growth({k: v for k, v in self.photos.items() if k != key})
        for change in (
            lambda d: d['stages'].reverse(),
            lambda d: d['stages'][0].update(en='Watch my roots.'),
            lambda d: d['stages'][1].update(en='I can see 两片 leaves.'),
            lambda d: d['stages'][2].update(zh='你看花。'),
            lambda d: d['predict']['choices'].pop(),
            lambda d: d['compare']['choices'][1].update(id='all'),
            lambda d: d['find'].pop('hint'),
        ):
            data = json.loads(growth.DATA_PATH.read_text(encoding='utf-8'))
            change(data)
            with self.subTest(change=change), self.assertRaises(ImproperlyConfigured):
                growth._prepare(data, self.photos)
