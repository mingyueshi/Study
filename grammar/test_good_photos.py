import json
from unittest.mock import patch

from django.core.exceptions import ImproperlyConfigured
from django.test import SimpleTestCase

from . import good_photos


class GoodPhotosTests(SimpleTestCase):
    def test_local_images_and_credits_come_from_the_original_topics(self):
        photos = good_photos.prepare_photos()
        self.assertEqual(set(photos), {'swim', 'guitar', 'art', 'friends', 'clock', 'cheer', 'soup', 'park',
                                      'doctor', 'medal', 'teacher', 'team', 'stage', 'picnic', 'piano'})
        self.assertEqual(len({photo['url'] for photo in photos.values()}), len(photos))
        refs = json.loads(good_photos.PHOTO_PATH.read_text(encoding='utf-8'))
        for key, photo in photos.items():
            with self.subTest(key=key):
                topic = refs[key]['topic']
                source = good_photos.PHOTO_PATH.with_name(f'english-{topic}-photos.json')
                original = json.loads(source.read_text(encoding='utf-8'))[key]
                self.assertEqual(photo, {**original, 'id': key, 'src': f'english_{topic}/photos/{key}.jpg',
                                         'caption': refs[key]['caption']})
                self.assertNotEqual(photo['caption'], original['caption'])

    def test_incomplete_or_ambiguous_references_are_rejected(self):
        ref = {'topic': 'learn', 'caption': '看看水里的游泳者。'}
        for data in (None, {}, {'swim': None}, {'swim': {'topic': 'learn'}},
                     {'swim': {**ref, 'topic': '../learn'}}, {'swim': {**ref, 'topic': 'good'}},
                     {'swim': {**ref, 'author': '另一个署名'}}, {'missing': ref},
                     {'swim': {**ref, 'topic': 'missing'}}, {'swim': {**ref, 'caption': ' '}}):
            with self.subTest(data=data), self.assertRaises(ImproperlyConfigured):
                good_photos.validate_photos(data)

    def test_broken_photo_or_credit_cannot_go_live(self):
        source = good_photos.PHOTO_PATH.with_name('english-learn-photos.json')
        swim = json.loads(source.read_text(encoding='utf-8'))['swim']
        ref = {'topic': 'learn', 'caption': '看看水里的游泳者。'}
        for field, value in (('file', 'art.jpg'), ('alt', ''), ('url', 'http://example.org/'),
                             ('license_url', ''), ('author', None), ('license', '')):
            with self.subTest(field=field), patch.object(good_photos, '_manifest',
                                                       return_value={'swim': {**swim, field: value}}):
                with self.assertRaises(ImproperlyConfigured):
                    good_photos.validate_photos({'swim': ref})
        with patch.object(good_photos, '_manifest', return_value={'absent': {**swim, 'file': 'absent.jpg'}}):
            with self.assertRaisesMessage(ImproperlyConfigured, '找不到本地照片'):
                good_photos.validate_photos({'absent': ref})
