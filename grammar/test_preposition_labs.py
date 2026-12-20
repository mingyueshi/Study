import json

from django.core.exceptions import ImproperlyConfigured
from django.test import SimpleTestCase
from django.urls import reverse

from . import preposition_labs as labs


class PrepositionLabTests(SimpleTestCase):
    def setUp(self):
        self.data = json.loads(labs.DATA_PATH.read_text(encoding='utf-8'))

    def test_page_includes_switchable_photos_and_readable_fallback(self):
        response = self.client.get(reverse('english-prepositions'))
        for group in (*labs.SCENES, 'calendar', 'train'):
            self.assertContains(response, f'id="lab-{group}"', count=1)
        for group in response.context['labs']['place']:
            for item in group['items']:
                self.assertContains(response, f'data-lab-view="{item["photo"]}"', count=1)
                self.assertContains(response, f'data-lab-choice="{item["photo"]}"', count=1)
                self.assertContains(response, f'href="#credit-{item["photo"]}"')
                self.assertContains(response, f'id="credit-{item["photo"]}"', count=1)
        for state in labs.RESULTS:
            self.assertContains(response, f'data-lab-result="{state}"')
        self.assertContains(response, 'data-lab-phrase="day" data-prep-say="on May 4th"')
        self.assertContains(response, 'data-lab-phrase="weekday" data-prep-say="on Monday"')

    def test_missing_photo_and_wrong_preposition_are_rejected(self):
        group = self.data['transport']
        photos = {name: {} for name in labs.SCENES['transport']}
        photos.pop('bike')
        with self.assertRaisesMessage(ImproperlyConfigured, '缺照片 bike'):
            labs._places(group, 'transport', photos)
        photos['bike'] = {}
        group['items'][0]['examples'][0]['en'] = "I'm on the car."
        with self.assertRaisesMessage(ImproperlyConfigured, 'in the car'):
            labs._places(group, 'transport', photos)
        group = self.data['map']
        group['items'].reverse()
        with self.assertRaisesMessage(ImproperlyConfigured, '照片顺序'):
            labs._places(group, 'map', {})

    def test_real_dates_and_times(self):
        calendar = self.data['calendar']
        fields = labs._calendar({**calendar, 'date': '2028-02-29'})['fields']
        self.assertEqual([field['word'] for field in fields], ['February', 'February 29th', 'Tuesday', 'seven'])
        self.assertEqual([fields[1]['options'][i - 1]['en'] for i in (11, 12, 13, 21, 22, 23, 31)],
                         ['11th', '12th', '13th', '21st', '22nd', '23rd', '31st'])
        for change in ({'date': '2026-02-29'}, {'slots': ['7:00', '8:60']},
                       {'slots': ['7:00', '7:00']}, {'sentence': 'At {oops}.'}):
            with self.subTest(change=change), self.assertRaises(ImproperlyConfigured):
                labs._calendar({**calendar, **change})

    def test_schedule_and_catch_are_separate(self):
        train = self.data['train']
        self.assertEqual(labs._train(train)['ticks'], ['7:50', '8:00', '8:10'])
        with self.assertRaisesMessage(ImproperlyConfigured, '计划发车时间'):
            labs._train({**train, 'scheduled': 0})
        train['results']['punctual']['en'] = 'The train left in time.'
        with self.assertRaisesMessage(ImproperlyConfigured, 'on time'):
            labs._train(train)
        train['results'].pop('missed')
        with self.assertRaisesMessage(ImproperlyConfigured, '缺发车或乘车结果'):
            labs._train(train)
