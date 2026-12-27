import json

from django.conf import settings
from django.core.exceptions import ImproperlyConfigured
from django.test import SimpleTestCase, TestCase
from django.urls import reverse
from django.utils.html import escape

from config.test_helpers import assert_home_contains
from . import negation


def broken(mutate):
    data = json.loads(negation.DATA_PATH.read_text(encoding='utf-8'))
    mutate(data)
    return data


class NegationContentTests(SimpleTestCase):
    def test_overview_distinguishes_form_and_function(self):
        rows = self.client.get(reverse('english-negation')).context['overview']
        self.assertEqual([(row['word'], row['ipa'], row['pos']) for row in rows], [
            ("don't", 'doʊnt', '助动词否定缩写'), ("didn't", 'ˈdɪd.ənt', '助动词否定缩写'),
            ('not', 'nɑːt', 'adv. 副词'), ('no', 'noʊ', '限定词、感叹词'),
        ])
        self.assertEqual([row['example']['en'] for row in rows[:2]],
                         ["I don't eat fish.", "I didn't eat fish yesterday."])
        for row in rows:
            self.assertEqual(negation._negators(row['example']['en']), [row['word']])
            if row['word'] in negation.FULL:
                self.assertIn(negation.FULL[row['word']], row['usage'])
        self._rejects(lambda d: d['words']['cards'][1]['overview'].update(pair='person'), '概览应引用')
        self._rejects(lambda d: d['words']['cards'][2]['overview'].update(usage=''), '概览')

    def test_topic_renders_each_part_and_stays_read_only(self):
        url = reverse('english-negation')
        response = self.client.get(url)
        self.assertContains(response, "don't、didn't、not、no 都是「不」")
        self.assertContains(response, '返回英语语法', count=1)
        self.assertContains(response, 'data-sidebar-layout=".neg-sidebar"')
        topic = response.context
        self.assertEqual([example['view'] for example in topic['observe']['examples']], list(negation.VIEWS))
        self.assertEqual([card['id'] for card in topic['words']['cards']], list(negation.WORDS))
        self.assertEqual([item['short'] for item in topic['forms']['items']], list(negation.FULL))
        self.assertEqual([pair['id'] for pair in topic['pairs']['items']],
                         ['no-not', 'dont-not', 'dont-didnt', 'no-any', 'person', 'be-past', 'sign'])
        self.assertEqual(len(topic['quiz']['questions']), 24)
        self.assertEqual(len(topic['phrases']['items']), 16)
        for item in topic['quiz']['questions']:
            self.assertContains(response, f'id="{item["target"]}"', count=1)
        forms = response.content.decode().split('id="forms"', 1)[1].split('</section>', 1)[0]
        for short, full in negation.FULL.items():
            for text in (short, full):
                self.assertEqual(forms.count(f'data-neg-say="{escape(text)}"'), 1)
        for card in topic['words']['cards']:
            for example in card['examples']:
                self.assertContains(response, f'data-neg-say="{escape(example["en"])}"')
        self.assertEqual([example['en'] for example in topic['observe']['examples']],
                         ['I am not sleepy.', "I don't want to go to bed.", "I didn't sleep at noon.", 'No!'])
        self.assertContains(response, 'data-neg-say="do not"', count=1)
        self.assertContains(response, 'data-neg-say="No photos here."', count=1)
        self.assertContains(response, 'data-neg-spot=', count=4)
        self.assertContains(response, 'class="ns-state neg-not is-on" data-neg-view="not"', count=1)
        self.assertContains(response, 'class="ns-state neg-no" data-neg-view="no"', count=1)
        self.assertContains(response, 'data-neg-question=', count=24)
        self.assertContains(response, 'data-neg-option=', count=72)
        self.assertEqual(topic['quiz']['questions'][0]['blank'], ('I ', ' like fish.'))
        self.assertEqual(topic['quiz']['questions'][0]['sentence'], "I don't like fish.")
        self.assertEqual(topic['quiz']['questions'][6]['sentence'], "I didn't go to the park.")
        for source in topic['sources']:
            self.assertContains(response, f'href="{source["url"]}"')
        # 只读浏览：GET 不得创建会话。
        self.assertNotIn(settings.SESSION_COOKIE_NAME, response.cookies)
        self.assertEqual(self.client.post(url).status_code, 405)

    def test_photo_questions_reuse_the_matching_comparison_and_credits(self):
        response = self.client.get(reverse('english-negation'))
        topic = response.context
        self.assertEqual(len(topic['photos']), 14)
        for key, photo in topic['photos'].items():
            self.assertContains(response, photo['src'])
            self.assertContains(response, f'id="credit-{key}"', count=1)
            self.assertContains(response, f'href="#credit-{key}"')
            self.assertContains(response, escape(photo['license_url']))
        for question, side in zip(topic['cups']['items'], topic['pairs']['items'][0]['sides'], strict=True):
            self.assertEqual(question['sentence'], side['sentence'])
            self.assertEqual(question['photo'], side['photo'])
            for key in ('ask', 'reply'):
                self.assertContains(response, f'data-neg-say="{escape(question[key])}"')
        for change in ({'author': ''}, {'license_url': 'http://invalid/'}, {'file': '../empty.jpg'}):
            with self.subTest(change=change), self.assertRaises(ImproperlyConfigured):
                negation._photos({'empty': {**topic['photos']['empty'], **change}})
        self._rejects(lambda d: d['words']['cards'][0].update(photo='missing'), '没有对应照片')
        self._rejects(lambda d: d['pairs']['items'][0]['a'].update(photo='milk'), '空杯和牛奶')
        self._rejects(lambda d: d['cups']['items'][0].update(reply='Yes.'), '杯子问答')
        self._rejects(lambda d: d['notes'][1]['replies'].reverse(), '回应喜好和邀请')
        self._rejects(lambda d: d['signs'][1].update(request=d['signs'][0]['label']), '标牌和提醒')

    def test_reading_quotes_are_from_little_chicken(self):
        response = self.client.get(reverse('english-negation'))
        self.assertContains(response, '/books/primary-english-second/?unit=4b-u3&amp;tab=texts')
        book = negation.DATA_PATH.with_name('english-data.js').read_text(encoding='utf-8')
        story = book.split("id: '4b-u3-d3'", 1)[1].split("id: '4b-u4-d1'", 1)[0].replace("\\'", "'")
        for row in response.context['reading']['lines']:
            self.assertIn(f"en: '{row['en']}', zh: '{row['zh']}'", story)
            self.assertContains(response, f'data-neg-say="{escape(row["en"])}"')
        self._rejects(lambda d: d['reading']['lines'].reverse(), '课文对话')

    def test_negation_words_are_counted_as_whole_words(self):
        # know 里的 no、note 里的 not 都不算；缩写和 cannot 算一个。
        for text, expected in [('I know.', []), ('a note', []), ('I cannot swim.', ['cannot']),
                               ("I don't have no money.", ["don't", 'no']), ('No, I\'m fine.', ['no']),
                               ('She can not swim.', ['not'])]:
            with self.subTest(text=text):
                self.assertEqual(negation._negators(text), expected)

    def test_content_validation_rejects_broken_sentences_cards_and_links(self):
        def sentence_with_two_negations(data):
            data['words']['cards'][0]['examples'][0].update(after=' like fish, no.')
        self._rejects(sentence_with_two_negations, '整句只能出现高亮的这一个说「不」的词形')

        def chinese_in_sentence(data):
            data['words']['cards'][2]['examples'][0].update(after=' 累。')
        self._rejects(chinese_in_sentence, "四个词的 not 卡 第 1 句的例句有误")

        def highlight_other_word(data):
            data['words']['cards'][0]['examples'][0].update(word='like')
        self._rejects(highlight_other_word, '整句只能出现高亮的这一个说「不」的词形')

        def swapped_cards(data):
            data['words']['cards'][0], data['words']['cards'][1] = data['words']['cards'][1], data['words']['cards'][0]
        self._rejects(swapped_cards, "四个词的几张卡需依次是 don't、didn't、not、no")

        def card_with_other_word(data):
            data['words']['cards'][1]['examples'][0].update(word="don't")
        self._rejects(card_with_other_word, "四个词的 didn't 卡的例句和正确说法都应用 didn't")

        def good_with_other_word(data):
            data['words']['cards'][0]['wrong']['good'] = 'I not like fish.'
        self._rejects(good_with_other_word, "四个词的 don't 卡的例句和正确说法都应用 don't")

        def swapped_views(data):
            data['observe']['examples'][0], data['observe']['examples'][1] = data['observe']['examples'][1], data['observe']['examples'][0]
        self._rejects(swapped_views, "观察的四句需依次用 not、don't、didn't、no")

        def wrong_full_form(data):
            data['forms']['items'][0]['full'] = 'does not'
        self._rejects(wrong_full_form, '拆开看的说法应是一个缩写、它的完整形式和用在谁身上')

        def swapped_forms(data):
            data['forms']['items'][0], data['forms']['items'][1] = data['forms']['items'][1], data['forms']['items'][0]
        self._rejects(swapped_forms, '拆开看的顺序需固定')

        def unknown_route(data):
            data['links'][0]['route'] = 'no-such-page'
        self._rejects(unknown_route, '相关学习的路由不存在')

        def bad_query_param(data):
            data['links'][0]['query'] = {'mode': 3}
        self._rejects(bad_query_param, '相关学习的链接参数无效')

        def insecure_source(data):
            data['sources']['bc-present']['url'] = 'http://example.com/present-simple'
        self._rejects(insecure_source, '来源资料或链接无效')

    def test_content_validation_rejects_broken_phrases_pairs_and_quiz(self):
        def phrase_with_other_word(data):
            data['phrases']['items'][0]['en'] = 'Not now.'
        self._rejects(phrase_with_other_word, "常用说法 第 1 条的说法应只用它自己这一个说「不」的词形")

        def phrase_with_two_words(data):
            data['phrases']['items'][5]['en'] = "No, I don't know."
        self._rejects(phrase_with_two_words, "常用说法 第 6 条的说法应只用它自己这一个说「不」的词形")

        def narrow_phrases(data):
            # 条数够，但 didn't 一条也没有。
            data['phrases']['items'] = [item for item in data['phrases']['items'] if item['id'] != 'didnt'] + [
                {'id': 'dont', 'en': "Don't be late.", 'zh': '别迟到。'}]
        self._rejects(narrow_phrases, "常用说法应覆盖 don't、didn't、not、no")

        def pair_same_word(data):
            data['pairs']['items'][1]['b'] = {
                'id': 'dont', 'en': "don't want to eat", 'zh': '有动作：请 don\'t 帮忙',
                'sentence': {'before': 'I ', 'word': "don't", 'after': ' want to eat.', 'zh': '我不想吃。'}}
        self._rejects(pair_same_word, '对照「dont-not」两边应是不同的词')

        def pair_sentence_mismatch(data):
            data['pairs']['items'][0]['a']['sentence'].update(word='not')
        self._rejects(pair_sentence_mismatch, '对照「no-not」两边应是不同的词，例句和短语用同一个词')

        def pair_duplicate_id(data):
            data['pairs']['items'][1]['id'] = 'no-not'
        self._rejects(pair_duplicate_id, 'no-not 锚点重复')

        def quiz_duplicate_option(data):
            data['quiz']['questions'][0]['options'] = ["don't", 'not', 'not']
        self._rejects(quiz_duplicate_option, '或选项重复、答案不在选项里')

        def quiz_answer_not_in_options(data):
            data['quiz']['questions'][0]['answer'] = "doesn't"
        self._rejects(quiz_answer_not_in_options, '答案不在选项里')

        def quiz_two_blanks(data):
            data['quiz']['questions'][0]['en'] = 'I ___ ___ like fish.'
        self._rejects(quiz_two_blanks, '选一选第 1 题应只有一个空')

        def quiz_two_negations(data):
            data['quiz']['questions'][0]['en'] = 'I ___ like fish, not cats.'
        self._rejects(quiz_two_negations, '选一选第 1 题填上答案后，整句应只有一个说「不」的词')

        def quiz_no_negation(data):
            data['quiz']['questions'][6]['en'] = 'I want ___ to the park.'
        self._rejects(quiz_no_negation, '选一选第 7 题填上答案后，整句应只有一个说「不」的词')

        def quiz_narrow_answers(data):
            # 题数够，但只考到 don't 和 didn't。
            data['quiz']['questions'] = [data['quiz']['questions'][index] for index in (0, 2, 5, 6)]
        self._rejects(quiz_narrow_answers, "选一选应考到 don't、didn't、not、no")

    def _rejects(self, mutate, message):
        with self.assertRaises(ImproperlyConfigured, msg=message) as caught:
            negation.prepare_topic(broken(mutate))
        self.assertIn(message, str(caught.exception))


class NegationEntryTests(TestCase):
    def test_topic_is_linked_from_home_grammar_chapters_and_mnemonics(self):
        link = 'href="/english-negation/"'
        assert_home_contains(self, link, area='english')
        self.assertContains(self.client.get(reverse('grammar')), link, count=1)
        # 句型变换章讲肯定句变否定句，be 动词章讲 be 的缩写与否定，两章都交接。
        self.assertContains(self.client.get(reverse('grammar'), {'chapter': 'sentences'}), link, count=1)
        self.assertContains(self.client.get(reverse('grammar'), {'chapter': 'be-verb'}), link, count=1)
        # 口诀的「动词与问句」组和「冠词与数量」组各有一条延伸链接。
        self.assertContains(self.client.get(reverse('english-mnemonics')), link, count=2)

    def test_deep_links_point_at_real_cards_lessons_and_modes(self):
        mnemonics = self.client.get(reverse('english-mnemonics'))
        self.assertContains(mnemonics, 'id="did-base"', count=1)
        self.assertContains(mnemonics, 'id="some-any"', count=1)
        chapter = self.client.get(reverse('grammar'), {'chapter': 'sentences'})
        self.assertContains(chapter, 'id="lesson-gr8-1"', count=1)
        self.assertContains(chapter, 'id="lesson-gr8-2"', count=1)
        lab = self.client.get(reverse('english-sentence-lab'), {'mode': 'negative'})
        self.assertEqual(lab.status_code, 200)
        self.assertEqual(lab.context['selected_mode'], 'negative')
