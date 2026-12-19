import json

from django.conf import settings
from django.core.exceptions import ImproperlyConfigured
from django.test import SimpleTestCase, TestCase
from django.urls import reverse

from . import prepositions


def broken(mutate):
    data = json.loads(prepositions.DATA_PATH.read_text(encoding='utf-8'))
    mutate(data)
    return data


class PrepositionsContentTests(SimpleTestCase):
    def test_topic_renders_each_part_and_stays_read_only(self):
        url = reverse('english-prepositions')
        response = self.client.get(url)
        self.assertContains(response, 'in、on、at 时空指南')
        self.assertContains(response, '返回英语语法', count=1)
        self.assertContains(response, 'data-sidebar-layout=".prep-sidebar"')
        topic = response.context
        self.assertEqual([card['prep'] for card in topic['place']['cards']], list(prepositions.PREPS))
        self.assertEqual([card['prep'] for card in topic['time']['cards']], list(prepositions.PREPS))
        self.assertEqual([level['id'] for level in topic['time']['zoom']], list(prepositions.ZOOM_IDS))
        self.assertEqual([level['prep'] for level in topic['time']['zoom']], list(prepositions.ZOOM_PREPS))
        self.assertEqual([part['id'] for part in topic['time']['parts']], list(prepositions.PART_IDS))
        self.assertEqual([pair['id'] for group in topic['pairs']['groups'] for pair in group['items']],
                         ['tree', 'wall', 'arrive', 'places', 'transport', 'morning', 'evening-night', 'weekend', 'on-time', 'end'])
        self.assertEqual(len(topic['quiz']['questions']), 12)
        # 观察 3 句、两张卡各 3 句、嵌套图 4 个说法、时段 5 个、对照 8 个、易混 10 对各两个短语两句、选一选 12 句，都能点读。
        self.assertContains(response, 'data-prep-say=', count=90)
        self.assertContains(response, 'data-prep-say="Turn left at the end of the street."', count=1)
        self.assertContains(response, 'data-prep-say="Go straight and turn left at the museum."', count=1)
        self.assertContains(response, 'data-prep-say="I read books on the train."', count=1)
        self.assertContains(response, 'data-prep-spot=', count=3)
        self.assertContains(response, 'data-prep-spot="box" data-prep-say="The cat is in the box." aria-pressed="true"', count=1)
        self.assertContains(response, 'data-prep-level=', count=4)
        self.assertContains(response, 'data-prep-frame=', count=4)
        self.assertContains(response, 'data-prep-question', count=12)
        self.assertContains(response, 'data-prep-option=', count=36)
        self.assertEqual(topic['quiz']['questions'][0]['blank'], ('The cat is ', ' the box.'))
        for source in topic['sources']:
            self.assertContains(response, f'href="{source["url"]}"')
        # 只读浏览：GET 不得创建会话。
        self.assertNotIn(settings.SESSION_COOKIE_NAME, response.cookies)
        self.assertEqual(self.client.post(url).status_code, 405)

    def test_content_validation_rejects_broken_sentences_cards_and_links(self):
        def sentence_with_two_preps(data):
            data['place']['cards'][0]['examples'][0].update(after=' the box on the table.')
        self._rejects(sentence_with_two_preps, '整句只能出现这一个介词')

        def chinese_in_sentence(data):
            data['place']['cards'][0]['examples'][1].update(after=' the library。')
        self._rejects(chinese_in_sentence, '地点的 in 卡 第 2 句的例句有误')

        def highlight_other_word(data):
            data['time']['cards'][0]['examples'][0].update(word='born')
        self._rejects(highlight_other_word, '高亮的不是 in、on 或 at')

        def swapped_cards(data):
            data['place']['cards'][1], data['place']['cards'][2] = data['place']['cards'][2], data['place']['cards'][1]
        self._rejects(swapped_cards, '地点的三张卡需依次是 in、on、at')

        def card_with_other_prep(data):
            data['time']['cards'][1]['examples'][0].update(word='at')
        self._rejects(card_with_other_prep, '时间的 on 卡的例句应都用 on')

        def good_without_prep(data):
            data['place']['cards'][0]['wrong']['good'] = 'on the bag'
        self._rejects(good_without_prep, '地点的 in 卡的常见错误应写出用错的介词和正确说法')

        def swapped_spots(data):
            data['observe']['examples'][0], data['observe']['examples'][1] = data['observe']['examples'][1], data['observe']['examples'][0]
        self._rejects(swapped_spots, '观察的三句应依次落在盒子、桌子、门口')

        def unknown_route(data):
            data['links'][2]['route'] = 'no-such-page'
        self._rejects(unknown_route, '相关学习的路由不存在')

        def mixed_link_params(data):
            data['links'][1].update(word='morning')
        self._rejects(mixed_link_params, '相关学习的链接参数无效')

        def insecure_source(data):
            data['sources']['in']['url'] = 'http://example.com/in'
        self._rejects(insecure_source, '来源资料或链接无效')

    def test_content_validation_rejects_broken_time_contrast_and_quiz(self):
        def zoom_wrong_prep(data):
            data['time']['zoom'][2]['phrase'] = 'in Monday'
        self._rejects(zoom_wrong_prep, '嵌套图的 day 层应以 on 开头')

        def zoom_wrong_order(data):
            data['time']['zoom'][0], data['time']['zoom'][1] = data['time']['zoom'][1], data['time']['zoom'][0]
        self._rejects(zoom_wrong_order, '嵌套图的四层需依次是年、月、星期几、时刻')

        def part_wrong_prep(data):
            data['time']['parts'][1]['phrase'] = 'in noon'
        self._rejects(part_wrong_prep, '时段 noon 应以 at 开头')

        def shift_other_part(data):
            data['time']['shift'][0]['dated']['en'] = 'on Sunday afternoon'
        self._rejects(shift_other_part, '点明哪一天的对照 第 1 行')

        def shift_without_weekday(data):
            data['time']['shift'][3]['dated']['en'] = 'on the night'
        self._rejects(shift_without_weekday, '点明哪一天的对照 第 4 行')

        def pair_same_prep(data):
            data['pairs']['groups'][0]['items'][0]['b']['en'] = 'in the tree'
        self._rejects(pair_same_prep, '对照「tree」两边要用不同的介词')

        def pair_duplicate_id(data):
            data['pairs']['groups'][1]['items'][0]['id'] = 'tree'
        self._rejects(pair_duplicate_id, 'tree 锚点重复')

        def pair_sentence_mismatch(data):
            data['pairs']['groups'][2]['items'][1]['b']['sentence'].update(word='on')
        self._rejects(pair_sentence_mismatch, '对照「end」的例句应和短语用同一个介词')

        def quiz_duplicate_option(data):
            data['quiz']['questions'][0]['options'] = ['in', 'on', 'on']
        self._rejects(quiz_duplicate_option, '选一选第 1 题缺题干、提示或解析，或选项不是 in、on、at 各一个')

        def quiz_two_preps(data):
            data['quiz']['questions'][0]['en'] = 'The cat is ___ the box at five.'
        self._rejects(quiz_two_preps, '选一选第 1 题填上答案后，整句应只出现这一个介词')

        def quiz_two_blanks(data):
            data['quiz']['questions'][0]['en'] = 'The cat is ___ ___ box.'
        self._rejects(quiz_two_blanks, '选一选第 1 题应只有一个空')

        def quiz_missing_answer(data):
            data['quiz']['questions'][0]['answer'] = 'under'
        self._rejects(quiz_missing_answer, '选一选第 1 题填上答案后')

        def quiz_narrow_answers(data):
            data['quiz']['questions'] = [question for question in data['quiz']['questions'] if question['answer'] == 'in']
        self._rejects(quiz_narrow_answers, '选一选的答案应覆盖 in、on、at')

    def _rejects(self, mutate, message):
        with self.assertRaises(ImproperlyConfigured, msg=message) as caught:
            prepositions.prepare_topic(broken(mutate))
        self.assertIn(message, str(caught.exception))


class PrepositionsEntryTests(TestCase):
    def test_topic_is_linked_from_home_grammar_chapter_and_mnemonics(self):
        link = f'href="{reverse("english-prepositions")}"'
        self.assertContains(self.client.get(reverse('home'), {'area': 'english'}), link)
        self.assertContains(self.client.get(reverse('grammar')), link, count=1)
        # 八章里没有介词章，挂在语法初认识章页。
        self.assertContains(self.client.get(reverse('grammar'), {'chapter': 'basics'}), link, count=1)
        self.assertContains(self.client.get(reverse('english-mnemonics')), link, count=1)

    def test_deep_links_point_at_real_cards_and_lessons(self):
        # 专题回到口诀的这条卡和 there be 句型，锚点都是页面上真实的 ID。
        self.assertContains(self.client.get(reverse('english-mnemonics')), 'id="time-prepositions"', count=1)
        self.assertContains(self.client.get(reverse('grammar'), {'chapter': 'be-verb'}), 'id="lesson-gr5-3"', count=1)
