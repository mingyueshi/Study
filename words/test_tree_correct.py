import json
from copy import deepcopy
from urllib.parse import parse_qs, urlsplit

from django.core.exceptions import ImproperlyConfigured
from django.test import SimpleTestCase

from . import pedigrees, tree_lab
from .tree_correct import SOURCE, build_correct_questions, get_correct_questions
from .tree_skills import SKILLS


class CorrectWordTests(SimpleTestCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.data = json.loads(SOURCE.read_text(encoding='utf-8'))
        cls.questions = get_correct_questions()

    def test_stable_ids_and_known_spelling_examples(self):
        self.assertEqual(len(self.questions), 60)
        index = {q['id']: q for q in self.questions}
        reordered = deepcopy(self.data)
        reordered['questions'].reverse()
        self.assertEqual({q['id']: q for q in build_correct_questions(reordered)}, index)
        for typo, word, marks in (
            ('happyness', 'happiness', [4]),
            ('runing', 'running', [2, 3]),
            ('writeing', 'writing', [4]),
            ('knowed', 'knew', [2, 4, 5]),
            ('imhappy', 'unhappy', [0, 1]),
            ('beautifuly', 'beautifully', [8, 9]),
            ('inventer', 'inventor', [6]),
            ('successfull', 'successful', [9, 10]),
        ):
            with self.subTest(word=word):
                q = index['correct-' + word]
                self.assertEqual((q['typo'], q['answer'], q['marks']), (typo, word, marks))

    def test_every_edit_speech_and_lesson(self):
        labs = tree_lab.load_data()[0]
        targets = {n['en']: t['id'] for t in pedigrees.load_data()['trees'] for n in t['nodes']}
        direct = 0
        for q in self.questions:
            word, typo = q['word'], q['typo']
            base = targets[word]
            lab = labs[base]
            with self.subTest(word=word):
                self.assertEqual(q['kind'], 'correct')
                self.assertEqual(q['id'], 'correct-' + word)
                self.assertEqual(q['answer'], word)
                self.assertEqual(q['choices'], [])
                self.assertIn(q['skill'], SKILLS)
                self.assertNotIn(typo, targets)
                self.assertEqual(len(set(q['reasons'])), 3)
                for item in [*q['reasons'], q['hint'], q['prompt']]:
                    self.assertNotIn(word, item.lower())
                self.assertEqual(q['target'].count('___'), 1)
                self.assertEqual(q['target'].replace('___', word), q['speech'])
                self.assertNotIn(typo, q['speech'].lower().strip('.').split())
                self.assertTrue(set(q['marks']) < set(range(len(typo))))
                for i, expected in enumerate((typo, word)):
                    self.assertEqual(''.join(p if isinstance(p, str) else p[i] for p in q['parts']), expected)
                self.assertEqual(parse_qs(urlsplit(q['url']).query),
                                 {'root': ['family'], 'branch': ['family-' + base], 'word': [word]})
                route = next(k for k, path in lab['paths'].items() if path[-1][1]['en'] == word)
                self.assertEqual(q['lab_url'], tree_lab.lab_url(base, route))
                for (prefix, suffix), correction in lab['errors'].items():
                    if prefix + base + suffix == typo:
                        self.assertEqual((route, q['explanation']), correction)
                        direct += 1
        self.assertEqual(direct, 55)

    def test_reject_malformed_edits_answers_and_explanations(self):
        for edit in (
            lambda rows: rows.append(rows[0]),
            lambda rows: rows[0].update(word='zzz'),
            lambda rows: rows[0].update(typo='happy'),
            lambda rows: rows[0].update(typo='happ1ness'),
            lambda rows: rows[0].update(typo='happyness', parts=[['happyness', 'happiness']]),
            lambda rows: rows[0].update(parts=['happ', ['y', 'u'], 'ness']),
            lambda rows: rows[0].update(skill='invalid'),
            lambda rows: rows[0].update(hint='改为happiness。'),
            lambda rows: rows[0].update(sentence='My happiness is happyness.'),
            lambda rows: rows[0].update(sentence='We all have a new puppy.'),
            lambda rows: rows[0].update(reasons=['去掉一个字母', '去掉一个字母', '换一个字母']),
            lambda rows: rows[0].update(reasons=['这里写 happiness。', '加一个字母', '换一个字母']),
            lambda rows: rows[0].pop('spelling'),
            lambda rows: rows[4].update(spelling='改成 unhappy。'),
            lambda rows: rows[4].update(typo='imhappyness', parts=[['im', 'un'], 'happy', ['ness', '']]),
        ):
            data = deepcopy(self.data)
            edit(data['questions'])
            with self.subTest(question=data['questions'][0]['word'], edit=edit), self.assertRaises(ImproperlyConfigured):
                build_correct_questions(data)
