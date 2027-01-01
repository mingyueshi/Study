import json
import re
from collections import Counter, defaultdict
from urllib.parse import parse_qs, urlsplit
from xml.etree import ElementTree

from django.conf import settings
from django.core.exceptions import ImproperlyConfigured
from django.test import SimpleTestCase

from .compounds import compound_url, get_compounds
from .tree_connections import course_index
from .tree_growth import question_index
from .tree_mastery import MAPS, WRITTEN, ability, map_units, usage_clues, usage_pairs, visible_words
from .tree_practice import answer_mode, get_questions
from .tree_review import mark_answer
from .tree_usage import SOURCES, build_usage_questions


class UsageTests(SimpleTestCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.sources = {root: json.loads(path.read_text(encoding='utf-8')) for root, path in SOURCES.items()}
        cls.old = [q for q in get_questions() if q['kind'] != 'usage']
        cls.questions = [q for q in get_questions() if q['kind'] == 'usage']
        cls.links = question_index()[0]

    def test_coverage_by_sense_in_every_course_unit(self):
        self.assertEqual(len(self.old), 1963)
        self.assertEqual(Counter(q['usage_mode'] for q in self.questions),
                         {'family': 25, 'spelling': 362, 'morphology': 432, 'base': 81, 'contrast': 46, 'compound': 91})
        old = {self.links[q['id']]['key'] for q in self.old}
        new = [self.links[q['id']]['key'] for q in self.questions]
        self.assertEqual(len(set(new)), 1037)
        self.assertEqual(old.intersection(new[:243]), {(w, '') for w in (
            'light', 'microscope', 'thermometer', 'bake', 'cloud', 'rain', 'snow', 'sun', 'walk', 'write',
        )})
        self.assertIn(('lock', '锁（名词）'), new)
        self.assertIn(('lock', ''), new)
        written = {q['key'] for q in self.links.values() if q['mode'] in WRITTEN}
        applied = {q['key'] for q in self.links.values() if ability(q['mode']) == '会运用'}
        self.assertEqual(len(written), 1539)
        self.assertEqual(written, applied)
        self.assertEqual(written, old.union(new))
        lessons = defaultdict(set)
        for root in MAPS:
            for unit in map_units(root).values():
                keys = {card['key'] for card in unit['cards']}
                self.assertFalse(keys - written, unit['id'])
                self.assertFalse(keys - applied, unit['id'])
                for card in unit['cards']:
                    lessons[card['key']].add(card['lesson'])
        self.assertEqual((len(lessons), len(lessons.keys() & written)), (1422, 1422))
        self.assertEqual(sum(len(lessons[key]) for key in new[:243]), 283)
        for i, (q, key) in enumerate(zip(self.questions, new)):
            expected = set(lessons[key])
            if i >= 243:
                word, sense = key
                expected.update(link['url'] for link in course_index()[word][sense]['links']
                                if link['mode'] == 'contrast')
            if q['usage_mode'] == 'compound':
                expected.add(compound_url(q['word']))
            self.assertCountEqual([q['url'], *(link['url'] for link in q.get('more_lessons', ()))], expected)
            self.assertEqual(parse_qs(urlsplit(q['url']).query)['root'],
                             ['family' if q['usage_mode'] == 'base' else q['usage_mode']])

    def test_base_completes_roots_and_matches_spelling_by_sense(self):
        bases = [q for q in self.questions if q['usage_mode'] == 'base']
        roots = {unit['cards'][0]['key'] for unit in map_units('family').values()}
        previous = {self.links[q['id']]['key'] for q in self.questions if q['usage_mode'] != 'base'}
        self.assertEqual({self.links[q['id']]['key'] for q in bases}, roots - previous)
        self.assertTrue(all(not q.get('base') for q in bases))
        self.assertEqual(sum(1 + len(q.get('more_lessons', ())) for q in bases), 86)
        pairs = usage_pairs(self.links)
        self.assertEqual(len(pairs), 806)
        self.assertEqual(len({link['key'] for link in pairs.values()}), 804)
        self.assertEqual(pairs['spell-train']['id'], 'usage-spelling-train')
        self.assertEqual(pairs['recall-test']['id'], 'usage-spelling-test')
        self.assertNotEqual(pairs['recall-test']['key'], self.links['usage-family-test']['key'])
        for word in ('feet', 'sang'):
            self.assertEqual(pairs['spell-' + word], pairs['transfer-' + word])
        for qid, link in pairs.items():
            self.assertEqual(self.links[qid]['key'], link['key'])
            self.assertEqual(link['kind'], '语境写词')
        row = next(q for q in self.sources['family']['questions'] if q['word'] == 'careful')
        with self.assertRaises(ImproperlyConfigured):
            build_usage_questions({'base': {**self.sources['base'], 'questions': [row]}}, self.old)

    def test_every_unpaired_spelling_gets_one_sentence(self):
        previous = self.old + self.questions[:243]
        applied = {self.links[q['id']]['key'] for q in previous if ability(answer_mode(q)) == '会运用'}
        missing = defaultdict(set)
        for q in previous:
            key = self.links[q['id']]['key']
            if answer_mode(q) == 'spell' and key not in applied:
                root = parse_qs(urlsplit(q['url']).query)['root'][0]
                missing[root].add(key)
        self.assertEqual({k: len(v) for k, v in missing.items()},
                         {'spelling': 297, 'morphology': 360, 'contrast': 46, 'compound': 91})
        added = self.questions[243:]
        self.assertEqual(len(added), 794)
        for mode, keys in missing.items():
            batch = [q for q in added if q['usage_mode'] == mode]
            self.assertCountEqual([self.links[q['id']]['key'] for q in batch], keys)
        self.assertEqual(sum(1 + len(q.get('more_lessons', ())) for q in added if q['usage_mode'] != 'compound'), 744)

    def test_compound_uses_the_same_picture_and_explains_the_parts_in_a_new_sentence(self):
        originals = {q['word']: q for q in self.old if q.get('recall_mode') == 'image'}
        cards = {card['en']: card for card in get_compounds()}
        questions = [q for q in self.questions if q['usage_mode'] == 'compound']
        self.assertCountEqual([q['word'] for q in questions], originals)
        pairs = usage_pairs(self.links)
        for q in questions:
            original = originals[q['word']]
            for field in ('url', 'image', 'alt'):
                self.assertEqual(q[field], original[field])
            self.assertTrue(q['explanation'].endswith(original['explanation']))
            self.assertNotRegex(q['alt'], '[a-zA-Z]')
            self.assertNotEqual(q['speech'], cards[q['word']]['example']['en'])
            self.assertEqual(pairs[original['id']]['id'], q['id'])
        source = self.sources['compound']
        row = source['questions'][0]
        for edit in [{'ref': 'bad-ref'}, {'scene': 'paper-boats', 'alt': '插图'},
                     {'sentence': cards[row['word']]['example']['en'], 'cue': 'The'}]:
            with self.subTest(edit=edit), self.assertRaises(ImproperlyConfigured):
                build_usage_questions({'compound': {**source, 'questions': [{**row, **edit}]}}, self.old)

    def test_contrast_uses_both_original_cards_only_after_answering(self):
        for q in self.questions:
            if q['usage_mode'] != 'contrast':
                self.assertNotIn('sound_pair', q)
                continue
            self.assertEqual(q['url'], self.links['recall-' + q['word']]['lesson'])
            self.assertEqual(len(q['sound_pair']), 2)
            for card in q['sound_pair']:
                self.assertNotRegex(q['target'], rf"(?i)\b{card['en']}\b")
                self.assertIn(card['en'], visible_words()[q['id']])
                self.assertNotEqual(q['speech'], card['example']['en'])
                self.assertTrue(card['ipa'] and card['zh'] and card['example']['zh'])
        source = self.sources['contrast']
        row = next(q for q in source['questions'] if q['word'] == 'cap')
        for edit in [{'ref': 'contrast-cap-cup'}, {'word': 'cape', 'ref': 'contrast-cap-cape'},
                     {'sentence': 'My cap fell on a cape.', 'cue': 'fell on'}]:
            with self.subTest(edit=edit), self.assertRaises(ImproperlyConfigured):
                build_usage_questions({'contrast': {**source, 'questions': [{**row, **edit}]}}, self.old)

    def test_independent_grading_and_feedback(self):
        for q in self.questions:
            word = q['word']
            with self.subTest(word=word):
                root = 'family' if q['usage_mode'] == 'base' else q['usage_mode']
                self.assertEqual(q['id'], f'usage-{root}-{word}')
                self.assertEqual((q['choices'], answer_mode(q)), ([], 'fill'))
                self.assertNotEqual(word, q.get('base'))
                self.assertNotIn(word, q['target'].lower())
                for field in ('prompt', 'hint'):
                    self.assertNotIn(word, re.sub('[^a-z]', '', q[field].lower()))
                self.assertEqual(q['target'].count('___'), 1)
                self.assertEqual(q['target'].replace('___', word), q['speech'])
                self.assertIn(q['cue'], q['target'])
                self.assertTrue(q['speech'].startswith(q['cue'], q['cue_start']))
                self.assertEqual(mark_answer(q, '  ' + word.upper() + ' '), (word, True))
                self.assertEqual(mark_answer(q, word[:-1]), (word[:-1], False))
                with self.assertRaises(ValueError):
                    mark_answer(q, 'two words')
        by_word = {q['word']: q for q in self.questions}
        self.assertEqual(by_word['careful']['base'], 'care')
        self.assertIn('双写 d', by_word['reddish']['explanation'])
        self.assertIn('carefully', by_word['careful']['explanation'])
        self.assertEqual(len(by_word['predict']['more_lessons']), 2)

    def test_scenes_are_local_and_do_not_name_answers(self):
        folder = settings.BASE_DIR / 'static' / 'words' / 'usage'
        scenes = {q['word']: q for q in self.questions if 'image' in q and q['usage_mode'] != 'compound'}
        self.assertEqual(set(scenes), {'predict', 'bat', 'microscope', 'thermometer'})
        for word, q in scenes.items():
            self.assertNotIn(word, q['alt'].lower())
            self.assertNotIn(word, q['image'].lower())
            image = ElementTree.parse(folder / q['image'].rsplit('/', 1)[1])
            self.assertEqual(image.getroot().get('viewBox'), '0 0 320 240')
            self.assertFalse({node.tag.split('}')[-1] for node in image.iter()} &
                             {'text', 'image', 'script', 'foreignObject'})

    def test_source_rejects_ambiguous_incomplete_or_revealing_questions(self):
        sources = {root: {**data, 'questions': data['questions'][::-1]} for root, data in self.sources.items()}
        self.assertCountEqual(build_usage_questions(sources, self.old), self.questions)
        source = sources['family']
        row = next(q for q in source['questions'] if q['word'] == 'careful')
        for change in ({'questions': []}, {'questions': [None]}, {'schema_version': True},
                       {'questions': [row, row]}, {'unexpected': 'field'}):
            with self.assertRaises(ImproperlyConfigured):
                build_usage_questions({'family': {**source, **change}}, self.old)
        for edit in ({'ref': 'cook'}, {'word': 'care'}, {'sentence': 'Be careful with the glass cups.'},
                     {'sentence': 'A careful child is careful.'}, {'cue': 'careful'}, {'cue': 'read'},
                     {'prompt': '试试careful。'}, {'hint': '用 care + ful。'}, {'reason': 'English only'},
                     {'cue': None}, {'id': 'foo'}, {'scene': 'oven-dial'},
                     {'scene': '../outside', 'alt': '插图'}, {'scene': 'paper-boats', 'alt': '填 careful'}):
            with self.subTest(edit=edit), self.assertRaises(ImproperlyConfigured):
                build_usage_questions({'family': {**source, 'questions': [{**row, **edit}]}}, self.old)
        with self.assertRaises(ImproperlyConfigured):
            build_usage_questions({'family': source}, self.questions)

    def test_mode_links_and_no_script_clue(self):
        for mode, example in [('family', 'predict'), ('spelling', 'lock'), ('morphology', 'microscope'), ('base', 'lock'),
                              ('contrast', 'pear'), ('compound', 'toothbrush')]:
            root = 'family' if mode == 'base' else mode
            qid = f'usage-{root}-{example}'
            page = self.client.get('/words/tree/', {'root': 'practice', 'kind': 'usage', 'mode': mode, 'question': qid})
            self.assertEqual(page.context['sample_question']['id'], qid)
            self.assertEqual(page.context['next_question']['usage_mode'], mode)
            self.assertEqual([item[2] for item in page.context['practice_pickers']['usage']], [1037, 25, 362, 432, 81, 46, 91])
            self.assertContains(page, '<mark>' + page.context['sample_question']['cue'] + '</mark>')
            self.assertContains(page, 'kind=usage&amp;mode=' + mode + '&amp;question=')

    def test_short_round_clues_include_other_questions_and_reading_passages(self):
        clues = usage_clues()
        self.assertIn('carefully', clues['usage-family-careful'])
        self.assertIn('careful', clues['recall-carefully'])
        self.assertIn('light', clues['recall-light'])
        self.assertIn('balloon', clues['usage-morphology-pressure'])
        targets = {q['word'] for q in self.questions}
        for qid, words in visible_words().items():
            self.assertEqual(set(clues.get(qid, [])) & targets, words & targets, qid)
