import json

from django.core.exceptions import ImproperlyConfigured
from django.template.loader import render_to_string
from django.test import SimpleTestCase

from . import learn_skills


class LearnSkillsTests(SimpleTestCase):
    def setUp(self):
        self.photos = {key: {'id': key, 'src': f'{key}.jpg', 'alt': '本领实景', 'caption': '原图注'}
                       for key in learn_skills.ACTIONS}

    def test_actions_remain_the_same_when_the_complement_changes(self):
        scenes = learn_skills.prepare_skills(self.photos)['scenes']
        self.assertEqual([scene['id'] for scene in scenes], ['swim', 'bike', 'guitar'])
        for scene, (base, ing) in zip(scenes, [('swim', 'swimming'), ('ride a bike', 'riding a bike'),
                                              ('play the guitar', 'playing the guitar')]):
            self.assertEqual(scene['photo']['id'], scene['id'])
            self.assertEqual([row['en'] for row in scene['rows']], [
                f'I want to learn to {base}.', f'Can you teach me to {base}?', f'I practice {ing} every week.',
            ])
            for row in scene['rows']:
                self.assertEqual([o['text'] for o in row['options'] if not o['hint']], [row['word']])
                self.assertEqual(len({o['hint'] for o in row['options']}), 3)
                self.assertEqual(row['before'] + row['word'] + row['after'], row['en'])
                if row['role'] == 'learn':
                    self.assertNotIn('ing', {o['id'] for o in row['options']})
        self.assertTrue(all(photo['caption'] == '原图注' for photo in self.photos.values()))

    def test_only_correct_sentences_can_be_read_and_all_nine_are_available_without_scripts(self):
        skills = learn_skills.prepare_skills(self.photos)
        html = render_to_string('english_learn/_skills.html', {'skills': skills})
        self.assertIn('id="skills"', html)
        self.assertEqual(html.count('data-skill-answer>'), 9)
        self.assertEqual(html.count('data-skill-pick='), 27)
        self.assertEqual(html.count('data-sp-say='), 9)
        for scene in skills['scenes']:
            self.assertIn(f'id="skills-{scene["id"]}"', html)
            self.assertIn(f'href="#credit-{scene["id"]}"', html)
            self.assertIn(f'{scene["base"]} → {scene["ing"]}', html)
            for row in scene['rows']:
                self.assertIn(f'data-sp-say="{row["en"]}"', html)

    def test_rejects_missing_photos_clues_or_translations(self):
        for change, message in [
            (lambda data: data.pop('tip'), '缺少说明或提示'),
            (lambda data: data['hints']['learn'].pop('base'), '两种误选'),
            (lambda data: data['hints']['teach'].update(me='错误提示'), '两种误选'),
            (lambda data: data['hints']['practice'].update(to='重复', me='重复'), '两种误选'),
            (lambda data: data['scenes'].pop(), '需要游泳、骑车和弹吉他'),
            (lambda data: data['scenes'][0].pop('note'), '拼写说明'),
            (lambda data: data['scenes'][1]['lines'].update(practice='我每周练习游泳。'), '译文和本领不一致'),
        ]:
            data = json.loads(learn_skills.DATA_PATH.read_text(encoding='utf-8'))
            change(data)
            with self.subTest(message=message), self.assertRaisesMessage(ImproperlyConfigured, message):
                learn_skills._prepare(data, self.photos)
        self.photos.pop('guitar')
        with self.assertRaisesMessage(ImproperlyConfigured, '没有对应照片'):
            learn_skills.prepare_skills(self.photos)
