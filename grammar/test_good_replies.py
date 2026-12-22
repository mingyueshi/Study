import json

from django.core.exceptions import ImproperlyConfigured
from django.template.loader import render_to_string
from django.test import SimpleTestCase
from django.utils.html import escape

from . import good_replies
from .good_photos import prepare_photos


class GoodRepliesTests(SimpleTestCase):
    def setUp(self):
        self.photos = prepare_photos()

    def test_same_reply_changes_with_question(self):
        scenes = good_replies.prepare_replies(self.photos)['scenes']
        self.assertEqual([row['id'] for row in scenes], ['greeting', 'plan', 'soup', 'meeting'])
        greeting, _, meal, _ = scenes
        self.assertEqual([scene['photo']['id'] for scene in scenes], ['friends', 'clock', 'soup', 'teacher'])
        self.assertEqual(greeting['prompt']['en'], 'How are you today?')
        self.assertEqual(meal['prompt']['en'], 'Would you like some more soup?')
        for scene, meaning in [(greeting, '我挺好的，谢谢。'), (meal, '不用了，谢谢。')]:
            option = next(item for item in scene['options'] if item['id'] == 'good')
            self.assertEqual(option['en'], "I'm good, thanks.")
            self.assertEqual(option['zh'], meaning)
        for scene in scenes:
            self.assertEqual(scene['photo']['caption'], scene['caption'])
            self.assertNotEqual(scene['caption'], self.photos[scene['photo']['id']]['caption'])
            self.assertEqual(len({row['next']['en'] for row in scene['options']}), 3)
            for row in scene['options']:
                self.assertEqual(row['before'] + row['word'] + row['after'], row['en'])
                self.assertEqual(row['word'].lower(), row['id'])

    def test_readable_dialogues_with_audio_links(self):
        replies = good_replies.prepare_replies(self.photos)
        html = render_to_string('english_good/_replies.html', {'replies': replies})
        self.assertEqual(html.count('data-sp-say='), 28)
        self.assertEqual(html.count('<details data-reply-option='), 12)
        self.assertEqual(html.count('reply-actions" hidden'), 4)
        for scene in replies['scenes']:
            self.assertIn(f'href="#reply-{scene["id"]}"', html)
            self.assertIn(f'id="reply-{scene["id"]}"', html)
            self.assertIn(f'href="#credit-{scene["photo"]["id"]}"', html)
            self.assertIn(escape(scene['tip']), html)
            for option in scene['options']:
                self.assertIn(escape(option['feedback']), html)
                self.assertIn(f'<strong>{option["word"]}</strong>', html)
                for line in (scene['prompt'], option, option['next']):
                    self.assertIn(f'data-sp-say="{escape(line["en"])}"', html)
                    self.assertIn(escape(line['zh']), html)

    def test_incomplete_or_conflicting_content_rejected(self):
        mutations = [
            (lambda rows: rows.pop(), '四组对话'),
            (lambda rows: rows[0].update(id='plan'), '锚点'),
            (lambda rows: rows[1].pop('goal'), '缺少图注、任务或小结'),
            (lambda rows: rows[1]['options'].pop(), '三句回应'),
            (lambda rows: rows[2]['prompt'].pop('zh'), '中文意思'),
            (lambda rows: rows[0]['options'][1].pop('next'), '接话'),
            (lambda rows: rows[0]['options'][1]['next'].update(en='中文！'), '英文有误'),
            (lambda rows: rows[2]['options'][1].pop('feedback'), '意图解释'),
            (lambda rows: rows[3]['options'][0].update(en='It is great!'), '目标词 nice'),
            (lambda rows: rows[3]['options'][0].update(en='Nice and good!'), '唯一的目标词'),
            (lambda rows: rows[3]['options'][0].update(next=rows[3]['options'][1]['next']), '不同的反馈和接话'),
            (lambda rows: rows[0]['options'][0].update(en="I'm good."), '同句异义'),
            (lambda rows: rows[2]['options'][1].update(zh=rows[0]['options'][0]['zh']), '同句异义'),
        ]
        for change, error in mutations:
            data = json.loads(good_replies.DATA_PATH.read_text(encoding='utf-8'))
            change(data['scenes'])
            with self.subTest(error=error), self.assertRaisesMessage(ImproperlyConfigured, error):
                good_replies._prepare(data, self.photos)
        with self.assertRaisesMessage(ImproperlyConfigured, '没有对应照片'):
            good_replies.prepare_replies({})
