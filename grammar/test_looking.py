import json

from django.conf import settings
from django.core.exceptions import ImproperlyConfigured
from django.test import SimpleTestCase, TestCase
from django.urls import reverse
from django.utils.html import escape

from config.test_helpers import assert_home_contains
from . import looking


def broken(mutate):
    data = json.loads(looking.DATA_PATH.read_text(encoding='utf-8'))
    mutate(data)
    return data


class LookingContentTests(SimpleTestCase):
    def test_overview_distinguishes_read_and_its_past_tense(self):
        response = self.client.get(reverse('english-looking'))
        rows = response.context['overview']
        self.assertEqual([(row['word'], row['ipa'], row['past']) for row in rows], [
            ('look', 'lʊk', 'looked'), ('see', 'siː', 'saw'), ('watch', 'wɑːtʃ', 'watched'),
            ('read', 'riːd', 'read'), ('visit', 'ˈvɪz.ɪt', 'visited'), ('stare', 'ster', 'stared'),
        ])
        for row in rows:
            self.assertEqual(row['example']['verb'], row['word'])
        read = rows[3]
        self.assertEqual(read['past_ipa'], 'red')
        table = response.content.decode().split('id="overview"', 1)[1].split('</table>', 1)[0]
        self.assertEqual(table.count('data-lk-say="read"'), 1)
        self.assertIn(f'data-lk-say="{read["past_say"]}"', table)
        self.assertIn('/red/', table)
        self.assertContains(response, read['past_zh'])
        self._rejects(lambda d: d['more']['cards'][0]['overview'].update(past_say='I read every day.'), 'read 的过去式')
        self._rejects(lambda d: d['more']['cards'][0]['overview'].update(past_ipa='riːd'), 'read 的过去式')
        self._rejects(lambda d: d['verbs']['cards'][0]['overview'].update(pair='tv-film'), '概览应引用')

    def test_topic_renders_each_part_and_stays_read_only(self):
        url = reverse('english-looking')
        response = self.client.get(url)
        self.assertContains(response, 'look、see、watch 都是「看」')
        self.assertContains(response, '返回英语语法', count=1)
        self.assertContains(response, 'data-sidebar-layout=".lk-sidebar"')
        topic = response.context
        self.assertEqual([example['view'] for example in topic['observe']['examples']], list(looking.VIEWS))
        self.assertEqual([card['verb'] for card in topic['verbs']['cards']], list(looking.MAIN_VERBS))
        self.assertEqual([card['verb'] for card in topic['more']['cards']], list(looking.MORE_VERBS))
        self.assertEqual([pair['id'] for pair in topic['pairs']['items']],
                         ['look-see', 'tv-film', 'watch-stare', 'read-look', 'visit-see', 'map'])
        self.assertEqual(len(topic['quiz']['questions']), 24)
        self.assertEqual(len(topic['phrases']['items']), 18)
        for card in topic['verbs']['cards'] + topic['more']['cards']:
            for example in card['examples']:
                self.assertContains(response, f'data-lk-say="{escape(example["en"])}"')
        for item in topic['quiz']['questions']:
            self.assertContains(response, f'id="{item["target"]}"', count=1)
        self.assertContains(response, 'data-lk-say="The cat is watching the bird."', count=1)
        self.assertContains(response, 'data-lk-say="The cat is staring at the bird."', count=1)
        self.assertContains(response, 'data-lk-say="See you!"', count=1)
        self.assertContains(response, 'data-lk-spot=', count=4)
        self.assertContains(response, 'data-lk-spot="look" data-lk-caption="小女孩把目光转向树上的鸟。"', count=1)
        self.assertContains(response, 'class="ls-sight lk-look is-on" data-lk-view="look"', count=1)
        self.assertContains(response, 'class="ls-sight lk-see" data-lk-view="see"', count=1)
        self.assertContains(response, 'class="ls-sight lk-watch" data-lk-view="watch"', count=1)
        self.assertContains(response, 'class="ls-sight lk-stare" data-lk-view="stare"', count=1)
        self.assertContains(response, 'data-lk-question=', count=24)
        self.assertContains(response, 'data-lk-option=', count=72)
        self.assertEqual(topic['quiz']['questions'][0]['blank'], ('Please ', ' at the blackboard.'))
        self.assertEqual(topic['quiz']['questions'][0]['sentence'], 'Please look at the blackboard.')
        self.assertEqual(topic['quiz']['questions'][7]['sentence'], 'The baby stared at the light for a long time.')
        for source in topic['sources']:
            self.assertContains(response, f'href="{source["url"]}"')
        # 只读浏览：GET 不得创建会话。
        self.assertNotIn(settings.SESSION_COOKIE_NAME, response.cookies)
        self.assertEqual(self.client.post(url).status_code, 405)

    def test_local_photos_include_credits_and_findable_targets(self):
        response = self.client.get(reverse('english-looking'))
        photos = response.context['photos']
        self.assertEqual(len(photos), 15)
        for key, photo in photos.items():
            self.assertContains(response, photo['src'])
            self.assertContains(response, f'id="credit-{key}"', count=1)
            self.assertContains(response, f'href="#credit-{key}"')
            self.assertContains(response, photo['license_url'])
        for item in response.context['find']['scenes']:
            self.assertContains(response, f'data-lk-find="{item["photo"]["id"]}"', count=1)
            self.assertContains(response, f'data-lk-say="{item["see"]["en"]}"')
        for fields in [{'author': ''}, {'file': '../bird.jpg'}, {'license_url': 'http://invalid/'},
                       {'target': {}}, {'target': {'x': 10, 'y': 5, 'w': 92, 'h': 10}},
                       {'target': {'x': 10, 'y': 5, 'w': 15, 'h': 0}}]:
            with self.subTest(fields=fields), self.assertRaises(ImproperlyConfigured):
                looking._photos({'bird': {**photos['bird'], **fields}})

    def test_scenes_and_cards_require_matching_content(self):
        self._rejects(lambda d: d['find']['scenes'][1]['see'].update(after=' a frog.'), '发现和继续观察')
        self._rejects(lambda d: d['find']['scenes'][2].update(photo='bird'), '小鸟、蝴蝶、青蛙')
        self._rejects(lambda d: d['verbs']['cards'][0].update(photo='no-photo'), '引用的照片不存在')
        self._rejects(lambda d: d['pairs']['items'][0]['a'].update(photo='../frog'), '引用的照片不存在')
        self._rejects(lambda d: d['notes'][0]['compare'].pop(), '提醒「see-no-ing」 缺内容')

    def test_content_validation_rejects_broken_sentences_cards_and_links(self):
        def sentence_with_two_verbs(data):
            data['verbs']['cards'][0]['examples'][0].update(after=' the blackboard and watch the bird.')
        self._rejects(sentence_with_two_verbs, '整句只能出现高亮的这一个「看」的词形')

        def chinese_in_sentence(data):
            data['verbs']['cards'][0]['examples'][1].update(after=' the picture。')
        self._rejects(chinese_in_sentence, '三张卡的 look 卡 第 2 句的例句有误')

        def highlight_other_word(data):
            data['verbs']['cards'][0]['examples'][0].update(word='blackboard')
        self._rejects(highlight_other_word, '整句只能出现高亮的这一个「看」的词形')

        def swapped_cards(data):
            data['verbs']['cards'][1], data['verbs']['cards'][2] = data['verbs']['cards'][2], data['verbs']['cards'][1]
        self._rejects(swapped_cards, '三张卡的几张卡需依次是 look、see、watch')

        def card_with_other_verb(data):
            data['verbs']['cards'][1]['examples'][0].update(word='look')
        self._rejects(card_with_other_verb, '三张卡的 see 卡的例句和正确说法都应用 see')

        def good_without_verb(data):
            data['verbs']['cards'][0]['wrong']['good'] = 'watch the picture'
        self._rejects(good_without_verb, '三张卡的 look 卡的例句和正确说法都应用 look')

        def swapped_views(data):
            data['observe']['examples'][0], data['observe']['examples'][1] = data['observe']['examples'][1], data['observe']['examples'][0]
        self._rejects(swapped_views, '观察的四句需依次用 look、see、watch、stare')

        def swapped_small_cards(data):
            data['more']['cards'][0], data['more']['cards'][1] = data['more']['cards'][1], data['more']['cards'][0]
        self._rejects(swapped_small_cards, '另外三张卡的几张卡需依次是 read、visit、stare')

        def stare_card_with_watch(data):
            data['more']['cards'][2]['examples'][0].update(word='watched')
        self._rejects(stare_card_with_watch, '另外三张卡的 stare 卡的例句和正确说法都应用 stare')

        def unknown_route(data):
            data['links'][0]['route'] = 'no-such-page'
        self._rejects(unknown_route, '相关学习的路由不存在')

        def mixed_link_params(data):
            data['notes'][2]['link'].update(chapter='basics', word='look')
        self._rejects(mixed_link_params, '提醒「where」的链接参数无效')

        def insecure_source(data):
            data['sources']['look']['url'] = 'http://example.com/look'
        self._rejects(insecure_source, '来源资料或链接无效')

    def test_content_validation_rejects_broken_phrases_pairs_and_quiz(self):
        def phrase_with_other_verb(data):
            data['phrases']['items'][0]['en'] = 'watch TV'
        self._rejects(phrase_with_other_verb, '常用说法 第 1 条的说法应只含它自己这个「看」的词形')

        def phrase_with_two_verbs(data):
            data['phrases']['items'][3]['en'] = 'See you. Look!'
        self._rejects(phrase_with_two_verbs, '常用说法 第 4 条的说法应只含它自己这个「看」的词形')

        def narrow_phrases(data):
            # 条数够，但 visit 一条也没有。
            data['phrases']['items'] = [item for item in data['phrases']['items'] if item['verb'] != 'visit'] + [
                {'verb': 'read', 'en': 'read a comic', 'zh': '看漫画'},
                {'verb': 'read', 'en': 'read the sign', 'zh': '看标识'}]
        self._rejects(narrow_phrases, '常用说法应覆盖 look、see、watch、read、visit、stare')

        def pair_same_verb(data):
            data['pairs']['items'][0]['b'] = {
                'verb': 'look', 'en': 'look at a bird', 'zh': '朝它看，说的是动作',
                'sentence': {'before': "Don't ", 'word': 'look at', 'after': ' the bird.', 'zh': '别看那只鸟。'}}
        self._rejects(pair_same_verb, '对照「look-see」两边应是不同的词')

        def pair_sentence_mismatch(data):
            data['pairs']['items'][1]['a']['sentence'].update(word='see')
        self._rejects(pair_sentence_mismatch, '对照「tv-film」两边应是不同的词')

        def pair_duplicate_id(data):
            data['pairs']['items'][1]['id'] = 'look-see'
        self._rejects(pair_duplicate_id, 'look-see 锚点重复')

        def quiz_duplicate_option(data):
            data['quiz']['questions'][0]['options'] = ['look', 'see', 'see']
        self._rejects(quiz_duplicate_option, '选一选第 1 题缺题干、提示或解析')

        def quiz_option_not_a_verb(data):
            data['quiz']['questions'][0]['options'] = ['look', 'see', 'listen']
        self._rejects(quiz_option_not_a_verb, '或选项不是「看」的词形')

        def quiz_answer_not_in_options(data):
            data['quiz']['questions'][0]['answer'] = 'watching'
        self._rejects(quiz_answer_not_in_options, '答案不在选项里')

        def quiz_two_verbs(data):
            data['quiz']['questions'][0]['en'] = 'Please ___ at the bird and watch it.'
        self._rejects(quiz_two_verbs, '选一选第 1 题填上答案后，整句应只出现这一个「看」的词形')

        def quiz_two_blanks(data):
            data['quiz']['questions'][0]['en'] = 'Please ___ at ___ the blackboard.'
        self._rejects(quiz_two_blanks, '选一选第 1 题应只有一个空')

        def quiz_english_clue(data):
            data['quiz']['questions'][0]['clue'] = 'Please look at the blackboard.'
        self._rejects(quiz_english_clue, '提示应为中文')

        def quiz_narrow_answers(data):
            # 题数够，但答案只有 look、see、watch。
            data['quiz']['questions'] = [question for question in data['quiz']['questions']
                                         if question['answer'].lower() in ('look', 'see', 'watch')]
        self._rejects(quiz_narrow_answers, '选一选的答案应覆盖 look、see、watch、read、visit、stare')

    def _rejects(self, mutate, message):
        with self.assertRaises(ImproperlyConfigured, msg=message) as caught:
            looking.prepare_topic(broken(mutate))
        self.assertIn(message, str(caught.exception))


class LookingEntryTests(TestCase):
    def test_topic_is_linked_from_home_grammar_chapter_and_mnemonics(self):
        link = f'href="{reverse("english-looking")}"'
        assert_home_contains(self, link, area='english')
        self.assertContains(self.client.get(reverse('grammar')), link, count=1)
        # 八章里没有讲动词辨析的章，挂在语法初认识章页，排在 in、on、at 之后。
        self.assertContains(self.client.get(reverse('grammar'), {'chapter': 'basics'}), link, count=1)
        self.assertContains(self.client.get(reverse('english-mnemonics')), link, count=1)
        # 两个专题互相链接：本专题的提醒链到 in、on、at 的易混对照。
        self.assertContains(self.client.get(reverse('english-prepositions')), link, count=1)

    def test_deep_links_point_at_real_cards_and_sections(self):
        self.assertContains(self.client.get(reverse('english-mnemonics')), 'id="confusing-usage"', count=1)
        self.assertContains(self.client.get(reverse('english-prepositions')), 'id="pair-tree"', count=1)
        self.assertContains(self.client.get(reverse('english-go')), 'id="routes"', count=1)
