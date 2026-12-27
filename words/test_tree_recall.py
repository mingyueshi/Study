import json
import re
from collections import Counter
from urllib.parse import parse_qs, urlsplit
from uuid import uuid4

from django.contrib.auth import get_user_model
from django.core.exceptions import ImproperlyConfigured
from django.test import SimpleTestCase, TestCase
from django.urls import reverse
from django.utils.html import json_script

from .compounds import get_compounds
from .models import TreeReviewAttempt
from .tree import QuestionEncoder
from .tree_growth import question_index
from .tree_mastery import WRITTEN, ability, map_units, word_key
from .tree_recall import SOURCE, build_audio_questions, get_audio_questions
from .tree_review import by_id, mark_answer


class RecallTests(SimpleTestCase):
    def test_every_previously_unwritten_sense_gets_exactly_one_writing_task(self):
        links = {qid: link for qid, link in question_index()[0].items() if not qid.startswith('usage-')}
        old = [link for qid, link in links.items() if not qid.startswith('recall-')]
        selected = {q['key'] for q in old if ability(q['mode']) == '会辨认'}
        written = {q['key'] for q in old if q['mode'] in WRITTEN}
        self.assertEqual((len(old), len(selected), len(written), len(selected & written)), (935, 446, 278, 78))
        added = [link for qid, link in links.items() if qid.startswith('recall-')]
        original = {q['key'] for q in old}
        self.assertEqual(len(original - selected - written), 79)
        self.assertCountEqual([q['key'] for q in added], original - written)
        self.assertEqual(sum(q['key'] in selected for q in added), 368)
        self.assertEqual(Counter(q['mode'] for q in added), {'spell': 252, 'fill': 195})
        covered = {q['key'] for q in links.values() if q['mode'] in WRITTEN}
        self.assertEqual(len(covered), 725)
        self.assertEqual(original, covered)
        self.assertTrue(selected <= covered)
        units = map_units('family')
        self.assertEqual(len(units), 100)
        for unit in units.values():
            self.assertGreaterEqual(len({w['key'] for w in unit['cards']} & covered), 3, unit['id'])
        morphology = map_units('morphology')
        self.assertEqual(len(morphology), 105)
        for unit in morphology.values():
            self.assertTrue({w['key'] for w in unit['cards']} & covered, unit['id'])
        compounds = {word_key(w['en'], 'compound') for w in get_compounds()}
        self.assertEqual(len(compounds), 100)
        self.assertTrue(compounds <= covered)

    def test_dictation_masks_one_target_and_preserves_original_lesson(self):
        questions = get_audio_questions()
        self.assertEqual(sum(q['skill'] == 'homophone' for q in questions), 13)
        roots = Counter()
        for q in questions:
            word = q['word']
            with self.subTest(word=word):
                params = parse_qs(urlsplit(q['url']).query)
                roots.update(params['root'])
                self.assertEqual(params['word'], [word])
                self.assertEqual((q['id'], q['recall_mode'], q['choices']), ('recall-' + word, 'audio', []))
                self.assertEqual(q['target'].count('___'), 1)
                self.assertEqual(q['target'].replace('___', word), q['speech'])
                self.assertNotIn(word, re.sub('[^a-z]', '', q['hint'].lower()))
                self.assertIn(word, q['explanation'])
                self.assertEqual(mark_answer(q, ' ' + word.upper() + ' '), (word, True))
        self.assertEqual(roots, {'spelling': 9, 'contrast': 49})

    def test_dictation_rejects_ambiguous_invalid_or_revealing_content(self):
        data = json.loads(SOURCE.read_text(encoding='utf-8'))
        rows = data['questions']
        self.assertCountEqual(build_audio_questions({**data, 'questions': rows[::-1]}), get_audio_questions())
        for changes in ({'questions': []}, {'questions': [None]}, {'questions': rows + rows[:1]},
                        {'schema_version': True}, {'notes': {'nonexistent': '错误的辨析'}}):
            with self.assertRaises(ImproperlyConfigured):
                build_audio_questions({**data, **changes})
        row = next(q for q in rows if q['word'] == 'meat')
        for edit in ({'branch': 'spelling-eat'}, {'word': 'see'}, {'hint': '对照 meet 想一想。'},
                     {'hint': '把 m 和 eat 拼起来。'}, {'prompt': '填 meat。'},
                     {'sentence': 'Try some meat and more meat.'}, {'sentence': 'The chef cooks.'}):
            with self.subTest(edit=edit), self.assertRaises(ImproperlyConfigured):
                build_audio_questions({**data, 'questions': [{**row, **edit}], 'notes': {}})

    def test_question_script_round_trips_without_closing_the_script(self):
        data = ['汉字 & </script><script>']
        html = str(json_script(data, 'tree-question-data', encoder=QuestionEncoder))
        self.assertIn('汉字', html)
        self.assertEqual(html.count('</script>'), 1)
        self.assertEqual(json.loads(html.split('>', 1)[1].removesuffix('</script>')), data)

    def test_filter_deep_links_and_static_next_stay_in_the_selected_mode(self):
        url = reverse('words-tree')
        for mode, word in [('audio', 'won'), ('image', 'toothbrush'), ('definition', 'microscope'),
                           ('family', 'carefully'), ('unknown', 'pool')]:
            with self.subTest(mode=mode):
                page = self.client.get(url, {'root': 'practice', 'kind': 'recall', 'mode': mode,
                                             'question': 'recall-' + word})
                context = page.context
                self.assertEqual(context['sample_question']['word'], word)
                self.assertEqual([row[2] for row in context['practice_pickers']['recall']], [447, 58, 91, 103, 195])
                if mode != 'unknown':
                    self.assertEqual(context['next_question']['recall_mode'], mode)
                self.assertEqual(context['practice_mode'], 'all' if mode == 'unknown' else mode)


class RecallAttemptTests(TestCase):
    def test_independent_recognition_spelling_and_use(self):
        child = get_user_model().objects.create_user('recall-learner')
        self.client.force_login(child)

        def submit(qid, answer=None, hinted=False):
            data = {'owner': f'user-{child.pk}', 'event_id': uuid4().hex, 'question_id': qid,
                    'hinted': hinted, 'answer': answer or by_id()[qid]['answer'], 'daily_size': 0}
            return self.client.post(reverse('words-tree-attempt'), data, content_type='application/json')

        def report():
            return self.client.get(reverse('words-tree-growth')).context['mastery']

        self.assertEqual(submit('form-carefully').json()['outcome'], 'solo')
        self.assertEqual(report()['pending'][0]['link']['id'], 'recall-carefully')
        self.assertEqual(submit('recall-carefully', 'careful').json()['outcome'], 'miss')
        self.assertEqual(submit('recall-carefully', hinted=True).json()['outcome'], 'help')
        self.assertEqual(report()['words']['carefully', '']['badges'], ['会辨认'])
        self.assertEqual(submit('recall-toothbrush', 'tooth brush').status_code, 400)
        for word in ('won', 'toothbrush', 'microscope', 'carefully'):
            self.assertEqual(submit('recall-' + word, word.upper()).json()['outcome'], 'solo')
        result = report()
        self.assertEqual(result['gaps'], [])
        self.assertEqual(result['words']['carefully', '']['badges'], ['会辨认', '会拼写', '会运用'])
        for word in ('won', 'toothbrush', 'microscope'):
            self.assertEqual(result['words'][word, '']['badges'], ['会拼写'])
        self.client.force_login(get_user_model().objects.create_user('recall-other'))
        self.assertFalse(report()['words'])
        self.assertEqual(TreeReviewAttempt.objects.count(), 7)
