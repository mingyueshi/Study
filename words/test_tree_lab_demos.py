import json
from collections import Counter
from copy import deepcopy
from urllib.parse import parse_qs, urlsplit

from django.core.exceptions import ImproperlyConfigured
from django.test import SimpleTestCase

from . import tree_lab, tree_lab_demos as demos


class LetterDemoTests(SimpleTestCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.data = json.loads(demos.SOURCE.read_text(encoding='utf-8'))
        cls.groups = demos.load_data()

    def test_groups_and_stable_links(self):
        self.assertEqual(len(self.groups), 30)
        self.assertLessEqual(self.groups.keys(), tree_lab.load_data()[0].keys())
        self.assertEqual(Counter(g['kind_name'] for g in self.groups.values()),
                         {'规则构词': 8, '拼写调整': 12, '特殊变化': 10})
        reordered = deepcopy(self.data)
        reordered['groups'].reverse()
        self.assertEqual({k: v['url'] for k, v in demos.validate(reordered).items()},
                         {k: v['url'] for k, v in self.groups.items()})
        for base, group in self.groups.items():
            url = urlsplit(group['url'])
            self.assertEqual(parse_qs(url.query), {'root': ['lab'], 'base': [base], 'demo': [base]})
            self.assertEqual(url.fragment, 'lab-demo')
            for f in group['frames']:
                link = parse_qs(urlsplit(f['url']).query)
                self.assertEqual(link, {'root': ['family'], 'branch': ['family-' + base], 'word': [f['node']['en']]})

    def test_every_frame_rebuilds_word_and_aligns_unchanged_letters(self):
        modes = set()
        for base, group in self.groups.items():
            for f in group['frames']:
                with self.subTest(base=base, word=f['node']['en']):
                    self.assertEqual(''.join(x['letter'] for x in f['before']), f['node']['parent'])
                    self.assertEqual(''.join(x['letter'] for x in f['after']), f['node']['en'])
                    modes.update(x['mode'] for x in f['before'] + f['after'])
                    for cell in f['after']:
                        if cell['origin'] is not None:
                            parent = f['before'][cell['origin']]
                            self.assertEqual((parent['mode'], parent['letter']), ('keep', cell['letter']))
        self.assertEqual(modes, {'keep', 'swap', 'add', 'drop'})
        replay = self.groups['play']['frames'][1]
        self.assertEqual([c['origin'] for c in replay['after']], [None, None, 0, 1, 2, 3])
        led = self.groups['lead']['frames'][1]
        self.assertEqual([c['origin'] for c in led['after']], [0, 1, 3])

    def test_irregular_forms_and_spelling_adjustments(self):
        for base, targets in {
            'know': ['knew', 'known'], 'decide': ['decision'], 'beauty': ['beautiful', 'beautifully'],
            'succeed': ['success', 'successful'], 'strong': ['strength', 'strengthen'],
            'communicate': ['communication', 'miscommunication'], 'lead': ['led'],
            'imagine': ['imagination', 'imaginative'],
        }.items():
            self.assertEqual([f['node']['en'] for f in self.groups[base]['frames']], [base, *targets])
        know = self.groups['know']['frames']
        self.assertEqual([f['node']['parent'] for f in know], ['', 'know', 'know'])
        self.assertIn('过去式', know[1]['note'])
        self.assertIn('过去分词', know[2]['note'])
        beauty = self.groups['beauty']['frames']
        self.assertEqual([f['kind'] for f in beauty], ['base', 'spelling', 'regular'])

    def test_reject_unrelated_words_ambiguous_edits_and_wrong_step_order(self):
        for change in [
            lambda g: g.update(base='none'),
            lambda g: g.update(question=''),
            lambda g: g['steps'].reverse(),
            lambda g: g['steps'].append(g['steps'][0]),
            lambda g: g['steps'][0].update(word='happiness'),
            lambda g: g['steps'][0].update(kind='regular'),
            lambda g: g['steps'][0].update(kind='other'),
            lambda g: g['steps'][0].update(note=''),
            lambda g: g['steps'][0].update(parts=['beauty', ['', 'ful']]),
            lambda g: g['steps'][0].update(parts=['beaut', ['y', 'y']]),
            lambda g: g['steps'][0].update(parts=[['beauty', 'beautiful']]),
            lambda g: g['steps'][0].update(parts=['beaut', ['y', 1]]),
        ]:
            data = deepcopy(self.data)
            group = next(g for g in data['groups'] if g['base'] == 'beauty')
            change(group)
            with self.assertRaises(ImproperlyConfigured):
                demos.validate(data)

    def test_plain_page_tells_the_whole_story_and_preserves_combination(self):
        page = self.client.get(self.groups['know']['url'])
        self.assertContains(page, 'data-demo-link="', count=30)
        self.assertContains(page, 'data-lab-demo="know"')
        self.assertContains(page, 'data-demo-before>', count=2)
        for word in ('know', 'knew', 'known'):
            self.assertContains(page, f'data-demo-frame="{word}"')
        self.assertContains(page, 'data-demo-controls hidden')
        self.assertEqual(page.context['lab_word']['en'], 'know')
        combined = self.client.get('/words/tree/?root=lab&base=strong&change=strengthen&demo=strong')
        self.assertEqual(combined.context['lab_word']['en'], 'strengthen')
        self.assertContains(combined, 'data-lab-demo="strong"')
        for params in ('base=know&demo=none', 'base=know&demo=lead', 'base=unknownbase&demo=happy'):
            page = self.client.get('/words/tree/?root=lab&' + params)
            self.assertNotContains(page, 'data-lab-demo="')
