import copy
import io
import json
import tempfile
from pathlib import Path
from urllib.parse import parse_qs, urlsplit
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.core.exceptions import ValidationError
from django.core.management import call_command
from django.test import TestCase
from django.urls import reverse
from django.utils.html import escape
from config.test_helpers import home_pages, next_home_url
from .entry_registry import ENGLISH_TOPIC_GROUPS, SPECIAL_ENTRIES
from .importing import import_snapshot
from .models import ContentItem, Grade, Module, Placement, Stage, Subject, Textbook, TextbookBook, TextbookEdition, Unit, \
    published_items, published_textbook_books


def minimal_snapshot():
    return {'schema_version': 1, 'modules': [{
        'code': 'math', 'source_file': 'primary/math-data.js', 'sha256': 'a' * 64,
        'data': {'units': [{'id': 'test-unit', 'name': '数字', 'points': [
            {'id': 'point-1', 'title': '认识数字', 'overview': '测试内容', 'items': ['十进制'], 'fig': 'figure-reference'},
        ]}], 'formulas': [{'title': '测试公式', 'items': ['1 + 1 = 2']}]},
    }]}


class PlatformFixture(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command('seed_platform', stdout=io.StringIO())
        import_snapshot(minimal_snapshot(), publish=True)
        cls.item = ContentItem.objects.get(title='认识数字')
        cls.collection = TextbookBook.objects.get(code='primary-math-all')
        cls.unit = cls.collection.units.get(code='test-unit')


def english_snapshot():
    return {'schema_version': 1, 'modules': [{
        'code': 'english', 'source_file': 'primary/english-data.js', 'sha256': 'b' * 64,
        'data': {
            'ENGLISH_UNITS': [{'id': '4a-u1', 'book': '四年级上册', 'name': 'Unit 1  I love sports', 'zh': '我爱运动',
                               'words': [{'en': 'sport', 'ipa': '/spɔːt/', 'zh': 'n. 运动', 'emoji': '⚽'}]}],
            'ENGLISH_DIALOGUES': [{'id': '4a-u1-d1', 'unitId': '4a-u1', 'title': 'Start up  Read and answer',
                                   'zh': '你能做到吗', 'emoji': '💬',
                                   'lines': [{'who': 'Amy', 'emoji': '👧', 'en': 'Can you jump high, Daming?', 'zh': '你能跳得很高吗？'},
                                             {'who': 'Daming', 'emoji': '👦', 'en': 'Yes, I can.', 'zh': '是的，我能。'}]}],
            'ENGLISH_BOOKS': ['四年级上册'], 'ENGLISH_WORDS': [],
        }}]}


def knowledge_snapshot():
    """primary/knowledge-data.js 新版单一数据源的形状：课文素材 + 单元板块 + 顶层古诗文。"""
    return {'schema_version': 1, 'modules': [{
        'code': 'knowledge', 'source_file': 'primary/knowledge-data.js', 'sha256': 'c' * 64,
        'data': {
            'textbook': '人教版（统编版·新课标）语文四年级上册', 'edition': '测试修订版 · 一个单元一课',
            'units': [{'id': 'u1', 'no': '第一单元', 'name': '自然之美', 'emoji': '🌊', 'color': '#2f9bd6',
                       'banner': 'bn-u1', 'intro': '壮丽山河，四时之美。',
                       'goals': ['边读边想象画面'],
                       'book': {'title': '快乐读书吧', 'points': ['读《中国神话传说》']},
                       'lessons': [{'id': '1', 'title': '观潮', 'tag': '精读', 'author': '赵宗成 朱明元',
                                    'fig': 'tide', 'img': 'images/lessons/qiantang.jpg',
                                    'overview': '课文描绘了钱塘江大潮由远而近的全过程。',
                                    'main': ['潮来时：白浪翻滚，形成两丈多高的水墙。'],
                                    'excerpts': ['浪潮犹如千万匹白色战马齐头并进。'],
                                    'authorLife': '课文改写自观潮报道。',
                                    'authorBio': '两位作者亲睹大潮后写下此篇。',
                                    'videos': [{'bvid': 'BV1aP4y1Z7QR', 'title': '钱塘江大潮现场', 'up': '央视频',
                                                'dur': 532, 'note': '现场实拍'}]}]}],
            'poems': [{'title': '鹿柴', 'dynasty': '唐', 'author': '王维', 'kind': '诗',
                       'fig': 'luzhai', 'img': 'images/poems/luzhai.jpg', 'lines': ['空山不见人，但闻人语响。'],
                       'note': '泛指空幽的意境。', 'notes': [['但', '只']],
                       'life': '王维，唐代诗人。', 'bio': '本诗作于辋川别业。', 'bg': '隐居辋川时所作。', 'videos': []}],
            'sayings': [], 'polyphonic': [], 'similar': [],
        }}]}


class EnglishTextbookTests(PlatformFixture):
    def test_review_word_keeps_its_own_unit_and_only_displays_teaching_content(self):
        snapshot = english_snapshot()
        snapshot['modules'][0]['data']['ENGLISH_UNITS'].append({
            'id': '4a-u6', 'book': '四年级上册', 'name': 'Unit 6 Find your way',
            'words': [{
                'key': '4a-u6:right', 'unitId': '4a-u6', 'tag': 'review', 'en': 'right',
                'ipa': '/raɪt/', 'zh': 'adv. 向右', 'memo': '伸出右手。',
                'parts': [{'t': 'igh', 'd': '第 2段'}],
                'links': [{'type': 'opp', 'en': 'left', 'zh': '向左', 'inBook': True, 'key': '4a-u6:left'}],
            }],
        })
        import_snapshot(snapshot, publish=True)
        import_snapshot(snapshot, publish=True)
        item = ContentItem.objects.get(source_key='primary:english:4a-u6:4a-u6:right')
        self.assertEqual(item.placements.get().unit.code, '4a-u6')
        unit = self.client.get('/books/primary-english-first/?unit=4a-u6&tab=words')
        self.assertContains(unit, 'data-say-seq="right"', count=1)
        self.assertContains(unit, 'data-say="left"')
        detail = self.client.get(f'/items/{item.pk}/')
        for page in (unit, detail):
            for text in ('向右', '/raɪt/', '伸出右手。', 'data-say="igh"', 'data-say="turn right"'):
                self.assertContains(page, text)
        self.assertContains(detail, 'left 向左')
        for metadata in ('unitId', 'inBook', '4a-u6:left'):
            self.assertNotContains(detail, metadata)

    def test_unit_and_detail_share_additional_expressions_without_altering_original_cards(self):
        snapshot = english_snapshot()
        original = [{'en': 'play sports', 'zh': '做运动'}]
        word = snapshot['modules'][0]['data']['ENGLISH_UNITS'][0]['words'][0]
        word.update(key='4a-u1:sport', phrases=original)
        import_snapshot(snapshot, publish=True)
        item = ContentItem.objects.get(source_key='primary:english:4a-u1:4a-u1:sport')
        unit_url = '/books/primary-english-first/?unit=4a-u1'
        detail_url = f'/items/{item.pk}/'
        for url in (unit_url, detail_url):
            response = self.client.get(url)
            self.assertContains(response, 'data-say="a team sport"', count=1)
            self.assertContains(response, '你最喜欢什么运动？', count=1)
            self.assertNotContains(response, 'data-say-seq="a team sport"')
        self.assertContains(self.client.get(unit_url), 'data-say="play sports"')
        item.refresh_from_db()
        self.assertEqual(item.source_payload['phrases'], original)
        item.import_locked = True
        item.save(update_fields=['import_locked'])
        for url in (unit_url, detail_url):
            self.assertNotContains(self.client.get(url), 'data-say="a team sport"')
        self.assertContains(self.client.get(unit_url), 'data-say="play sports"')

    def test_expressions_depend_on_the_source_unit_not_just_the_word(self):
        from .english_word_links import english_word_expressions
        units = {}
        for unit, phrase in [('4a-u3', 'a waterproof coat'), ('4b-u6', 'take off your coat')]:
            item = ContentItem(kind='word', title='coat', source_key=f'primary:english:{unit}:{unit}:coat')
            self.assertEqual(english_word_expressions(item, units)['phrases'][0][0], phrase)
        for key in ('primary:english:4a-u3:4b-u6:coat', 'manual:coat', 'primary:english:4a-u9:4a-u9:coat'):
            self.assertIsNone(english_word_expressions(ContentItem(kind='word', source_key=key), units))

    def test_travel_unit_uses_curated_links_for_existing_word_cards(self):
        snapshot = english_snapshot()
        snapshot['modules'][0]['data']['ENGLISH_UNITS'].append({
            'id': '4a-u5', 'book': '四年级上册', 'name': "Unit 5 Let's go!",
            'words': [{
                'key': '4a-u5:bus', 'en': 'bus', 'zh': '公交车',
                'links': [{'type': 'group', 'en': 'train', 'zh': '火车'}],
            }],
        })
        import_snapshot(snapshot, publish=True)
        bus = ContentItem.objects.get(source_key='primary:english:4a-u5:4a-u5:bus')
        url = '/books/primary-english-first/?unit=4a-u5&tab=words'
        response = self.client.get(url)
        self.assertContains(response, f'id="w-{bus.pk}"')
        for word in ('bus stop', 'bus driver', 'train', 'subway', 'tram'):
            self.assertContains(response, f'data-say="{word}"')
        bus.refresh_from_db()
        self.assertEqual(bus.source_payload['links'], [{'type': 'group', 'en': 'train', 'zh': '火车'}])

        bus.import_locked = True
        bus.save(update_fields=['import_locked'])
        response = self.client.get(url)
        self.assertContains(response, 'data-say="train"')
        self.assertNotContains(response, 'data-say="bus stop"')

    def test_dialogue_import_and_texts_tab(self):
        report = import_snapshot(english_snapshot(), publish=True)
        self.assertGreaterEqual(report['created'], 1)
        item = ContentItem.objects.get(kind='dialogue', title__contains='Start up')
        self.assertEqual(item.source_payload['lines'][0]['who'], 'Amy')
        detail = self.client.get(f'/items/{item.pk}/')
        self.assertContains(detail, '你能跳得很高吗？')
        self.assertContains(detail, 'data-say="Can you jump high, Daming? Yes, I can."')
        self.assertNotRegex(detail.content.decode(), r'data-say="[^"]*[一-鿿]')
        response = self.client.get('/books/primary-english-first/?unit=4a-u1&tab=texts')
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'dialogue-card')
        self.assertContains(response, 'Can you jump high, Daming?')
        self.assertContains(response, '本单元全部课文')
        self.assertContains(response, 'id="tts-text-scope"')
        self.assertContains(response, 'data-tts-sequence="#english-dialogues"')
        self.assertContains(response, 'data-tts-pausable="true"')
        self.assertContains(response, '从头开始')
        self.assertContains(response, 'id="tts-sequence-stop"')
        self.assertContains(response, 'data-reading-select aria-pressed="false"')
        self.assertContains(response, 'data-say-seq="Can you jump high, Daming?"')
        self.assertContains(response, 'data-say-seq="Yes, I can."')
        self.assertContains(response, 'id="tts-interval"')
        self.assertContains(response, 'id="tts-repeat"')
        words = self.client.get('/books/primary-english-first/?unit=4a-u1')
        self.assertContains(words, 'class="wcard"', count=1)
        self.assertContains(words, '1 个单词')
        self.assertContains(words, 'id="tts-interval"')
        self.assertContains(words, 'id="tts-repeat"')
        self.assertContains(words, 'data-tts-sequence="#english-cards"')
        self.assertContains(words, 'class="word-select"')
        self.assertContains(words, 'reading-focus.js')
        self.assertNotContains(words, item.title)

    def test_seed_renames_english_module_once(self):
        Module.objects.filter(code='english').update(name='教材同步单词')
        call_command('seed_platform', stdout=io.StringIO())
        self.assertEqual(Module.objects.get(code='english').name, '英语教材')


class CatalogTests(PlatformFixture):
    def test_math_filter_lists_mathematicians(self):
        response = self.client.get(reverse('home'), {'area': 'math'})
        self.assertContains(response, f'href="{reverse("math-stories")}"')
        self.assertContains(response, '数学家的故事')

    def test_interdisciplinary_filter_opens_file_topics_without_a_textbook_module(self):
        response = self.client.get(reverse('home'), {'area': 'interdisciplinary'})
        cards = response.context['entry_cards']
        self.assertTrue(all(card['area'] == 'interdisciplinary' for card in cards))
        chip = next(chip for chip in response.context['area_chips'] if chip['area'] == 'interdisciplinary')
        self.assertEqual((chip['label'], chip['count'], chip['on']), ('跨学科', len(cards), True))
        self.assertContains(response, f'href="{reverse("time-story")}"')
        self.assertContains(response, f'href="{reverse("great-works")}"')
        self.assertContains(response, f'href="{reverse("money-trade")}"')
        self.assertContains(response, f'href="{reverse("energy-environment")}"')

    def test_cross_module_placement_cannot_publish_hidden_content(self):
        import_snapshot(english_snapshot(), publish=True)
        english = TextbookBook.objects.get(code='primary-english-first')
        self.collection.is_published = False
        self.collection.save(update_fields=['is_published'])
        placement = Placement(unit=english.units.get(), item=self.item)
        with self.assertRaises(ValidationError):
            placement.save()
        # 即使历史数据绕过模型保存，公开查询也应继续隐藏该内容。
        Placement.objects.bulk_create([placement])
        self.assertFalse(published_items().filter(pk=self.item.pk).exists())
        self.assertEqual(self.client.get(reverse('item', args=[self.item.pk])).status_code, 404)

    def test_seed_is_idempotent_and_preserves_changes(self):
        Module.objects.filter(code='math').update(name='我的数学')
        call_command('seed_platform', stdout=io.StringIO())
        self.assertEqual(Module.objects.count(), 8)
        self.assertEqual(Grade.objects.count(), 6)
        self.assertEqual(Module.objects.get(code='math').name, '我的数学')
        self.assertFalse(Group.objects.get(name='内容编辑').permissions.exclude(content_type__app_label='catalog').exists())

    def test_home_and_filtered_catalog(self):
        # 书架与筛选表单已下线（教材册专属书架在各模块页），筛选仅保留在 API 层。
        self.assertNotContains(self.client.get('/'), '教材书架')
        self.assertNotContains(self.client.get('/'), '搜索学习册或知识点')
        self.assertEqual(self.client.get('/api/v1/catalog/?grade=primary-1').json()['total'], 0)
        self.assertEqual(self.client.get('/api/v1/catalog/?grade=primary-4&subject=math').json()['total'], 1)
        self.assertEqual(self.client.get('/api/v1/catalog/?edition=pep-chinese').json()['total'], 0)
        self.assertEqual(self.client.get('/api/v1/catalog/?grade=unknown').status_code, 400)
        self.assertEqual(self.client.get('/api/v1/items/?q=数字').json()['total'], 1)

    def test_module_count_groups_multiple_books(self):
        # 同一模块可并存多本教材册（如 english 上/下册场景）：换一套教材再建一本。
        edition = TextbookEdition.objects.create(code='bnu-math-4b', name='北师大版数学四下', subject=self.item.module.subject,
                                                 publisher='北京师范大学出版社', version='v1')
        textbook = Textbook.objects.create(code='bnu-math-4b-2026', name='北师大版数学 · 四年级下册',
                                           edition=edition, grade=self.collection.textbook.grade, term='second')
        TextbookBook.objects.create(code='math-second', name='第二本数学', module=self.item.module,
                                    textbook=textbook, is_published=True)
        response = self.client.get('/')
        card = next(c for c in response.context['entry_cards'] if c['name'] == '数学教材')
        self.assertEqual(card['badge'], '2 本学习册')

    def test_home_renders_every_registered_special_card(self):
        """按首页的翻页链接读完整目录，专题按注册顺序渲染。"""
        registered = {reverse(spec['route']): spec['name'] for spec in SPECIAL_ENTRIES}
        pages = list(home_pages(self))
        expected_total = Module.objects.filter(is_active=True).count() + len(SPECIAL_ENTRIES)
        card_urls = []
        for index, response in enumerate(pages, 1):
            with self.subTest(page=index):
                cards = response.context['entry_cards']
                self.assertEqual(response.context['entry_page'].number, index)
                self.assertEqual(len(cards), min(12, expected_total - len(card_urls)))
                self.assertContains(response, 'class="module-card ', count=len(cards))
                for card in cards:
                    if card['url'] in registered:
                        self.assertContains(response, escape(registered[card['url']]))
                        self.assertContains(response, f'href="{card["url"]}"')
                card_urls.extend(card['url'] for card in cards)
        self.assertEqual(len(card_urls), expected_total)
        self.assertEqual(len(set(card_urls)), expected_total)
        self.assertEqual(card_urls[-len(registered):], list(registered))
        self.assertNotContains(pages[0], '数学公式')
        self.assertNotContains(pages[0], f'href="{reverse("math-formulas")}"')
        self.assertNotContains(pages[-1], 'more-topics')

    def test_home_only_returns_a_page_after_filtering(self):
        response = self.client.get('/?area=english&grade=primary-4&topics=all')
        cards = response.context['entry_cards']
        self.assertEqual(len(cards), 12)
        self.assertTrue(all(card['area'] == 'english' for card in cards))
        self.assertContains(response, 'class="module-card ', count=12)
        self.assertNotContains(response, 'href="/words/tree/"')
        self.assertNotContains(response, 'topics=all')
        self.assertContains(response, 'href="/modules/english/?grade=primary-4"')
        self.assertContains(response, 'href="?area=math&amp;grade=primary-4#modules-title"')
        self.assertContains(response, 'home-topics.js')
        short = self.client.get('/?area=history')
        self.assertNotContains(short, 'more-topics')

    def test_home_next_link_returns_the_same_cards_with_or_without_javascript(self):
        first = self.client.get('/?area=english&grade=primary-4')
        next_url = next_home_url(first)
        next_location = urlsplit(next_url)
        self.assertEqual(parse_qs(next_location.query), {'area': ['english'], 'grade': ['primary-4'], 'page': ['2']})
        self.assertEqual(next_location.fragment, 'modules-title')
        second = self.client.get(next_url)
        fragment = self.client.get(next_url, headers={'Accept': 'application/json'})
        self.assertEqual(fragment.status_code, 200)
        self.assertIn('accept', [value.strip().lower() for value in fragment.headers['Vary'].split(',')])
        payload = fragment.json()
        cards = second.context['entry_cards']
        self.assertEqual(len(cards), 12)
        self.assertTrue(all(card['area'] == 'english' for card in cards))
        self.assertEqual(payload['total'], first.context['entry_page'].paginator.count)
        self.assertEqual(urlsplit(next_home_url(second)).query, urlsplit(payload['next_url']).query)
        self.assertEqual(payload['html'].count('class="module-card '), len(cards))
        self.assertContains(second, payload['html'])
        self.assertContains(second, 'rel="prev"')
        self.assertContains(second, 'href="?area=math&amp;grade=primary-4#modules-title"')
        self.assertNotContains(first, f'<h3>{escape(cards[0]["name"])}</h3>')
        self.assertNotContains(first, f'href="{cards[0]["url"]}"')

        last_page = first.context['entry_page'].paginator.num_pages
        last = self.client.get('/', {'area': 'english', 'page': last_page}, headers={'Accept': 'application/json'})
        self.assertEqual(last.status_code, 200)
        self.assertEqual(last.json()['next_url'], '')
        self.assertIn(f'href="{reverse("words-tree")}"', last.json()['html'])

    def test_english_groups_cover_every_entry_once(self):
        cards = [card for page in home_pages(self, area='english') for card in page.context['entry_cards']]
        keys = [card['key'] for card in cards]
        self.assertCountEqual(keys, [key for _, _, entries in ENGLISH_TOPIC_GROUPS for key in entries])
        for group, _, entries in ENGLISH_TOPIC_GROUPS:
            with self.subTest(group=group):
                response = self.client.get('/', {'area': 'english', 'group': group})
                expected = [key for key in keys if key in entries]
                self.assertEqual([card['key'] for card in response.context['entry_cards']], expected[:12])
        self.assertNotContains(self.client.get('/?area=math&group=words'), '英语专题分类')

    def test_search_across_english_pages_and_grammar_examples(self):
        for term, first in [('词根', 'words-tree'), ('时态', 'english-timeline'), ('BORROW', 'english-borrow'),
                            ('ｉｎ', 'english-prepositions'), ('look for', 'english-find'),
                            ('don’t', 'english-negation'), ('borrow from', 'english-borrow')]:
            with self.subTest(term=term):
                page = self.client.get('/', {'topic': term})
                self.assertEqual(page.context['entry_cards'][0]['key'], first)
        page = self.client.get('/', {'area': 'english', 'group': 'words', 'topic': '时态'})
        self.assertContains(page, '没有找到相关专题')
        self.assertContains(page, '清除搜索')
        self.assertNotContains(page, 'more-topics')
        self.assertEqual(page.context['topic_groups'][0]['count'], 1)

    def test_search_filters_before_paging_and_keeps_module_links_clean(self):
        page = self.client.get('/', {'area': 'english', 'topic': '英语', 'grade': 'primary-4'})
        self.assertContains(page, 'class="module-card ', count=12)
        self.assertContains(page, 'href="/modules/english/?grade=primary-4"')
        url = next_home_url(page)
        self.assertEqual(parse_qs(urlsplit(url).query)['topic'], ['英语'])
        data = self.client.get(url, headers={'Accept': 'application/json'}).json()
        self.assertEqual(data['total'], page.context['entry_page'].paginator.count)
        self.assertEqual(data['html'].count('class="module-card '), 12)
        self.assertEqual(parse_qs(urlsplit(data['next_url']).query)['topic'], ['英语'])

    def test_home_questionbank_special_entry_in_heading(self):
        """题库跨学科、内部再分领域：整体入口在专题区标题右侧特殊放置，网格不出现「挑战题库」卡；
        奥数挑战作为数学向专题单独上网格。"""
        response = self.client.get('/')
        self.assertContains(response, reverse('questionbank'))
        names = [card['name'] for page in home_pages(self) for card in page.context['entry_cards']]
        self.assertNotIn('挑战题库', names)
        self.assertIn('奥数挑战', names)

    def test_grammar_has_one_home_entry_and_follows_module_visibility(self):
        grammar = Module.objects.get(code='grammar')
        grammar_url = reverse('grammar')
        for area in (None, 'english'):
            with self.subTest(area=area):
                pages = list(home_pages(self, area=area))
                cards = [card for page in pages for card in page.context['entry_cards']]
                urls = [card['url'] for card in cards]
                self.assertEqual(len(urls), len(set(urls)))
                grammar_cards = [card for card in cards if card['url'] == grammar_url]
                self.assertEqual(len(grammar_cards), 1)
                self.assertEqual(grammar_cards[0]['name'], grammar.name)
                english_chip = next(chip for chip in pages[0].context['area_chips'] if chip['area'] == 'english')
                self.assertEqual(english_chip['count'], sum(card['area'] == 'english' for card in cards))

        grammar.is_active = False
        grammar.save(update_fields=['is_active'])
        for area in (None, 'english'):
            with self.subTest(inactive=True, area=area):
                urls = [card['url'] for page in home_pages(self, area=area) for card in page.context['entry_cards']]
                self.assertNotIn(grammar_url, urls)

    def test_area_filter_single_select(self):
        """专题单选筛选：按 ?area= 过滤卡片，无效值回退全部。"""
        response = self.client.get('/?area=poetry')
        self.assertContains(response, '飞花令')
        self.assertContains(response, '诗词地图')
        self.assertNotContains(response, '数学教材')
        self.assertNotContains(response, '场景成语')
        # 无效值回退全部卡片。
        self.assertContains(self.client.get('/?area=bogus'), '数学教材')
        self.assertContains(self.client.get('/'), '数学教材')

    def test_visibility_is_consistent_across_every_read_path(self):
        item_path = f'/items/{self.item.pk}/'
        for target, field, value in [
            (self.item, 'status', 'draft'), (self.collection, 'is_published', False),
            (self.item.module, 'is_active', False),
        ]:
            old = getattr(target, field)
            setattr(target, field, value)
            target.save()
            self.assertEqual(self.client.get(item_path).status_code, 404)
            self.assertEqual(self.client.get(f'/api/v1/items/{self.item.pk}/').status_code, 404)
            self.assertNotContains(self.client.get('/'), '认识数字')
            self.assertNotIn(str(self.item.pk), str(self.client.get('/api/v1/items/').json()))
            setattr(target, field, old)
            target.save()
        self.item.placements.all().delete()
        self.assertEqual(self.client.get(item_path).status_code, 404)

    def test_hidden_items_do_not_make_collection_match_search(self):
        self.item.status = 'draft'
        self.item.save()
        self.assertEqual(self.client.get('/api/v1/catalog/?q=认识数字').json()['total'], 0)

    def test_search_matches_sections_body_only(self):
        # 教材正文已迁入类型化 sections；标题与概要排除后仍应能按正文命中。
        self.item.title = '无关标题'
        self.item.summary = ''
        self.item.body = ''
        self.item.sections = [{'type': 'text', 'title': '要点', 'text': '勾股定理是直角三角形的秘密'}]
        self.item.save()
        self.assertEqual(self.client.get('/api/v1/items/?q=直角三角形').json()['total'], 1)
        self.assertEqual(self.client.get('/api/v1/items/?q=无关标题').json()['total'], 1)

    def test_textbook_subject_consistency_and_reusable_placements(self):
        self.collection.textbook = Textbook.objects.get(code='pep-chinese-4a-2026')
        with self.assertRaises(ValidationError):
            self.collection.full_clean()
        # 同模块的另一本教材册（如 english 上/下册场景）：内容可复用编入。
        edition = TextbookEdition.objects.create(code='bnu-math-4b', name='北师大版数学四下', subject=self.item.module.subject,
                                                 publisher='北京师范大学出版社', version='v1')
        textbook = Textbook.objects.create(code='bnu-math-4b-2026', name='北师大版数学 · 四年级下册',
                                           edition=edition, grade=self.collection.textbook.grade, term='second')
        other = TextbookBook.objects.create(code='math-second', name='第二本数学',
            module=self.item.module, textbook=textbook, is_published=True)
        unit = Unit.objects.create(textbook_book=other, code='u1', title='复习')
        Placement(unit=unit, item=self.item).full_clean()
        invalid = ContentItem.objects.create(module=Module.objects.get(code='knowledge'), title='语文')
        with self.assertRaises(ValidationError):
            Placement(unit=unit, item=invalid).full_clean()

    def test_parent_moves_cannot_break_existing_curriculum(self):
        self.item.module = Module.objects.get(code='knowledge')
        with self.assertRaises(ValidationError):
            self.item.full_clean()
        self.collection.module = Module.objects.get(code='knowledge')
        with self.assertRaises(ValidationError):
            self.collection.full_clean()
        textbook = Textbook.objects.get(code='bnu-math-4a-2026')
        textbook.edition = TextbookEdition.objects.get(code='pep-chinese')
        with self.assertRaises(ValidationError):
            textbook.full_clean()

    def test_content_structure_validation_and_html_escaping(self):
        self.item.sections = {'bad': 'shape'}
        with self.assertRaises(ValidationError):
            self.item.full_clean()
        self.item.sections = [{'title': '安全文本', 'text': '<script>alert(1)</script>'}]
        self.item.save()
        response = self.client.get(f'/items/{self.item.pk}/')
        self.assertContains(response, '&lt;script&gt;')
        self.assertNotContains(response, '<script>alert(1)</script>')

    def test_can_extend_to_new_grade_subject_and_textbook_without_code_changes(self):
        stage = Stage.objects.create(code='junior', name='初中')
        grade = Grade.objects.create(code='junior-1', name='七年级', stage=stage)
        subject = Subject.objects.create(code='physics', name='物理')
        edition = TextbookEdition.objects.create(code='physics-example', name='测试版本', subject=subject, publisher='测试', version='v1')
        textbook = Textbook.objects.create(code='physics-7', name='物理七年级', edition=edition, grade=grade, term='full')
        module = Module.objects.create(code='physics', name='物理模块', subject=subject)
        book = TextbookBook(code='physics-7', name='七年级物理', module=module, textbook=textbook, is_published=True)
        book.full_clean()
        book.save()
        self.assertEqual(self.client.get('/api/v1/catalog/?grade=junior-1&subject=physics').json()['total'], 1)


class ShelfPartitionTests(PlatformFixture):
    """教材同步书架：目录只承载教材管线，专题由独立玩法应用承载。"""

    def test_book_semantics_are_explicit(self):
        self.assertIsInstance(self.collection, TextbookBook)
        self.assertEqual(self.collection.kind, 'textbook')
        self.assertIn(self.collection, published_textbook_books())

    def test_home_shelf_renders_textbook_section_only(self):
        # 首页不再渲染书架：教材同步册的专属书架在英语模块页（语文/数学模块卡
        # 已直挂文件编排的教材册，模块页变成落地页，不再列书）。
        response = self.client.get('/')
        self.assertNotContains(response, '教材书架')
        self.assertContains(response, '英语教材')
        self.assertNotContains(response, '主题探索')
        english = Module.objects.get(code='english')
        TextbookBook.objects.create(code='primary-english-first', name='外研版新标准英语（三起）· 四年级上册',
                                    module=english, textbook=Textbook.objects.get(code='fltrp-english-4a-2026'),
                                    is_published=True)
        module_page = self.client.get('/modules/english/')
        self.assertContains(module_page, '外研版新标准英语（三起）· 四年级上册')
        # 语文/数学模块页是教材册落地页，不再出现书架网格。
        self.assertContains(self.client.get('/modules/math/'), '进入数学教材')

    def test_api_reports_textbook_kind(self):
        data = self.client.get('/api/v1/catalog/').json()
        self.assertEqual({c['kind'] for c in data['collections']}, {'textbook'})
        self.assertEqual(data['collections'][0]['code'], 'primary-math-all')


class ContentBlockTests(PlatformFixture):
    def test_imported_fig_becomes_leading_figure_block(self):
        self.assertEqual(self.item.schema_version, 2)
        self.assertEqual(self.item.sections[0], {'type': 'figure', 'fig': 'figure-reference'})
        self.assertTrue(all(s.get('type') == 'text' for s in self.item.sections[1:]))

    def test_v1_sections_stay_valid_at_version_1(self):
        self.item.sections = [{'title': '旧分节', 'text': '正文'}]
        self.item.save()
        self.item.refresh_from_db()
        self.assertEqual(self.item.schema_version, 1)

    def test_v2_blocks_and_validation_rules(self):
        self.item.sections = [
            {'type': 'figure', 'fig': 'demo-angle', 'caption': '角的测量'},
            {'type': 'text', 'title': '要点', 'text': '正文'},
        ]
        self.item.full_clean()
        self.item.save()
        self.item.refresh_from_db()
        self.assertEqual(self.item.schema_version, 2)
        for bad in [
            [{'type': 'quote', 'fig': 'x'}],
            [{'type': 'figure', 'fig': '  '}],
            [{'type': 'figure', 'fig': 'x' * 121}],
            [{'type': 'figure', 'fig': 'x', 'extra': 1}],
            [{'type': 'figure', 'fig': 'x', 'caption': '长' * 201}],
            [{'type': 'text', 'title': 't'}],
            [{'type': 'text', 'title': 't', 'text': 'x', 'extra': 1}],
        ]:
            self.item.sections = bad
            with self.assertRaises(ValidationError):
                self.item.full_clean()

    def test_figure_block_renders_placeholder_with_escaped_caption(self):
        self.item.sections = [{'type': 'figure', 'fig': 'pv-table', 'caption': '数<b>位</b>'},
                              {'type': 'text', 'title': '要点', 'text': '正文'}]
        self.item.save()
        response = self.client.get(f'/items/{self.item.pk}/')
        self.assertContains(response, 'data-fig-placeholder')
        self.assertContains(response, 'data-fig-lib="Figures"')
        self.assertContains(response, 'data-fig-fig="pv-table"')
        self.assertContains(response, '数&lt;b&gt;位&lt;/b&gt;')
        self.assertContains(response, 'figures/loader.js')

    def test_v1_item_does_not_load_figure_assets(self):
        self.item.sections = [{'title': '纯文本', 'text': '正文'}]
        self.item.save()
        response = self.client.get(f'/items/{self.item.pk}/')
        self.assertNotContains(response, 'data-fig-placeholder')
        self.assertNotContains(response, 'figures/figures.js')

    def test_item_api_reports_schema_version(self):
        data = self.client.get(f'/api/v1/items/{self.item.pk}/').json()
        self.assertEqual(data['schema_version'], 2)
        self.assertEqual(data['sections'][0]['type'], 'figure')


class ConvertFiguresTests(PlatformFixture):
    @staticmethod
    def make_legacy_item(fixture):
        return ContentItem.objects.create(
            module=fixture.item.module, kind='knowledge', title='旧版图示内容',
            sections=[{'title': '要点', 'text': '正文'}], source_payload={'fig': 'demo-angle', 'id': 'x'},
            status='published', source_file='primary/math-data.js', source_hash='a' * 64)

    def test_convert_adds_block_and_is_idempotent(self):
        legacy = self.make_legacy_item(self)
        out = io.StringIO()
        call_command('convert_figures', stdout=out)
        legacy.refresh_from_db()
        self.assertEqual(legacy.sections[0], {'type': 'figure', 'fig': 'demo-angle'})
        self.assertEqual(legacy.sections[1], {'type': 'text', 'title': '要点', 'text': '正文'})
        self.assertEqual(legacy.schema_version, 2)
        stats = json.loads(out.getvalue())
        self.assertEqual(stats['converted'], 1)
        self.assertEqual(stats['already_v2'], 1)
        second = io.StringIO()
        call_command('convert_figures', stdout=second)
        stats2 = json.loads(second.getvalue())
        self.assertEqual(stats2['converted'], 0)
        self.assertEqual(stats2['already_v2'], 2)

    def test_dry_run_writes_nothing(self):
        legacy = self.make_legacy_item(self)
        call_command('convert_figures', '--dry-run', stdout=io.StringIO())
        legacy.refresh_from_db()
        self.assertEqual(legacy.schema_version, 1)
        self.assertNotIn('type', legacy.sections[0])

    def test_locked_item_is_skipped(self):
        legacy = self.make_legacy_item(self)
        legacy.import_locked = True
        legacy.save()
        out = io.StringIO()
        call_command('convert_figures', stdout=out)
        stats = json.loads(out.getvalue())
        self.assertEqual(stats['import_locked'], 1)
        self.assertEqual(stats['converted'], 0)
        legacy.refresh_from_db()
        self.assertEqual(legacy.schema_version, 1)


class ImportTests(PlatformFixture):
    def test_english_relation_ui_metadata_is_skipped_and_teaching_extras_are_preserved(self):
        snapshot = {'schema_version': 1, 'modules': [{
            'code': 'english', 'source_file': 'primary/english-data.js', 'sha256': 'a' * 64,
            'data': {
                'ENGLISH_UNITS': [{'id': '4a-u1', 'name': 'Unit 1', 'book': '四年级上册',
                                   'words': [{'en': 'apple', 'zh': '苹果'}]}],
                'RELATION_META': {'synonym': {'label': '近义词', 'color': '#345678'}},
                'RELATION_ORDER': ['synonym'],
                'WORD_ZH': {'pear': '梨'},
            },
        }]}
        import_snapshot(snapshot, publish=True)
        items = ContentItem.objects.filter(module__code='english')
        self.assertEqual(set(items.values_list('title', flat=True)), {'apple', '关联词释义'})
        reference = items.get(source_key='primary:english:reference:WORD_ZH')
        self.assertEqual(reference.source_payload, {'WORD_ZH': {'pear': '梨'}})
        self.assertIn('梨', reference.sections[0]['text'])

    def test_command_skips_non_textbook_sources_even_when_module_exists(self):
        # seed_platform 已创建 words；旧库还可能保留其他专题模块。
        self.assertTrue(Module.objects.filter(code='words').exists())
        Module.objects.create(code='geo', name='地理专题', subject=self.item.module.subject)
        snapshot = minimal_snapshot()
        snapshot['modules'][0]['data']['units'][0]['points'][0]['title'] = '教材正常更新'
        for code, units_key in [('words', 'WORD_UNITS'), ('geo', 'units'), ('future-topic', 'units')]:
            snapshot['modules'].append({
                'code': code, 'source_file': f'primary/{code}-data.js', 'sha256': 'b' * 64,
                'data': {units_key: []},
            })
        before = set(ContentItem.objects.values_list('pk', flat=True))
        with tempfile.TemporaryDirectory() as temp:
            file = Path(temp) / 'snapshot.json'
            file.write_text(json.dumps(snapshot))
            output = io.StringIO()
            call_command('import_primary', str(file), publish=True, stdout=output)
        self.assertEqual(json.loads(output.getvalue())['skipped_modules'], ['words', 'geo', 'future-topic'])
        self.assertEqual(set(ContentItem.objects.values_list('pk', flat=True)), before)
        self.assertEqual(TextbookBook.objects.count(), 1)
        self.item.refresh_from_db()
        self.assertEqual(self.item.title, '教材正常更新')

    def test_repeat_import_keeps_ids_and_preserves_archival_state(self):
        before = set(ContentItem.objects.values_list('id', flat=True))
        self.item.status = 'archived'
        self.item.save()
        self.collection.is_published = False
        self.collection.save()
        report = import_snapshot(minimal_snapshot(), publish=True)
        self.assertEqual(report['created'], 0)
        self.assertEqual(before, set(ContentItem.objects.values_list('id', flat=True)))
        self.item.refresh_from_db()
        self.collection.refresh_from_db()
        self.assertEqual(self.item.status, 'archived')
        self.assertFalse(self.collection.is_published)

    def test_import_lock_preserves_manual_fields_and_raw_source(self):
        self.item.title = '人工标题'
        self.item.import_locked = True
        self.item.save()
        snapshot = minimal_snapshot()
        snapshot['modules'][0]['data']['units'][0]['points'][0]['title'] = '外部修改'
        self.assertEqual(import_snapshot(snapshot, publish=True)['locked'], 1)
        self.item.refresh_from_db()
        self.assertEqual(self.item.title, '人工标题')
        self.assertEqual(self.item.source_payload['fig'], 'figure-reference')
        self.assertEqual(self.item.source_payload['title'], '认识数字')

    def test_command_dry_run_and_atomic_failure(self):
        snapshot = minimal_snapshot()
        snapshot['modules'][0]['data']['units'][0]['points'][0]['title'] = '新标题'
        snapshot['modules'].append({
            'code': 'words', 'source_file': 'primary/words-data.js', 'sha256': 'b' * 64,
            'data': {'WORD_UNITS': []},
        })
        with tempfile.TemporaryDirectory() as temp:
            file = Path(temp) / 'snapshot.json'
            file.write_text(json.dumps(snapshot))
            call_command('import_primary', str(file), dry_run=True, stdout=io.StringIO())
            self.item.refresh_from_db()
            self.assertEqual(self.item.title, '认识数字')
            snapshot['modules'].append(copy.deepcopy(snapshot['modules'][0]))
            file.write_text(json.dumps(snapshot))
            from django.core.management.base import CommandError
            with self.assertRaises(CommandError):
                call_command('import_primary', str(file), stdout=io.StringIO())
            self.item.refresh_from_db()
            self.assertEqual(self.item.title, '认识数字')


def math_snapshot():
    """primary/math-data.js 新版单一数据源：单元横幅 + 知识点生活情境照片 + 视频清单。"""
    return {'schema_version': 1, 'modules': [{
        'code': 'math', 'source_file': 'primary/math-data.js', 'sha256': 'd' * 64,
        'data': {
            'textbook': '北师大版（新课标）数学四年级上册', 'edition': '测试修订版 · 一个单元一个知识点',
            'meta': {'subject': '数学', 'textbook': '北师大版（新课标）', 'grade': '四年级', 'volume': '上册'},
            'banners': {'mu1': 'images/math/banner-mu1.jpg', 'formulas': 'images/math/banner-mformulas.jpg'},
            'videos': {'groups': [{'id': 'blocks', 'name': '数字积木动画', 'desc': '边玩边学'}],
                       'list': [{'id': 'nb-s1', 'group': 'blocks', 'bvid': 'BV15KTx6SEGr', 'title': '数字积木 第一季',
                                 'up': 'B站少儿 · Numberblocks', 'dur': 600, 'cover': 'images/math/videos/v-nb-s1.jpg',
                                 'note': '一集一个数字，认识数与运算'}]},
            'formulas': [{'title': '亿以内数位顺序表', 'items': ['个级、万级、亿级']}],
            'units': [{'id': 'mu1', 'no': '第一单元', 'name': '认识更大的数', 'emoji': '🔢', 'color': '#2f9bd6',
                       'banner': 'mban-mu1', 'intro': '认识万级与亿级的计数单位。',
                       'goals': ['感受大数'], 'points': [
                           {'id': 'p1', 'title': '数一数', 'fig': 'count', 'life': '十万张纸摞起来大约厚 10 米。',
                            'overview': '认识万级计数单位。', 'items': ['十万'], 'recall': '口诀'}]}],
        }}]}


class KnowledgeImportTests(PlatformFixture):
    """knowledge 新版单一数据源导入：素材字段中文化、实景图片块、单元板块不丢。"""

    @classmethod
    def setUpTestData(cls):
        super().setUpTestData()
        import_snapshot(knowledge_snapshot(), publish=True)
        cls.lesson = ContentItem.objects.get(title='观潮')
        cls.poem_card = ContentItem.objects.get(source_key='primary:knowledge:reference:poems')
        cls.guide = ContentItem.objects.get(source_key='primary:knowledge:u1:__overview')

    def test_lesson_sections_use_chinese_labels_and_image_block(self):
        by_title = {s.get('title'): s for s in self.lesson.sections if s.get('title')}
        self.assertEqual(self.lesson.sections[0]['type'], 'image')
        self.assertEqual(self.lesson.sections[0]['src'], 'images/lessons/qiantang.jpg')
        for expected in ('原文金句', '作者小传', '作者简介', '拓展视频', '内容梳理'):
            self.assertIn(expected, by_title)
        # 英文键名不再泄漏进任何块。
        for section in self.lesson.sections:
            self.assertNotIn('img：', section.get('text', ''))
            title = str(section.get('title', ''))
            self.assertTrue(not title or not title.isascii(), title)
        self.assertIn('B站编号', by_title['拓展视频']['text'])
        self.assertIn('UP 主', by_title['拓展视频']['text'])

    def test_unit_guide_keeps_book_and_goals(self):
        titles = [s.get('title') for s in self.guide.sections]
        self.assertIn('快乐读书吧', titles)
        self.assertIn('学习目标', titles)

    def test_poem_reference_card_keeps_life_and_background(self):
        # 顶层古诗文暂按一张汇总资料卡导入（逐首拆卡是下一步升级）；小传/背景保留，img 不泄漏。
        text = ''.join(s.get('text', '') for s in self.poem_card.sections)
        self.assertEqual(self.poem_card.title, '古诗文')
        self.assertIn('鹿柴', text)
        self.assertIn('人物小传', text)
        self.assertIn('创作背景', text)
        self.assertNotIn('img：', text)


class MathImportTests(PlatformFixture):
    """math 新版单一数据源导入：情境照片按 id 派生、横幅进单元指南、meta/banners 不立卡。"""

    @classmethod
    def setUpTestData(cls):
        super().setUpTestData()
        import_snapshot(math_snapshot(), publish=True)
        cls.point = ContentItem.objects.get(title='数一数')
        cls.guide = ContentItem.objects.get(source_key='primary:math:mu1:__overview')

    def test_point_photo_and_life_label(self):
        self.assertEqual(self.point.sections[0]['type'], 'image')
        self.assertEqual(self.point.sections[0]['src'], 'images/math/p-p1.jpg')
        by_title = {s.get('title'): s for s in self.point.sections if s.get('title')}
        self.assertIn('生活中的数学', by_title)
        self.assertIn('十万张纸', by_title['生活中的数学']['text'])

    def test_unit_guide_has_banner_image(self):
        self.assertEqual(self.guide.sections[0]['type'], 'image')
        self.assertEqual(self.guide.sections[0]['src'], 'images/math/banner-mu1.jpg')
        titles = [s.get('title') for s in self.guide.sections]
        self.assertIn('学习目标', titles)

    def test_meta_and_banners_do_not_become_cards(self):
        from catalog.models import Unit
        reference = Unit.objects.get(textbook_book__code='primary-math-all', code='reference')
        titles = [p.item.title for p in reference.placements.select_related('item')]
        self.assertIn('拓展视频', titles)
        self.assertNotIn('meta', titles)
        self.assertNotIn('banners', titles)
        videos_card = next(p.item for p in reference.placements.select_related('item') if p.item.title == '拓展视频')
        text = ''.join(s.get('text', '') for s in videos_card.sections)
        self.assertIn('数字积木 第一季', text)
        self.assertNotIn('cover：', text)

    def test_reference_cards_get_their_banners(self):
        # 公式速查卡取 banners['formulas'] 作横幅；单元指南按 mban- 前缀归一化解析。
        formulas = ContentItem.objects.get(source_key='primary:math:reference:formulas')
        self.assertEqual(formulas.sections[0], {'type': 'image', 'src': 'images/math/banner-mformulas.jpg',
                                                'alt': '公式速查'})
        guide = ContentItem.objects.get(source_key='primary:math:mu1:__overview')
        self.assertEqual(guide.sections[0]['src'], 'images/math/banner-mu1.jpg')
