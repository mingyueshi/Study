import json

from django.test import SimpleTestCase

from .scene_materials import SCENES, SOURCE, STAGES, add_scene_materials


def material(code):
    return json.loads((SOURCE / f'{code}.json').read_text(encoding='utf-8'))


class SceneMaterialsTests(SimpleTestCase):
    def test_materials_match_scenes_and_use_independent_ids(self):
        self.assertEqual({p.stem for p in SOURCE.glob('u-*.json')}, SCENES)
        state = {'scenarios': [{'code': code, 'id': str(index)} for index, code in enumerate(SCENES)], 'words': []}
        add_scene_materials(state)
        cards = state['extensions']
        self.assertEqual(len(cards), sum(len(material(code)[stage]) for code in SCENES for stage in STAGES))
        self.assertEqual({card['stage'] for card in cards}, set(STAGES))
        self.assertEqual(len({card['id'] for card in cards}), len(cards))
        for card in cards:
            self.assertNotIn('target_id', card)
            self.assertNotIn('learned', card)
            self.assertEqual(len(card['phrases']), 2)

    def test_each_stage_has_at_least_six_words_and_only_expanded_scenes_go_beyond(self):
        # 居家生活和校园学习的八个场景补了常见词。
        expanded = {'u-home', 'u-bathroom', 'u-clothes', 'u-housework',
                    'u-classroom', 'u-schoolbag', 'u-school', 'u-subjects'}
        for code in SCENES:
            self.assertEqual(len(material(code)['senior']), 6, code)
            for stage in ('junior', 'college'):
                size = len(material(code)[stage])
                self.assertGreaterEqual(size, 6, f'{code} {stage}')
                self.assertLessEqual(size, 18, f'{code} {stage}')
                self.assertEqual(size > 6, code in expanded, f'{code} {stage}')

    def test_original_pairs_require_the_selected_target_version_and_scene(self):
        target, version = json.loads((SOURCE / 'targets.json').read_text(encoding='utf-8'))['classroom']
        word = {'scenario': '7', 'en': 'classroom', 'target_id': target, 'chinese_version_id': version, 'zh': '教室'}
        state = {
            'scenarios': [{'code': 'u-classroom', 'id': '7'}, {'code': 'u-school', 'id': '8'},
                          {'code': 'another', 'id': '9'}],
            'words': [word, dict(word, scenario='8'), dict(word, scenario='9'), dict(word, zh=''),
                      dict(word, target_id='another'), dict(word, chinese_version_id='another')],
        }
        add_scene_materials(state)
        self.assertEqual(len(word['phrases']), 2)
        for other in state['words'][1:]:
            self.assertNotIn('phrases', other)
        self.assertNotIn('9', {card['scenario'] for card in state['extensions']})
