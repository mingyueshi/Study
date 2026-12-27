import json
import re

from django.conf import settings
from django.core.exceptions import ImproperlyConfigured
from django.templatetags.static import static
from django.test import SimpleTestCase, TestCase, override_settings
from django.urls import reverse
from django.utils.html import escape

from . import mind_maps


class MindMapContentTests(SimpleTestCase):
    def test_maps_are_ready_for_photo_prompts_and_bilingual_examples(self):
        data = mind_maps.read_json(mind_maps.SOURCE)
        maps = mind_maps.validate(data)
        self.assertEqual([(chart['en'], len(chart['nodes'])) for chart in maps],
                         [('take', 6), ('School', 8), ('happy', 8), ('play', 6), ('sun', 6), ('water', 8),
                          ('light', 6), ('tree', 8), ('breakfast', 6), ('hand', 6), ('move', 6), ('home', 8),
                          ('baby', 8), ('food', 8), ('shape', 8), ('weather', 8), ('job', 8), ('rhyme', 8),
                          ('sea', 8), ('material', 8), ('habitat', 8),
                          ('body', 8), ('opposite', 8), ('tool', 8),
                          ('letter', 8), ('menu', 8), ('music', 8),
                          ('hidden', 8), ('wear', 8), ('builder', 8),
                          ('double', 8), ('sport', 8), ('cook', 8),
                          ('vowel', 8), ('travel', 8), ('change', 8),
                          ('silent', 8), ('group', 8), ('visit', 8),
                          ('join', 8), ('cover', 8), ('season', 8)])
        self.assertEqual([n['id'] for n in maps[1]['nodes']],
                         ['teacher', 'student', 'read', 'write', 'book', 'notebook', 'classroom', 'library'])
        self.assertEqual(json.loads(json.dumps(maps)), maps)
        for chart in maps:
            for node in chart['nodes']:
                with self.subTest(chart=chart['id'], node=node['id']):
                    photo = node['photo']
                    self.assertTrue(photo['src'].startswith(static('english_')))
                    self.assertTrue(photo['url'].startswith('https://'))
                    self.assertTrue(photo['license_url'].startswith('https://'))
                    self.assertRegex(photo['alt'], '[一-龥]')
                    self.assertRegex(node['sentence'], '[A-Za-z]')
                    self.assertRegex(node['translation'], '[一-龥]')
                    self.assertNotRegex(node['hint'], '[A-Za-z]')

    def test_invalid_or_ambiguous_exercises_are_rejected(self):
        for field, value in [('id', '../take'), ('photo', '../classroom'),
                             ('ipa', ''), ('en', ''), ('note', None), ('translation', ' '), ('hint', 'take a bus')]:
            with self.subTest(field=field, value=value):
                data = mind_maps.read_json(mind_maps.SOURCE)
                data[0]['nodes'][0][field] = value
                with self.assertRaises(ImproperlyConfigured):
                    mind_maps.validate(data)
        for field in ('id', 'en', 'zh', 'photo'):
            with self.subTest(duplicate=field):
                data = mind_maps.read_json(mind_maps.SOURCE)
                nodes = data[-1]['nodes']
                nodes[1][field] = nodes[0][field]
                with self.assertRaises(ImproperlyConfigured):
                    mind_maps.validate(data)
        data = mind_maps.read_json(mind_maps.SOURCE)
        data[1]['nodes'].reverse()
        with self.assertRaisesRegex(ImproperlyConfigured, 'School'):
            mind_maps.validate(data)

    def test_quizzes_restore_the_original_sentence_including_compound_words_and_spaces(self):
        maps = mind_maps.validate(mind_maps.read_json(mind_maps.SOURCE))
        for chart in maps:
            for node in chart['nodes']:
                if chart['id'] in {'take', 'school', 'happy'}:
                    self.assertNotIn('quiz', node)
                    continue
                with self.subTest(chart=chart['id'], node=node['id']):
                    q = node['quiz']
                    self.assertEqual(q['before'] + q['answer'] + q['after'], node['sentence'])
                    self.assertEqual(len({*q['others'], q['answer']}), 3)
                    if chart['id'] == 'sun':
                        self.assertTrue(q['before'].endswith('sun ' if node['id'] == 'sun-hat' else 'sun'))
                    elif chart['id'] in {'water', 'tree'} | mind_maps.SPELLING_MAPS:
                        self.assertEqual(q['answer'], node['en'])
                    elif chart['id'] == 'play':
                        self.assertTrue(node['en'].startswith(q['answer'] + ' '))
                    elif chart['id'] == 'breakfast':
                        self.assertTrue(node['en'].startswith('a ' + q['answer'] + ' of '))
                    elif chart['id'] == 'light':
                        self.assertIn('light', node['en'].split())
                        self.assertIn(q['answer'], node['en'].split())

    def test_photo_recall_has_a_chinese_prompt_and_unique_photos(self):
        data = mind_maps.read_json(mind_maps.SOURCE)
        charts = mind_maps.validate(data)
        urls = [node['photo']['url'] for chart in charts for node in chart['nodes']]
        self.assertEqual(len(set(urls)), 322)
        urls.extend(node['compound']['photo']['url'] for chart in charts
                    for node in chart['nodes'] if 'compound' in node)
        self.assertEqual(len(set(urls)), 326)
        self.assertEqual([chart['id'] for chart in charts if chart.get('photo_prompt')],
                         ['light', 'tree', 'breakfast', 'hand', 'move', 'home', 'baby', 'food', 'shape',
                          'weather', 'job', 'rhyme', 'sea', 'material', 'habitat', 'body', 'opposite', 'tool',
                          'letter', 'menu', 'music', 'hidden', 'wear', 'builder', 'double', 'sport', 'cook',
                          'vowel', 'travel', 'change', 'silent', 'group', 'visit', 'join', 'cover', 'season'])
        breakfast = next(chart for chart in data if chart['id'] == 'breakfast')
        for prompt in ('', '先找 a glass of milk', '123', None):
            with self.subTest(prompt=prompt), self.assertRaisesRegex(ImproperlyConfigured, 'breakfast'):
                breakfast['photo_prompt'] = prompt
                mind_maps.validate(data)

    def test_associations_work_in_both_directions(self):
        maps = mind_maps.validate(mind_maps.read_json(mind_maps.SOURCE))
        pairs = {
            'hand': [('wash', 'dry'), ('shake', 'hold'), ('handbag', 'handprint')],
            'move': [('walk', 'run'), ('crawl', 'climb'), ('swim', 'fly')],
            'home': [('bedroom', 'bed'), ('kitchen', 'fridge'), ('bathroom', 'bathtub'), ('living-room', 'sofa')],
            'baby': [('cat', 'kitten'), ('dog', 'puppy'), ('hen', 'chick'), ('duck', 'duckling')],
            'food': [('grapes', 'raisins'), ('milk', 'cheese'), ('wheat', 'flour'), ('corn', 'popcorn')],
            'shape': [('circle', 'clock'), ('triangle', 'sandwich'), ('square', 'chessboard'), ('rectangle', 'door')],
            'weather': [('sunny', 'cap'), ('rainy', 'umbrella'), ('windy', 'kite'), ('snowy', 'gloves')],
            'job': [('baker', 'bread'), ('pilot', 'plane'), ('painter', 'brush'), ('farmer', 'tractor')],
            'rhyme': [('boat', 'goat'), ('mouse', 'house'), ('bee', 'key'), ('shell', 'bell')],
            'sea': [('horse', 'seahorse'), ('star', 'starfish'), ('lion', 'lionfish'), ('clown', 'clownfish')],
            'material': [('wood', 'chair'), ('clay', 'vase'), ('wool', 'scarf'), ('glass', 'jar')],
            'habitat': [('desert', 'camel'), ('forest', 'monkey'), ('pond', 'frog'), ('ocean', 'whale')],
            'body': [('eye', 'needle'), ('neck', 'bottle'), ('teeth', 'comb'), ('face', 'watch')],
            'opposite': [('open', 'closed'), ('full', 'empty'), ('wet', 'dry'), ('day', 'night')],
            'tool': [('hammer', 'nail'), ('screwdriver', 'screw'), ('saw', 'log'), ('wrench', 'nut')],
            'letter': [('cake', 'lake'), ('bat', 'hat'), ('rock', 'sock'), ('bear', 'pear')],
            'menu': [('panda', 'bamboo'), ('squirrel', 'acorn'), ('penguin', 'fish'), ('koala', 'eucalyptus')],
            'music': [('violin', 'strings'), ('drum', 'drumsticks'), ('piano', 'keys'), ('trumpet', 'valves')],
            'hidden': [('ant', 'plant'), ('car', 'carrot'), ('owl', 'bowl'), ('pea', 'peach')],
            'wear': [('head', 'helmet'), ('wrist', 'bracelet'), ('waist', 'belt'), ('foot', 'boot')],
            'builder': [('bird', 'nest'), ('spider', 'web'), ('beaver', 'dam'), ('rabbit', 'burrow')],
            'double': [('sheep', 'wheel'), ('moon', 'spoon'), ('apple', 'pepper'), ('doll', 'pillow')],
            'sport': [('tennis', 'racket'), ('hockey', 'puck'), ('golf', 'club'), ('archery', 'target')],
            'cook': [('toaster', 'toast'), ('blender', 'smoothie'), ('oven', 'pizza'), ('pan', 'egg')],
            'vowel': [('bag', 'bug'), ('pin', 'pen'), ('map', 'mop'), ('ship', 'shop')],
            'travel': [('train', 'track'), ('bicycle', 'pedal'), ('canoe', 'paddle'), ('helicopter', 'rotor')],
            'change': [('caterpillar', 'butterfly'), ('bud', 'flower'), ('dough', 'loaf'), ('sand', 'sandcastle')],
            'silent': [('knee', 'knife'), ('lamb', 'thumb'), ('castle', 'whistle'), ('island', 'aisle')],
            'group': [('elephant', 'herd'), ('goose', 'flock'), ('wolf', 'pack'), ('dolphin', 'pod')],
            'visit': [('museum', 'skeleton'), ('aquarium', 'shark'), ('airport', 'runway'), ('observatory', 'telescope')],
            'join': [('ear', 'ring'), ('tea', 'pot'), ('basket', 'ball'), ('mail', 'box')],
            'cover': [('hedgehog', 'spines'), ('parrot', 'feathers'), ('crocodile', 'scales'), ('fox', 'fur')],
            'season': [('spring', 'tulip'), ('summer', 'watermelon'), ('autumn', 'pumpkin'), ('winter', 'snowman')],
        }
        for chart in maps:
            nodes = {node['id']: node for node in chart['nodes']}
            if chart['id'] not in pairs:
                self.assertFalse(any('partner' in node for node in nodes.values()))
                continue
            for left, right in pairs[chart['id']]:
                self.assertEqual(nodes[left]['partner']['id'], right)
                self.assertEqual(nodes[right]['partner']['id'], left)
                self.assertNotEqual(nodes[left]['partner']['prompt'], nodes[right]['partner']['prompt'])

    def test_printed_question_does_not_give_away_the_missing_words(self):
        for chart in mind_maps.read_json(mind_maps.SOURCE):
            for item in chart['nodes']:
                with self.subTest(chart=chart['id'], word=item['en']):
                    self.assertNotRegex(chart['question'], rf"(?ai)\b{re.escape(item['en'])}\b")

    def test_letter_pairs_change_only_the_initial_letter(self):
        chart = next(chart for chart in mind_maps.read_json(mind_maps.SOURCE) if chart['id'] == 'letter')
        for item in chart['nodes']:
            other = item['partner']['id']
            with self.subTest(word=item['en']):
                self.assertNotEqual(item['en'][0], other[0])
                self.assertEqual(item['en'][1:], other[1:])

    def test_hidden_word_needs_one_unambiguous_start_and_partner(self):
        for invalid in ('apple', 'antant', 'antcar'):
            data = mind_maps.read_json(mind_maps.SOURCE)
            nodes = next(chart for chart in data if chart['id'] == 'hidden')['nodes']
            nodes[4]['en'] = nodes[4]['quiz']['answer'] = invalid
            nodes[4]['sentence'] = f'I see an {invalid}.'
            nodes[0]['sentence'] = f'An ant sits on an {invalid}.'
            with self.subTest(word=invalid), self.assertRaisesRegex(ImproperlyConfigured, 'hidden/'):
                mind_maps.validate(data)

    def test_double_letters_are_unique_within_each_word_and_each_column(self):
        data = mind_maps.read_json(mind_maps.SOURCE)
        chart = next(chart for chart in mind_maps.validate(data) if chart['id'] == 'double')
        self.assertEqual([node['double_letters'] for node in chart['nodes']], ['ee', 'oo', 'pp', 'll'] * 2)
        for left, right in [('shep', 'wheel'), ('sheeep', 'wheel'), ('coffee', 'wheel'),
                            ('sheep', 'spool'), ('book', 'spool')]:
            with self.subTest(left=left, right=right), self.assertRaisesRegex(ImproperlyConfigured, 'double'):
                data = mind_maps.read_json(mind_maps.SOURCE)
                nodes = next(chart for chart in data if chart['id'] == 'double')['nodes']
                for node, term in [(nodes[0], left), (nodes[4], right)]:
                    node['en'] = node['quiz']['answer'] = term
                nodes[0]['sentence'] = f'I see a {left} and a {right}.'
                nodes[4]['sentence'] = f'I see a {right}.'
                mind_maps.validate(data)

    def test_vowel_pairs_swap_one_inner_vowel_and_have_unique_partners(self):
        data = mind_maps.read_json(mind_maps.SOURCE)
        chart = next(chart for chart in mind_maps.validate(data) if chart['id'] == 'vowel')
        self.assertEqual([node['vowel_letter'] for node in chart['nodes']], list('aiaiueoo'))
        for left, right in [('bg', 'bug'), ('beag', 'bug'), ('ag', 'ug'), ('ba', 'bu'),
                            ('bag', 'bun'), ('pan', 'pun')]:
            with self.subTest(left=left, right=right), self.assertRaisesRegex(ImproperlyConfigured, 'vowel'):
                nodes = next(chart for chart in data if chart['id'] == 'vowel')['nodes']
                for node, term in [(nodes[0], left), (nodes[4], right)]:
                    node['en'] = node['quiz']['answer'] = term
                nodes[0]['sentence'] = f'I see a {left} and a {right}.'
                nodes[4]['sentence'] = f'I see a {right}.'
                mind_maps.validate(data)

    def test_silent_letters_have_unique_positions_and_matched_consonants(self):
        data = mind_maps.read_json(mind_maps.SOURCE)
        nodes = next(chart for chart in data if chart['id'] == 'silent')['nodes']
        self.assertEqual([node['silent_letter'] for node in nodes], list('kbts') * 2)
        for bad in (None, '', 'kn', 'i', 'x', 'n'):
            with self.subTest(letter=bad), self.assertRaisesRegex(ImproperlyConfigured, 'silent'):
                nodes[4]['silent_letter'] = bad
                mind_maps.validate(data)

    def test_group_names_use_the_right_plural_in_both_directions(self):
        data = mind_maps.read_json(mind_maps.SOURCE)
        nodes = next(chart for chart in mind_maps.validate(data) if chart['id'] == 'group')['nodes']
        self.assertEqual([node['group_phrase'] for node in nodes],
                         ['a herd of elephants', 'a flock of geese', 'a pack of wolves', 'a pod of dolphins'] * 2)
        goose = next(chart for chart in data if chart['id'] == 'group')['nodes'][1]
        for bad in (None, 'goose', 'gooses', 'geese!'):
            with self.subTest(plural=bad), self.assertRaisesRegex(ImproperlyConfigured, 'group'):
                goose['plural'] = bad
                mind_maps.validate(data)

    def test_compounds_have_a_fixed_order_and_an_independent_photo(self):
        data = mind_maps.read_json(mind_maps.SOURCE)
        nodes = next(chart for chart in data if chart['id'] == 'join')['nodes']
        self.assertEqual([node['compound']['en'] for node in nodes[:4]],
                         ['earring', 'teapot', 'basketball', 'mailbox'])
        word = nodes[0].pop('compound')
        with self.assertRaisesRegex(ImproperlyConfigured, '合成词'):
            mind_maps.validate(data)
        nodes[4]['compound'] = nodes[0]['compound'] = word
        with self.assertRaisesRegex(ImproperlyConfigured, '合成词'):
            mind_maps.validate(data)
        del nodes[4]['compound']
        for field, invalid in [('en', 'ringear'), ('en', 'earing'), ('zh', 'earring'),
                               ('sentence', 'I wear earrings.'), ('translation', 'earring'),
                               ('photo', nodes[4]['photo']), ('photo', nodes[1]['compound']['photo'])]:
            nodes[0]['compound'] = {**word, field: invalid}
            with self.subTest(field=field, invalid=invalid), self.assertRaisesRegex(ImproperlyConfigured, 'join'):
                mind_maps.validate(data)

    def test_audio_partner_prompt_is_required_in_chinese_on_supported_maps_only(self):
        data = mind_maps.read_json(mind_maps.SOURCE)
        letter = next(chart for chart in data if chart['id'] == 'letter')
        for bad in ('', '听到 cake 选湖', '123', None):
            letter['audio_partner_prompt'] = bad
            with self.subTest(prompt=bad), self.assertRaisesRegex(ImproperlyConfigured, 'letter'):
                mind_maps.validate(data)
        del letter['audio_partner_prompt']
        with self.assertRaisesRegex(ImproperlyConfigured, 'letter'):
            mind_maps.validate(data)
        data[0]['audio_partner_prompt'] = '找一找'
        with self.assertRaisesRegex(ImproperlyConfigured, 'take'):
            mind_maps.validate(data)

    def test_listening_instructions_and_paired_sentences(self):
        data = mind_maps.read_json(mind_maps.SOURCE)
        music = next(chart for chart in data if chart['id'] == 'music')
        self.assertIn('特写', music['listen_prompt'])
        prompt = music['listen_prompt']
        music['listen_prompt'] = '听到 drum 选全图'
        with self.assertRaisesRegex(ImproperlyConfigured, '听音找图'):
            mind_maps.validate(data)
        music['listen_prompt'] = prompt
        music['nodes'][0]['sentence'] = 'I play the violin.'
        with self.assertRaisesRegex(ImproperlyConfigured, '左列例句'):
            mind_maps.validate(data)

    def test_body_part_names_reappear_in_the_object_examples(self):
        chart = next(chart for chart in mind_maps.read_json(mind_maps.SOURCE) if chart['id'] == 'body')
        for item in chart['nodes'][4:]:
            with self.subTest(word=item['en']):
                self.assertRegex(item['sentence'], rf"\b{item['partner']['id']}\b")

    def test_rhymes_share_the_same_vowel_and_ending(self):
        data = mind_maps.read_json(mind_maps.SOURCE)
        chart = next(chart for chart in data if chart['id'] == 'rhyme')
        # 这八个单音节词各以一个辅音开头，余下部分应相同。
        nodes = {node['id']: node for node in chart['nodes']}
        for node in nodes.values():
            other = nodes[node['partner']['id']]
            with self.subTest(word=node['en']):
                self.assertNotEqual(node['ipa'][0], other['ipa'][0])
                self.assertEqual(node['ipa'][1:], other['ipa'][1:])
        self.assertEqual({node['ipa'][1:] for node in nodes.values()}, {'oʊt', 'aʊs', 'iː', 'el'})

    def test_partner_must_be_present_reciprocal_and_prompt_in_chinese(self):
        for edit in [None, {}, {'id': 'bedroom'}, {'id': 'sofa'}, {'id': 'missing'},
                     {'prompt': '选 bed'}, {'prompt': '123'}, {'prompt': '<b>床</b>'}]:
            data = mind_maps.read_json(mind_maps.SOURCE)
            first = next(chart for chart in data if chart['id'] == 'home')['nodes'][0]
            partner = first.pop('partner')
            if edit is not None:
                first['partner'] = {**partner, **edit} if edit else {}
            with self.subTest(edit=edit), self.assertRaisesRegex(ImproperlyConfigured, 'home/bedroom 找搭档'):
                mind_maps.validate(data)

    def test_spelling_requires_a_whole_word_without_spaces(self):
        for term, answer in [('cat', 'at'), ('tabby cat', 'tabby cat')]:
            data = mind_maps.read_json(mind_maps.SOURCE)
            node = next(chart for chart in data if chart['id'] == 'baby')['nodes'][0]
            node['en'] = term
            node['sentence'] = f'It is a {term}.'
            node['quiz']['answer'] = answer
            with self.subTest(term=term), self.assertRaisesRegex(ImproperlyConfigured, '自己拼写'):
                mind_maps.validate(data)

    def test_quiz_rejects_missing_ambiguous_and_invalid_choices(self):
        for edit in [None, {}, {'answer': 'see'}, {'others': ['set', 'set']},
                     {'others': ['rise', 'set']}, {'others': ['set']}, {'others': [[], 'set']},
                     {'others': ['<div>', 'set']}]:
            with self.subTest(edit=edit):
                data = mind_maps.read_json(mind_maps.SOURCE)
                data[4]['nodes'][0]['quiz'] = edit
                if edit:
                    data[4]['nodes'][0]['quiz'] = {'answer': 'rise', 'others': ['light', 'set'], **edit}
                with self.assertRaisesRegex(ImproperlyConfigured, 'sun/sunrise'):
                    mind_maps.validate(data)
        for sentence in ('We watch the sun.', 'Two sunrises.', 'A sunrise and another sunrise.'):
            with self.subTest(sentence=sentence):
                data = mind_maps.read_json(mind_maps.SOURCE)
                data[4]['nodes'][0]['sentence'] = sentence
                with self.assertRaisesRegex(ImproperlyConfigured, '唯一定位'):
                    mind_maps.validate(data)

    def test_school_has_one_phrase_for_each_action_and_object(self):
        data = mind_maps.read_json(mind_maps.SOURCE)
        patterns = data[1]['patterns']
        patterns['read-notebook']['phrase'] = 'a book'
        with self.assertRaisesRegex(ImproperlyConfigured, '缺少物品名'):
            mind_maps.validate(data)
        del patterns['read-notebook']
        with self.assertRaisesRegex(ImproperlyConfigured, '四种动宾搭配'):
            mind_maps.validate(data)

    def test_photo_must_be_local_and_carry_attribution_and_a_license(self):
        with self.assertRaises(ImproperlyConfigured):
            mind_maps.resolve_photo('alias/camera', {'alias': {'camera': {'topic': 'borrow'}}})
        photo = mind_maps.read_json(mind_maps.SOURCE.with_name('english-bring-photos.json'))['classroom']
        for field, value in [('file', '../classroom.jpg'), ('file', 'no-such-photo.jpg'), ('license', ''),
                             ('author', None), ('url', 'javascript:void(0)'), ('license_url', 'https://'),
                             ('author_url', None), ('author_url', 'javascript:void(0)')]:
            with self.subTest(field=field, value=value), self.assertRaises(ImproperlyConfigured):
                mind_maps.resolve_photo('bring/classroom', {'bring': {'classroom': {**photo, field: value}}})


class MindMapPageTests(SimpleTestCase):
    def test_photographer_website_is_linked_in_credits_and_print(self):
        page = self.client.get(reverse('word-mind-maps'), {'map': 'breakfast'})
        self.assertContains(page, 'href="https://ms-fox.pl/"', count=2)
        for node in page.context['current']['nodes']:
            self.assertContains(page, f'href="{escape(node["photo"]["url"])}"', count=2)
            self.assertContains(page, f'<a href="{escape(node["photo"]["license_url"])}">')

        weather = self.client.get(reverse('word-mind-maps'), {'map': 'weather'})
        self.assertContains(weather, 'href="https://www.directline.com/"', count=2)

        body = self.client.get(reverse('word-mind-maps'), {'map': 'body'})
        self.assertContains(body, 'href="https://www.genusfotografen.se/"', count=2)

    def test_get_is_read_only_and_defaults_to_take(self):
        url = reverse('word-mind-maps')
        self.assertEqual(url, '/words/maps/')
        page = self.client.get(url)
        self.assertContains(page, '英语单词思维导图')
        self.assertEqual(page.context['study_area'], 'english')
        self.assertEqual(page.context['current']['id'], 'take')
        self.assertIsNone(page.context['selected'])
        self.assertNotIn(settings.SESSION_COOKIE_NAME, page.cookies)
        self.assertEqual(self.client.post(url).status_code, 405)

    @override_settings(ALLOWED_HOSTS=['study.example.com'], STATIC_URL='/study-assets/')
    def test_relative_navigation_and_local_photos_follow_the_site_configuration(self):
        for key in mind_maps.MAP_SIZES:
            with self.subTest(key=key):
                page = self.client.get(reverse('word-mind-maps'), {'map': key},
                                       secure=True, HTTP_HOST='study.example.com')
                current = page.context['current']
                self.assertContains(page, f'data-map="{key}"')
                self.assertContains(page, f'data-say="{current["en"]}"')
                self.assertContains(page, escape(current['guide']))
                self.assertContains(page, 'data-mode="quiz"', count=int(key in mind_maps.QUIZ_MAPS))
                self.assertContains(page, 'data-mode="partner"', count=int(key in mind_maps.PARTNER_MAPS))
                self.assertContains(page, 'class="mm-photo-toggle"', count=int(key in mind_maps.PHOTO_MAPS))
                audio_partner = key in {'letter', 'menu', 'music', 'hidden', 'wear', 'builder',
                                        'double', 'sport', 'cook', 'vowel', 'travel', 'change',
                                        'silent', 'group', 'visit', 'join', 'cover', 'season'}
                self.assertContains(page, 'class="mm-partner-modes"', count=int(audio_partner))
                self.assertContains(page, 'value="audioPartner"', count=int(audio_partner))
                covering = audio_partner or key in {'body', 'opposite', 'tool'}
                self.assertContains(page, 'class="mm-cover-toggle"', count=int(covering))
                connecting = covering or key in {'sea', 'material', 'habitat'}
                self.assertContains(page, 'class="mm-connect-toggle"', count=int(connecting))
                self.assertContains(page, 'class="mm-connect"', count=int(connecting))
                listening = connecting or key in {'weather', 'job', 'rhyme'}
                self.assertContains(page, 'class="mm-listen-toggle"', count=int(listening))
                self.assertContains(page, 'class="mm-listen"', count=int(listening))
                can_spell = listening or key in {'baby', 'food', 'shape'}
                self.assertContains(page, 'class="mm-spell-toggle"', count=int(can_spell))
                for chart in page.context['maps']:
                    self.assertContains(page, f'href="?map={chart["id"]}"')
                    self.assertContains(page, f'<small>{escape(chart["label"])}</small>')
                for node in current['nodes']:
                    if 'compound' in node:
                        extra = node['compound']['photo']
                        self.assertTrue(extra['src'].startswith('/study-assets/english_'))
                        self.assertContains(page, f'href="{escape(extra["url"])}"', count=1)
                        self.assertNotContains(page, f'src="{extra["src"]}"')
                    photo = node['photo']
                    self.assertTrue(photo['src'].startswith('/study-assets/english_'))
                    self.assertContains(page, f'src="{photo["src"]}"')
                    self.assertContains(page, f'href="{escape(photo["url"])}"')
                    self.assertContains(page, f'href="{escape(photo["license_url"])}"')
                    self.assertContains(page, f'data-say="{escape(node["en"])}"')

    def test_node_selection_is_scoped_to_its_map(self):
        url = reverse('word-mind-maps')
        page = self.client.get(url, {'map': 'school', 'node': 'teacher'})
        self.assertEqual(page.context['current']['en'], 'School')
        self.assertEqual(page.context['selected']['en'], 'teacher')
        self.assertContains(page, 'data-selected="teacher"')
        for key, node, expected in [('happy', 'teacher', 'happy'), ('school', 'not-found', 'school'),
                                    ('unknown', 'teacher', 'take')]:
            with self.subTest(key=key, node=node):
                response = self.client.get(url, {'map': key, 'node': node})
                self.assertEqual(response.context['current']['id'], expected)
                self.assertIsNone(response.context['selected'])


class MindMapEntryTests(TestCase):
    def test_new_topic_sits_in_english_alongside_the_word_tree(self):
        page = self.client.get('/', {'area': 'english'})
        self.assertContains(page, '英语单词思维导图')
        self.assertContains(page, 'href="/words/maps/"')
        self.assertContains(page, 'href="/words/tree/"')
        self.assertNotContains(self.client.get('/', {'area': 'math'}), 'href="/words/maps/"')
