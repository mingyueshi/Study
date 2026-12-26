import json
import re
from collections import Counter
from copy import deepcopy
from urllib.parse import parse_qs, urlsplit

from django.core.exceptions import ImproperlyConfigured
from django.contrib.staticfiles import finders
from django.test import SimpleTestCase

from . import pedigrees
from .tree_reading import SOURCE, TOPICS, build_reading, get_passages, get_reading_questions


class TreeReadingTests(SimpleTestCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.source = json.loads(SOURCE.read_text(encoding='utf-8'))
        cls.stories = get_passages()
        cls.questions = get_reading_questions()

    def test_six_topics_three_gaps_and_stable_ids(self):
        self.assertEqual(len(self.stories), 30)
        self.assertEqual(Counter(s['topic'] for s in self.stories.values()), dict.fromkeys(TOPICS, 5))
        self.assertEqual(Counter(q['passage'] for q in self.questions), dict.fromkeys(self.stories, 3))
        self.assertEqual(len({q['id'] for q in self.questions}), 90)
        self.assertEqual([line['question'] for s in self.stories.values() for line in s['lines'] if line['question']],
                         [q['id'] for q in self.questions])
        self.assertEqual([q['word'] for q in self.questions if q['passage'] == 'strong'],
                         ['stronger', 'strength', 'strengthen'])
        reordered = deepcopy(self.source)
        reordered['passages'].reverse()
        stories, questions = build_reading(reordered)
        self.assertEqual(stories, self.stories)
        self.assertEqual({q['id']: q for q in questions}, {q['id']: q for q in self.questions})

    def test_bilingual_lines_match_masked_sentences_and_source_words(self):
        trees = pedigrees.load_data()['trees']
        families = {t['id']: [node['en'] for node in t['nodes']] for t in trees}
        examples = {node['example']['en'].lower() for t in trees for node in t['nodes']}
        questions = {q['id']: q for q in self.questions}
        for base, story in self.stories.items():
            with self.subTest(base=base):
                self.assertTrue(finders.find(f'words/readings/{base}.svg'))
                for line in story['lines']:
                    self.assertRegex(line['zh'], '[一-鿿]')
                    if not line['question']:
                        continue
                    q = questions[line['question']]
                    word = q['word']
                    self.assertEqual(q['kind'], 'reading')
                    self.assertEqual(q['id'], 'reading-' + word)
                    self.assertEqual(q['choices'], [])
                    self.assertEqual(q['answer'], word)
                    self.assertEqual((q['passage'], q['base']), (base, base))
                    self.assertEqual(q['relatives'], families[base])
                    self.assertIn(word, q['relatives'])
                    self.assertEqual(q['target'].count('___'), 1)
                    self.assertEqual(q['target'].replace('___', word), line['en'])
                    self.assertEqual(q['speech'], line['en'])
                    self.assertNotIn(q['speech'].lower(), examples)
                    self.assertRegex(q['explanation'], rf'(?<![a-z]){word}(?![a-z])')
                    self.assertNotRegex(q['prompt'] + ' ' + q['hint'], re.compile(rf'(?<![a-z]){word}(?![a-z])', re.I))
                    self.assertEqual(parse_qs(urlsplit(q['url']).query),
                                     {'root': ['family'], 'branch': ['family-' + base], 'word': [word]})

    def test_reject_foreign_words_broken_lines_and_early_answers(self):
        for edit in (
            lambda story, gap: story.update(topic='未编排'),
            lambda story, gap: story.update(base='other'),
            lambda story, gap: story['lines'].remove(gap),
            lambda story, gap: gap.update(word='stronger'),
            lambda story, gap: gap.update(en='The title was wrong.'),
            lambda story, gap: gap.update(en='The writer and the writer sat down.'),
            lambda story, gap: gap.update(zh='missing'),
            lambda story, gap: gap.update(skill='unknown'),
            lambda story, gap: gap.update(gloss='writer'),
            lambda story, gap: gap.update(hint='试一试writer这个词。'),
            lambda story, gap: gap.update(reason='直接给出下一题的答案 handwriting。'),
            lambda story, gap: story.update(title='The Writer'),
            lambda story, gap: story['lines'][0].update(en='The writer took the bus.'),
            lambda story, gap: story['lines'][0].update(zh='试试这个词rewrite。'),
        ):
            data = deepcopy(self.source)
            story = next(s for s in data['passages'] if s['base'] == 'write')
            gap = next(line for line in story['lines'] if line.get('word') == 'writer')
            edit(story, gap)
            with self.subTest(edit=edit), self.assertRaises(ImproperlyConfigured):
                build_reading(data)
