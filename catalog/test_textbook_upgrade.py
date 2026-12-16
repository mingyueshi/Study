from copy import deepcopy
from io import StringIO
from unittest.mock import patch
from uuid import uuid4

from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.management import call_command, CommandError
from django.test import TestCase

from config.baseline_upgrades import load_history, STUDY_RECORDS_BASELINE
from learning.models import Progress
from .management.commands.upgrade_textbook_baseline import synchronize, targets
from .models import ContentItem, Module, Placement, Textbook, TextbookBook, Unit


class TextbookUpgradeTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command('seed_platform', stdout=StringIO())
        english = Module.objects.get(code='english')
        textbook = Textbook.objects.get(code='fltrp-english-4a-2026')
        step = load_history()[0]
        changes = targets(settings.BASE_DIR / 'data/baseline', STUDY_RECORDS_BASELINE)
        cls.entries = [t for t in changes if t.card.pk.hex in [*step['add'], *step['memo']]]
        for entry in cls.entries:
            entry.card.module_id = english.pk
            entry.book['textbook_id'] = textbook.pk
        original, = [t for t in cls.entries if not t.added]
        book = TextbookBook.objects.create(
            pk=original.book['id'], code=original.book['code'], name='四上英语', module=english,
            textbook=textbook, is_published=True)
        cls.unit = Unit.objects.create(pk=original.unit['id'], textbook_book=book, code='4a-u6', title='Unit 6')
        cls.straight = deepcopy(original.card)
        cls.straight.source_payload['local'] = '保留'
        cls.old_memo = step['memo'][cls.straight.pk.hex]
        cls.straight.source_payload['memo'] = cls.old_memo
        next(s for s in cls.straight.sections if s.get('title') == '记忆提示')['text'] = cls.old_memo
        cls.straight.save(force_insert=True)
        Placement.objects.create(unit=cls.unit, item=cls.straight, order=original.order)
        cls.progress = Progress.objects.create(user=get_user_model().objects.create_user('learner'),
                                               item=cls.straight, status='mastered', revision=7,
                                               bookmarked=True, note='学习笔记')

    def test_preflight_apply_and_retry(self):
        self.assertEqual(synchronize(self.entries, False), [5, 5, 1])
        self.assertEqual(ContentItem.objects.count(), 1)
        self.straight.refresh_from_db()
        self.assertEqual(self.straight.source_payload['memo'], self.old_memo)
        self.assertEqual(synchronize(self.entries, True), [5, 5, 1])
        self.assertEqual(synchronize(self.entries, True), [0, 0, 0])
        self.assertEqual(list(self.unit.placements.values_list('item__title', flat=True)),
                         ['straight', 'right', 'sports centre', 'girl', 'walk', 'aunt'])
        self.straight.refresh_from_db()
        self.assertIn('/eɪ/', self.straight.source_payload['memo'])
        self.assertEqual(self.straight.source_payload['local'], '保留')
        self.progress.refresh_from_db()
        self.assertEqual((self.progress.item_id, self.progress.status, self.progress.revision,
                          self.progress.bookmarked, self.progress.note),
                         (self.straight.pk, 'mastered', 7, True, '学习笔记'))

    def test_existing_identical_card_only_needs_placement(self):
        card = deepcopy(self.entries[-1].card)
        card.save(force_insert=True)
        self.assertEqual(synchronize(self.entries, True), [4, 5, 1])
        self.assertEqual(card.placements.get().unit, self.unit)

    def test_protected_and_custom_hints_block_before_writes(self):
        row = ContentItem.objects.filter(pk=self.straight.pk)
        row.update(import_locked=True)
        with self.assertRaisesRegex(CommandError, '受人工保护'):
            synchronize(self.entries, False)
        row.update(import_locked=False, source_payload={**self.straight.source_payload, 'memo': '手写'})
        with self.assertRaisesRegex(CommandError, '提示不一致'):
            synchronize(self.entries, True)
        sections = deepcopy(self.straight.sections)
        next(s for s in sections if s.get('title') == '记忆提示')['text'] = '手写'
        row.update(sections=sections)
        with self.assertRaisesRegex(CommandError, '已经人工修改'):
            synchronize(self.entries, True)
        self.assertEqual(ContentItem.objects.count(), 1)

    def test_source_or_position_conflict(self):
        target = self.entries[-1]
        other = deepcopy(target.card)
        other.pk = uuid4()
        other.save(force_insert=True)
        with self.assertRaisesRegex(CommandError, '来源键已被占用'):
            synchronize(self.entries, False)
        ContentItem.objects.filter(pk=other.pk).update(source_key=None, title='private')
        Placement.objects.create(unit=self.unit, item=other, order=target.order)
        with self.assertRaisesRegex(CommandError, '排序位置被占用'):
            synchronize(self.entries, True)
        self.assertEqual(ContentItem.objects.count(), 2)

    def test_unpublished_book_blocks_upgrade(self):
        TextbookBook.objects.filter(pk=self.unit.textbook_book_id).update(is_published=False)
        with self.assertRaisesRegex(CommandError, '教材册'):
            synchronize(self.entries, False)

    def test_interrupted_placement_rolls_back_all_cards(self):
        with patch.object(Placement.objects, 'create', side_effect=RuntimeError('interrupted')):
            with self.assertRaisesRegex(RuntimeError, 'interrupted'):
                synchronize(self.entries, True)
        self.assertEqual(ContentItem.objects.count(), 1)
        self.assertEqual(synchronize(self.entries, False), [5, 5, 1])
