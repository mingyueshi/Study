import json

from django.core.exceptions import ImproperlyConfigured
from django.template.loader import render_to_string
from django.test import SimpleTestCase
from django.utils.html import escape

from . import catch_tickets


class CatchTicketTests(SimpleTestCase):
    def setUp(self):
        self.photos = {city: {'id': city, 'src': f'english_catch/photos/{city}.jpg',
                              'alt': '城市风景', 'caption': '照片说明'} for city in ('beijing', 'shanghai')}

    def test_reverse_ticket_swaps_the_cities_and_arrival_station(self):
        tickets = catch_tickets.prepare_tickets(self.photos)
        self.assertEqual(tickets['total'], 8)
        out, back = tickets['legs']
        self.assertEqual(out['stops'], back['stops'][::-1])
        for leg, origin, destination, station in [
            (out, 'Beijing', 'Shanghai', 'Shanghai Hongqiao Railway Station'),
            (back, 'Shanghai', 'Beijing', 'Beijing South Railway Station'),
        ]:
            self.assertEqual([s['photo']['id'] for s in leg['stops']], [origin.lower(), destination.lower()])
            self.assertEqual(leg['summary']['en'], f'We leave {origin} for {destination}.')
            self.assertEqual([row['role'] for row in leg['rows']], ['from', 'for', 'city', 'station'])
            self.assertEqual([row['example']['en'] for row in leg['rows']], [
                f'We leave {origin}.', f'We leave for {destination}.',
                f'We arrive in {destination}.', f'We arrive at {station}.',
            ])
            for row, answer in zip(leg['rows'], [origin, destination, 'in', 'at'], strict=True):
                choices = row['choices']
                words = {'Beijing', 'Shanghai'} if row['example']['family'] == 'leave' else {'in', 'at', 'to'}
                self.assertCountEqual([c['word'] for c in choices], words)
                self.assertEqual([c['word'] for c in choices if not c['hint']], [answer])
                self.assertEqual(len({c['hint'] for c in choices}), len(choices))
                self.assertEqual(row['before'] + answer + row['after'], row['example']['en'])

    def test_both_tickets_have_complete_scriptless_text_and_credits(self):
        tickets = catch_tickets.prepare_tickets(self.photos)
        html = render_to_string('english_catch/_tickets.html', {'tickets': tickets})
        self.assertEqual(html.count('data-ticket-try hidden'), 8)
        self.assertEqual(html.count('<div data-ticket-answer>'), 8)
        self.assertEqual(html.count('data-ticket-pick='), 20)
        self.assertEqual(html.count('data-hint=""'), 8)
        self.assertEqual(html.count('data-sp-say='), 10)
        for city in self.photos:
            self.assertEqual(html.count(f'href="#credit-{city}"'), 2)
        for leg in tickets['legs']:
            self.assertIn(f'id="ticket-{leg["id"]}"', html)
            self.assertIn(f'data-sp-say="{leg["summary"]["en"]}"', html)
            for row in leg['rows']:
                self.assertIn(f'data-sp-say="{row["example"]["en"]}"', html)
                self.assertIn(f'<strong>{row["answer"]}</strong>', html)
                self.assertIn(escape(row['example']['zh']), html)
                for choice in row['choices']:
                    self.assertIn(f'data-hint="{escape(choice["hint"])}"', html)

    def test_rejects_mismatched_station_missing_hints_and_missing_photo(self):
        for change, message in [
            (lambda d: d.pop('tip'), '引导、问题和小结'),
            (lambda d: d['stops'].reverse(), '北京和上海'),
            (lambda d: d['stops'][0].update(city='Shanghai'), '对应的城市与车站'),
            (lambda d: d['stops'][1].update(station='Beijing South Railway Station'), '对应的城市与车站'),
            (lambda d: d['prompts'].pop('for'), '车票问题或提示'),
            (lambda d: d['prompts']['city'].pop('to_hint'), '区分两种介词错误'),
            (lambda d: d['prompts']['station'].update(to_hint=d['prompts']['station']['hint']), '区分两种介词错误'),
        ]:
            data = json.loads(catch_tickets.DATA_PATH.read_text(encoding='utf-8'))
            change(data)
            with self.subTest(message=message), self.assertRaisesMessage(ImproperlyConfigured, message):
                catch_tickets._prepare(data, self.photos)
        del self.photos['shanghai']
        with self.assertRaisesMessage(ImproperlyConfigured, '没有对应照片'):
            catch_tickets.prepare_tickets(self.photos)
