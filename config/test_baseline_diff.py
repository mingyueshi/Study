"""针对小型隔离基础包验证导出规则，不访问本机教材库。"""
from io import StringIO
import json
from pathlib import Path
import sqlite3
import tempfile
from types import SimpleNamespace
from unittest import TestCase
from unittest.mock import patch

from catalog.management.commands.export_base_data import Command
from config import base_data as base
from config.baseline_diff import UnsupportedUpgrade, compare_packages


class BaselineDiffTests(TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.old = self.root / 'old'
        self.new = self.root / 'new'
        self.db = self.root / 'fixture.sqlite3'
        self.tables = ('catalog_contentitem', 'catalog_module', 'catalog_placement',
                       'catalog_textbookbook', 'catalog_unit')
        self.enterContext(patch.object(base, 'TABLES', self.tables))
        self.conn = sqlite3.connect(self.db)
        self.addCleanup(self.conn.close)
        self.conn.executescript("""
            CREATE TABLE django_migrations (app TEXT, name TEXT);
            INSERT INTO django_migrations VALUES ('catalog', '0001');
            CREATE TABLE catalog_module (id INTEGER PRIMARY KEY, code TEXT);
            INSERT INTO catalog_module VALUES (3, 'english');
            CREATE TABLE catalog_textbookbook (id INTEGER PRIMARY KEY, module_id INTEGER, code TEXT);
            INSERT INTO catalog_textbookbook VALUES (3, 3, 'primary-english-first');
            CREATE TABLE catalog_unit (id INTEGER PRIMARY KEY, textbook_book_id INTEGER, code TEXT);
            INSERT INTO catalog_unit VALUES (26, 3, '4a-u6'), (25, 3, '4a-u5');
            CREATE TABLE catalog_contentitem (id TEXT PRIMARY KEY, module_id INTEGER, kind TEXT, status TEXT,
                import_locked INTEGER, title TEXT, source_key TEXT, source_payload TEXT, sections TEXT,
                updated_at TEXT);
            CREATE TABLE catalog_placement (id INTEGER PRIMARY KEY, unit_id INTEGER, item_id TEXT, "order" INTEGER);
        """)
        self.card(1, 'straight', '旧提示')
        self.start = self.export(self.old)

    def card(self, index, word, memo, **extra):
        key = '4a-u6:' + word
        uid = f'{index:032x}'
        raw = dict(en=word, key=key, unitId='4a-u6', memo=memo, **extra)
        sections = [{'type': 'text', 'title': '记忆提示', 'text': memo}]
        self.conn.execute("INSERT OR REPLACE INTO catalog_contentitem VALUES (?,3,'word','published',0,?,?,?,?,NULL)",
                          (uid, word, 'primary:english:4a-u6:' + key, json.dumps(raw), json.dumps(sections)))
        self.conn.execute("INSERT OR REPLACE INTO catalog_placement VALUES (?,26,?,?)", (index, uid, index))

    def export(self, output, **options):
        self.conn.commit()
        return base.export_package(self.db, output, replace=True, **options)['digest']

    def test_add_and_correct_with_migration(self):
        self.assertIsNone(compare_packages(self.old, self.old))
        self.conn.execute("INSERT INTO django_migrations VALUES ('learning', '0002')")
        self.card(1, 'straight', '新提示')
        self.conn.execute("UPDATE catalog_contentitem SET updated_at='2026-12-16 00:00:00'")
        self.card(2, 'right', '向右', tag='review')
        end = self.export(self.new)
        self.assertEqual(compare_packages(self.old, self.new), {
            'from': self.start, 'to': end, 'add': [f'{2:032x}'], 'memo': {f'{1:032x}': '旧提示'}})

    def test_migration_only_and_failed_publication(self):
        self.conn.execute("INSERT INTO django_migrations VALUES ('learning', '0002')")
        end = self.export(self.new)
        self.assertEqual(compare_packages(self.old, self.new),
                         {'from': self.start, 'to': end, 'add': [], 'memo': {}})
        with self.assertRaises(UnsupportedUpgrade):
            compare_packages(self.new, self.old)

        def unavailable(*args):
            raise OSError('unavailable')

        with self.assertRaisesRegex(OSError, 'unavailable'):
            self.export(self.old, after_replace=unavailable)
        self.assertEqual(base.verify_package(self.old)['digest'], self.start)

    def test_reject_unrelated_changes_and_malformed_cards(self):
        self.card(2, 'right', '向右', tag='review')
        self.conn.commit()
        for sql in [
            "DELETE FROM catalog_contentitem WHERE title='straight'",
            "UPDATE catalog_contentitem SET updated_at='2026-12-16 00:00:00' WHERE title='straight'",
            "UPDATE catalog_module SET code='other'",
            'ALTER TABLE catalog_unit ADD COLUMN test TEXT',
            'UPDATE catalog_placement SET unit_id=25 WHERE id=2',
            'UPDATE catalog_placement SET "order"=1 WHERE id=2',
            'UPDATE catalog_placement SET "order"=4 WHERE id=1',
            'DELETE FROM catalog_placement WHERE id=2',
            'INSERT INTO catalog_placement SELECT 3,26,item_id,3 FROM catalog_placement WHERE id=2',
            "UPDATE catalog_contentitem SET import_locked=1 WHERE title='right'",
            "UPDATE catalog_contentitem SET source_payload=json_remove(source_payload,'$.tag') WHERE title='right'",
            "UPDATE catalog_contentitem SET source_payload=json_set(source_payload,'$.memo','改') WHERE title='straight'",
            "UPDATE catalog_contentitem SET sections=json_insert(sections,'$[#]',json_extract(sections,'$[0]'))",
            """UPDATE catalog_contentitem
               SET source_payload=json_set(source_payload,'$.memo','改','$.zh','改义'),
                   sections=json_set(sections,'$[0].text','改') WHERE title='straight'""",
        ]:
            with self.subTest(sql=sql):
                other = self.root / 'modified.sqlite3'
                with sqlite3.connect(other) as replica:
                    self.conn.backup(replica)
                    replica.execute(sql)
                base.export_package(other, self.new, replace=True)
                with self.assertRaises(UnsupportedUpgrade):
                    compare_packages(self.old, self.new)

    def test_corrupt_input_is_not_a_valid_upgrade(self):
        self.card(2, 'right', '向右', tag='review')
        self.export(self.new)
        (self.old / 'catalog_contentitem-0001.jsonl.gz').write_bytes(b'bad')
        with self.assertRaises(base.BaselineError):
            compare_packages(self.old, self.new)

    def test_only_official_replace_appends_history_and_unsupported_export_still_works(self):
        target = self.root / 'data/baseline'
        history = self.root / 'deploy/baseline_upgrades.json'
        history.parent.mkdir()
        history.write_text('[]')
        fixture = SimpleNamespace(BASE_DIR=self.root, DATABASES={'default': {
            'ENGINE': 'django.db.backends.sqlite3', 'NAME': self.db}})
        self.enterContext(patch('catalog.management.commands.export_base_data.settings', fixture))
        self.enterContext(patch('config.baseline_upgrades.LEGACY', (self.start,)))
        warning = StringIO()
        command = Command(stdout=StringIO(), stderr=warning)
        self.export(target)
        self.card(2, 'right', '向右', tag='review')
        self.conn.commit()
        command.handle(output=self.old, replace=True)
        self.assertEqual(history.read_text(), '[]')
        command.handle(output=target, replace=True)
        command.handle(output=target, replace=True)
        first = base.verify_package(target)['digest']
        self.card(1, 'straight', '新提示')
        self.conn.commit()
        command.handle(output=target, replace=True)
        second = base.verify_package(target)['digest']
        expected = [
            {'from': self.start, 'to': first, 'add': [f'{2:032x}'], 'memo': {}},
            {'from': first, 'to': second, 'add': [], 'memo': {f'{1:032x}': '旧提示'}},
        ]
        self.assertEqual(json.loads(history.read_text()), expected)
        self.assertFalse(warning.getvalue())
        self.conn.execute("DELETE FROM catalog_placement")
        self.conn.commit()
        command.handle(output=target, replace=True)
        self.assertIn('删除或修改了原有编排', warning.getvalue())
        self.assertNotEqual(base.verify_package(target)['digest'], second)
        self.assertEqual(json.loads(history.read_text()), expected)
