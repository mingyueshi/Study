import json

from django.core.exceptions import ImproperlyConfigured
from django.template.loader import render_to_string
from django.test import SimpleTestCase
from django.utils.html import escape

from . import buy_receipt


class BuyReceiptTests(SimpleTestCase):
    def setUp(self):
        self.photos = {key: {'id': key, 'src': f'english_buy/photos/{key}.jpg', 'alt': '商品', 'caption': '说明'}
                       for key in ('notebook', 'apple')}

    def test_price_payment_change_and_minutes_come_from_each_receipt(self):
        receipt = buy_receipt.prepare_receipt(self.photos)
        self.assertEqual(receipt['total'], 8)
        first, second = receipt['items']
        self.assertEqual([first['total'], first['cash'], first['change'], first['minutes']], [6, 10, 4, 10])
        self.assertEqual([second['total'], second['cash'], second['change'], second['minutes']], [4, 10, 6, 3])
        self.assertEqual([row['example']['en'] for item in receipt['items'] for row in item['rows']], [
            'The notebook cost six yuan.', 'I handed the cashier ten yuan.', 'I paid six yuan for the notebook.',
            'I spent ten minutes choosing the notebook.', 'The two apples cost four yuan.',
            'I got six yuan back in change.', 'I spent four yuan on the apples.', 'I spent three minutes choosing the apples.',
        ])
        for item in receipt['items']:
            self.assertEqual(item['photo']['id'], item['id'])
            self.assertEqual(item['cash'], item['change'] + item['total'])
            self.assertEqual(item['price'] * item['quantity'], item['total'])
            for row in item['rows']:
                choices, example = row['choices'], row['example']
                self.assertEqual(len({option['text'] for option in choices}), 3)
                self.assertEqual(len({option['hint'] for option in choices}), 3)
                self.assertEqual([option['text'] for option in choices if not option['hint']], [example['word']])
                self.assertEqual(example['en'], row['before'] + example['word'] + row['after'])
                self.assertIn(f"{item['minutes']} 分钟" if row['id'] == 'time' else f"{item[row['answer']]} 元",
                              example['zh'])

    def test_scriptless_receipts_show_answers_and_explanations(self):
        receipt = buy_receipt.prepare_receipt(self.photos)
        html = render_to_string('english_buy/_receipt.html', {'receipt': receipt})
        self.assertEqual(html.count('data-receipt-try hidden'), 8)
        self.assertEqual(html.count('<div data-receipt-answer>'), 8)
        self.assertEqual(html.count('data-receipt-pick='), 24)
        self.assertEqual(html.count('data-hint=""'), 8)
        for item in receipt['items']:
            self.assertIn(f'id="receipt-{item["id"]}"', html)
            self.assertIn(f'href="#credit-{item["id"]}"', html)
            for row in item['rows']:
                self.assertIn(f'data-sp-say="{row["example"]["en"]}"', html)
                self.assertIn(escape(row['why']), html)
                for option in row['choices']:
                    self.assertIn(f'data-hint="{escape(option["hint"])}"', html)

    def test_rejects_ambiguous_amounts_broken_prompts_and_missing_photos(self):
        for change, message in [
            (lambda item: item.update(cash=0), '正整数'),
            (lambda item: item.update(quantity=True), '正整数'),
            (lambda item: item.update(price=11), '应付、实收和找零'),
            (lambda item: item.update(price=5), '应付、实收和找零'),
            (lambda item: item.update(price=7), '与购物对话'),
            (lambda item: item['rows'].reverse(), '四个对应'),
            (lambda item: item['rows'][0].update(en='The notebook cost six yuan.'), '金额或时长空格'),
            (lambda item: item['rows'][0].update(en='The notebook spent {}.'), '动词与小票问题'),
            (lambda item: item['rows'][0].update(hints={'cash': '现金', 'total': '应付'}), '错项提示'),
            (lambda item: item['rows'][0].update(hints={'cash': '现金', 'change': '现金'}), '错项提示'),
        ]:
            data = json.loads(buy_receipt.DATA_PATH.read_text(encoding='utf-8'))
            change(data['items'][0])
            with self.subTest(message=message), self.assertRaisesMessage(ImproperlyConfigured, message):
                buy_receipt._prepare(data, self.photos)
        del self.photos['notebook']
        with self.assertRaisesMessage(ImproperlyConfigured, '没有对应照片'):
            buy_receipt.prepare_receipt(self.photos)
