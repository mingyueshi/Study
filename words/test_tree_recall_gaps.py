"""三张掌握地图中的补题覆盖、词形和回课入口。"""
import json
import re
from collections import Counter
from urllib.parse import parse_qs, urlsplit

from django.core.exceptions import ImproperlyConfigured
from django.test import SimpleTestCase

from . import morphology, pedigrees
from .families import load_spelling_root
from .stages import Stages
from .tree_mastery import MAPS, WRITTEN, ability, map_units, word_key
from .tree_practice import answer_mode, get_questions
from .tree_recall_gaps import SOURCE, build_gap_questions, get_gap_questions
from .tree_review import mark_answer
from .tree_skills import SKILLS


def sense(q):
    return word_key(q['word'], parse_qs(urlsplit(q['url']).query)['root'][0])


def visible(q):
    """作答前能看到的两级提示和题面里的全部英文字母。"""
    parts = (q.get(field, '') for field in ('prompt', 'target', 'hint', 'hint2'))
    return re.sub('[^a-z]', '', ''.join(parts).casefold())


class GapRecallTests(SimpleTestCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.data = json.loads(SOURCE.read_text(encoding='utf-8'))
        cls.questions = get_gap_questions()
        cls.everything = get_questions()

    def test_exactly_the_map_senses_that_had_no_other_question(self):
        stages = Stages()
        cards = {card['key'] for root in MAPS for unit in map_units(root).values() for card in unit['cards']}
        graded = {key for key in cards if stages.of(key[0])['stage'] in ('primary', 'junior')}
        self.assertEqual(len(graded), 317)
        # 四年级上下册中另有这 16 个原来无题的词义。文件型题库在空库也应可用。
        textbook = {(word, '') for word in (
            'bang', 'beep', 'blow', 'equator', 'fall', 'hit', 'keep', 'lovely',
            'pick', 'place', 'quite', 'those', 'way', 'will', 'wonderful', 'year',
        )}
        added = {sense(q) for q in self.questions}
        self.assertTrue(textbook <= added - graded)
        extension = added - graded - textbook
        self.assertEqual(Counter(stages.of(key[0])['stage'] for key in extension),
                         {'senior': 5, 'college': 17, 'other': 455})
        self.assertEqual(Counter(parse_qs(urlsplit(q['url']).query)['root'][0]
                                 for q in self.questions if sense(q) in extension),
                         {'spelling': 105, 'morphology': 247, 'family': 125})
        self.assertEqual(Counter(stages.of(key[0])['stage'] for key in added & graded), {'primary': 25, 'junior': 63})
        self.assertEqual(Counter(q['recall_mode'] for q in self.questions), {'definition': 454, 'family': 127})
        family = {sense(q) for q in self.questions if q['recall_mode'] == 'family'}
        self.assertEqual(family - extension, {('skateboarding', ''), ('lovely', '')})
        by_sense = {key: Counter() for key in added}
        for q in self.everything:
            key = sense(q)
            if key in added:
                by_sense[key][q['kind']] += 1
        for key, kinds in by_sense.items():
            # 补题之前这些词义没有任何题；现在只有补的写词题，拼写家族和构词条目另配一道语境写词。
            expected = {'recall': 1} if key in family else {'recall': 1, 'usage': 1}
            self.assertEqual(kinds, expected, key)
        written = {sense(q) for q in self.everything if answer_mode(q) in WRITTEN}
        applied = {sense(q) for q in self.everything if ability(answer_mode(q)) == '会运用'}
        self.assertEqual(written, applied)
        self.assertEqual(len(written), 1539)
        self.assertTrue(added <= cards <= applied)

    def test_rows_follow_the_course_and_do_not_reveal_answers(self):
        groups = {w['en']: group['id'] for group in load_spelling_root()['children'] for w in group['words']}
        entries = {w['id']: w['en'] for category in morphology.load_data()['categories']
                   for family in category['families'] for w in family['words']}
        targets = {entries[row['entry']]: row['entry'] for row in self.data['morphology']}
        families = {node['en']: (tree['id'], node['parent'])
                    for tree in pedigrees.load_data()['trees'] for node in tree['nodes']}
        for q in self.questions:
            en = q['word']
            params = dict(parse_qs(urlsplit(q['url']).query, keep_blank_values=True))
            with self.subTest(word=en):
                self.assertEqual((q['id'], q['kind'], q['answer'], q['choices']), ('recall-' + en, 'recall', en, []))
                self.assertEqual((mark_answer(q, ' ' + en.upper() + ' '), mark_answer(q, en[:-1])), ((en, True), (en[:-1], False)))
                self.assertNotIn(en, visible(q))
                self.assertIn(en, q['explanation'])
                self.assertEqual(answer_mode(q), 'fill' if q['recall_mode'] == 'family' else 'spell')
                self.assertEqual(urlsplit(q['url']).fragment, 'tree-panel')
            if q['recall_mode'] == 'family':
                base, parent = families[en]
                self.assertEqual((params['root'], params['branch'], params['word']),
                                 (['family'], ['family-' + base], [en]))
                path = q['formation'].split(' → ')
                self.assertEqual((q['base'], path[0], path[-2:]), (base, base, [parent, en]))
                for before, after in zip(path, path[1:]):
                    self.assertEqual(families[after], (base, before))
                self.assertEqual(q['target'].replace('___', en), q['speech'])
            elif params['root'] == ['spelling']:
                self.assertEqual((params['branch'], params['word'], q['skill']), ([groups[en]], [en], 'spelling'))
                self.assertTrue(q['prompt'].endswith(f"以 {en[0]} 开头，共 {len(en)} 个字母。"))
            else:
                self.assertEqual(params['root'], ['morphology'])
                self.assertEqual(params['entry'], [targets[en]])
                self.assertIn(q['skill'], SKILLS)

    def test_invalid_rows_are_rejected_and_order_does_not_matter(self):
        self.assertCountEqual(build_gap_questions(self.data), self.questions)
        reordered = {**self.data, 'spelling': self.data['spelling'][::-1], 'morphology': self.data['morphology'][::-1]}
        self.assertCountEqual(build_gap_questions(reordered), self.questions)
        first, *rest = self.data['spelling']
        for edit, message in [({'word': 'ghost'}, '补题拼写词引用无效'),
                              ({'clue': 'no chinese here'}, '补题情境与两级提示'),
                              ({'hint2': first['hint']}, '补题情境与两级提示'),
                              ({'answer': 'x'}, '补题题目字段'),
                              ({'hint': '想想它的意思。', 'hint2': '词尾依次是 ' + '、'.join(first['word'])}, '补题提前给出答案')]:
            with self.subTest(edit=edit), self.assertRaisesMessage(ImproperlyConfigured, message):
                build_gap_questions({**self.data, 'spelling': [{**first, **edit}, *rest]})
        twin = {**first, 'clue': '换一个情境。', 'hint': '换一句提示。', 'hint2': '再换一句提示。'}
        with self.assertRaisesMessage(ImproperlyConfigured, '补题情境重复'):
            build_gap_questions({**self.data, 'spelling': [first, {**rest[0], 'clue': first['clue']}, *rest[1:]]})
        with self.assertRaisesMessage(ImproperlyConfigured, '补题目标重复'):
            build_gap_questions({**self.data, 'spelling': [first, twin, *rest]})
        with self.assertRaisesMessage(ImproperlyConfigured, '独立写词缺少家谱题'):
            build_gap_questions({**self.data, 'family': []})
