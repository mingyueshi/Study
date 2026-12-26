"""Merge rows added by a baseline release into a real PostgreSQL database, using a small synthetic package."""
from io import StringIO
import json
from pathlib import Path
import sqlite3
import tempfile
from unittest import skipUnless
from unittest.mock import patch

from django.conf import settings
from django.core.management import CommandError, call_command
from django.db import IntegrityError, connection, connections
from django.test import TestCase

from catalog.models import ContentItem, Module, Placement, Subject
from config import base_data as base
from config import baseline_upgrades as upgrades
from config import wiktionary_upgrade as wiki
from config.base_data import BaselineError, package_rows, read_manifest
from config.baseline_diff import record_upgrade
from config.postgres_upgrade import upgrade_postgres_package
from lexicon.models import (EntryForm, LexiconAudit, LexicalEntry, LexiconSource, Sense,
                            SourceBinding, SourceRecord, SourceRelease)

# Senses are copied before their entries on purpose: the merge relies on deferred foreign keys.
# Registration always reads the two textbook tables, so the package carries them empty.
TABLES = ('catalog_subject', 'catalog_module', 'lexicon_sense', 'lexicon_lexicalentry', 'lexicon_lexiconaudit',
          'catalog_contentitem', 'catalog_placement')
SOURCE_MODELS = (LexiconSource, SourceRelease, SourceBinding, SourceRecord, EntryForm)


def fixture_row(model, pk, **values):
    """One row with every local column filled, in the form the SQLite export stores it."""
    row = {}
    for field in model._meta.local_fields:
        kind = field.get_internal_type()
        if field.primary_key:
            row[field.column] = pk
        elif field.is_relation:
            if field.column not in values:
                if not field.null:
                    raise ValueError(field.column)
                row[field.column] = None
        elif kind == 'BooleanField':
            row[field.column] = 0
        elif kind == 'DateTimeField':
            row[field.column] = '2026-12-26 00:00:00'
        elif kind == 'JSONField':
            row[field.column] = '{"count": 2, "nested": {"b": ["汉字", null]}}'
        elif 'IntegerField' in kind:
            row[field.column] = 0
        else:
            text = f'{field.column}-{pk}'
            row[field.column] = text[:field.max_length] if field.max_length else text
    row.update(values)
    return row


@skipUnless(connection.vendor == 'postgresql', 'Requires real PostgreSQL')
class PostgresUpgradeTests(TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.enterContext(patch.object(base, 'TABLES', TABLES))
        self.old, self.new = self.root / 'old', self.root / 'data/baseline'
        self.history = self.root / 'deploy/baseline_upgrades.json'
        self.history.parent.mkdir()
        self.history.write_text('[]')
        self.create_fixture()
        self.sqlite = sqlite3.connect(self.fixture)
        self.addCleanup(self.sqlite.close)
        # The package names the migrations the test database already has, so its models match its schema.
        self.sqlite.execute('CREATE TABLE django_migrations (app TEXT, name TEXT)')
        self.sqlite.executemany('INSERT INTO django_migrations VALUES (?, ?)', applied_migrations())
        self.insert(Subject, 1)
        self.insert(Module, 1, subject_id=1)
        self.insert(LexicalEntry, 'a' * 32)
        self.insert(Sense, 'b' * 32, entry_id='a' * 32)
        self.start = self.export(self.old)
        # The first package of this fixture is the oldest release the history knows.
        self.enterContext(patch.object(upgrades, 'LEGACY', (self.start,)))
        self.insert(Subject, 2)
        self.insert(Module, 2, subject_id=2)
        self.insert(LexicalEntry, 'c' * 32)
        self.insert(Sense, 'd' * 32, entry_id='c' * 32)
        self.insert(LexiconAudit, 'e' * 32)
        self.end = self.export(self.new)
        record_upgrade(self.old, self.new, self.history)
        self.steps = json.loads(self.history.read_text())
        self.expected = upgrades.data_changes(self.start, self.end, self.steps, directory=self.history.parent)
        self.assertEqual({name: len(keys) for name, keys in self.expected.items()},
                         {'catalog_subject': 1, 'catalog_module': 1, 'lexicon_sense': 1, 'lexicon_lexicalentry': 1,
                          'lexicon_lexiconaudit': 1})
        # The old site received its first release as a whole; these rows are the site's own.
        self.first = upgrade_postgres_package(self.old, self.keys(self.old), apply=True, output=lambda line: None)
        self.site("INSERT INTO catalog_subject (id, code, name, \"order\") VALUES (900, 'site-subject', '站点自有学科', 0)")
        self.site('INSERT INTO catalog_module (id, code, name, "order", subject_id, description, icon, is_active, '
                  "interactive_ready) VALUES (900, 'site-module', '站点自有模块', 0, 900, '', 'book', TRUE, FALSE)")
        self.before = self.counts()

    def create_fixture(self):
        from django.db.backends.sqlite3.base import DatabaseWrapper as SQLite
        self.fixture = self.root / 'fixture.sqlite3'
        wrapper = SQLite({**connections.databases['default'], 'ENGINE': 'django.db.backends.sqlite3',
                          'NAME': str(self.fixture), 'OPTIONS': {}, 'TEST': {}}, alias='fixture')
        # The schema editor wraps its statements in a transaction, so the fixture must be a known connection.
        connections['fixture'] = wrapper
        try:
            with wrapper.schema_editor() as editor:
                for model in (Subject, Module, LexicalEntry, Sense, LexiconAudit, ContentItem, Placement, *SOURCE_MODELS):
                    editor.create_model(model)
        finally:
            wrapper.close()
            del connections['fixture']

    def insert(self, model, pk, **values):
        row = fixture_row(model, pk, **values)
        columns = ','.join(base.quote(name) for name in row)
        self.sqlite.execute(f'INSERT INTO {base.quote(model._meta.db_table)} ({columns}) '
                            f'VALUES ({",".join("?" * len(row))})', list(row.values()))

    def export(self, output):
        self.sqlite.commit()
        return base.export_package(self.fixture, output, replace=True)['digest']

    def keys(self, root):
        return {table['name']: [row[next(i for i, column in enumerate(table['columns']) if column[3])]
                                for row in package_rows(root, table)] for table in read_manifest(root)['tables']}

    def site(self, statement, *params):
        with connection.cursor() as cursor:
            cursor.execute(statement, params)

    def counts(self):
        with connection.cursor() as cursor:
            return {name: cursor.execute(f'SELECT count(*) FROM {base.quote(name)}').fetchone()[0] for name in TABLES}

    def command(self, *apply):
        out = StringIO()
        with patch.object(settings, 'BASE_DIR', self.root), patch.object(upgrades, 'HISTORY', self.history):
            call_command('upgrade_baseline_data', '--from-digest', self.start, *apply, stdout=out)
        return out.getvalue().splitlines()[-1]

    def test_added_rows_merge_once_and_leave_site_rows_and_sequences_consistent(self):
        lines = []
        summary = upgrade_postgres_package(self.new, self.expected, apply=False, output=lines.append)
        self.assertEqual(summary, {'tables': 5, 'inserted': 5, 'present': 0})
        self.assertEqual(self.counts(), self.before)
        # Every figure is about the rows this release adds, listed in package order; older rows are not counted.
        self.assertEqual(lines, [f'{name}：待新增 1 行，已存在 0 行。' for name in TABLES if name in self.expected])
        self.assertEqual(self.command(), '基础数据预检通过，待同步：5 张表，新增 5 行，已存在 0 行。')
        self.assertEqual(self.counts(), self.before)
        written = []
        summary = upgrade_postgres_package(self.new, self.expected, apply=True, output=written.append)
        self.assertEqual(summary, {'tables': 5, 'inserted': 5, 'present': 0})
        self.assertEqual(written, [f'{name}：新增 1 行，已存在 0 行。' for name in TABLES if name in self.expected])
        self.assertEqual({name: self.counts()[name] - self.before[name] for name in TABLES},
                         {**{name: 1 for name in self.expected}, 'catalog_contentitem': 0, 'catalog_placement': 0})
        # Stored rows equal the published rows, JSON, UUID and UTC values included; nothing is left to insert.
        self.assertEqual(upgrade_postgres_package(self.new, self.expected, apply=True, output=lambda line: None),
                         {'tables': 5, 'inserted': 0, 'present': 5})
        self.assertEqual(self.command('--apply'), '基础数据已补齐：5 张表，新增 0 行，已存在 5 行。')
        with connection.cursor() as cursor:
            cursor.execute('SELECT code, name FROM catalog_subject WHERE id = 900')
            self.assertEqual(cursor.fetchone(), ('site-subject', '站点自有学科'))
            cursor.execute('SELECT s.id, e.headword FROM lexicon_sense s JOIN lexicon_lexicalentry e '
                           'ON e.id = s.entry_id WHERE s.id = %s', ('d' * 32,))
            identifier, headword = cursor.fetchone()
            # PostgreSQL hands back UUID objects; the package stores the same value without dashes.
            self.assertEqual((identifier.hex, headword), ('d' * 32, 'headword-' + 'c' * 32))
            cursor.execute('SELECT before::text, after::text FROM lexicon_lexiconaudit WHERE id = %s', ('e' * 32,))
            self.assertEqual(cursor.fetchone(), ('{"count": 2, "nested": {"b": ["汉字", null]}}',) * 2)
            # A later local insert must not reuse an identifier of a merged row or of the site row 900.
            for table in ('catalog_subject', 'catalog_module'):
                sequence = cursor.execute('SELECT pg_get_serial_sequence(%s, %s)', (table, 'id')).fetchone()[0]
                cursor.execute('SELECT last_value FROM {}'.format(
                    '.'.join(connection.ops.quote_name(part) for part in sequence.split('.'))))
                self.assertGreaterEqual(cursor.fetchone()[0], 900)

    def test_occupied_primary_key_is_refused_before_any_write(self):
        self.site("INSERT INTO catalog_subject (id, code, name, \"order\") VALUES (2, 'site-subject-2', '站点占用的编号', 0)")
        before = self.counts()
        for apply in (False, True):
            with self.subTest(apply=apply), self.assertRaisesRegex(BaselineError, '主键已被占用：catalog_subject 2'):
                upgrade_postgres_package(self.new, self.expected, apply=apply, output=lambda line: None)
        with self.assertRaisesRegex(CommandError, '主键已被占用：catalog_subject 2'):
            self.command('--apply')
        self.assertEqual(self.counts(), before)

    def test_site_row_on_a_unique_key_rolls_back_the_whole_merge(self):
        # Module 2 is new in the package and also holds the code of this private row.
        self.site('INSERT INTO catalog_module (id, code, name, "order", subject_id, description, icon, is_active, '
                  "interactive_ready) VALUES (901, 'code-2', '站点私有模块', 0, 900, '', 'book', TRUE, FALSE)")
        before = self.counts()
        lines = []
        with self.assertRaises(IntegrityError):
            upgrade_postgres_package(self.new, self.expected, apply=True, output=lines.append)
        # The rows copied before the collision were rolled back, so nothing may be reported as added.
        self.assertEqual(lines, [])
        with self.assertRaisesRegex(CommandError, '外键或唯一约束上冲突'):
            self.command('--apply')
        self.assertEqual(self.counts(), before)

    def test_wiktionary_checks_local_content_before_switch_and_on_retry(self):
        self.enterContext(patch.object(base, 'TABLES', tuple(m._meta.db_table for m in SOURCE_MODELS)))
        original, corrected = self.root / 'v1', self.root / 'v2'
        self.insert(LexiconSource, wiki.SOURCE_ID, enabled=1, code='english-wiktionary',
                    active_release_id=wiki.PREVIOUS)
        self.insert(SourceBinding, '1' * 32, source_id=wiki.SOURCE_ID, sense_id='b' * 32)
        for release, record, form, path in ((wiki.PREVIOUS, '2' * 32, '3' * 32, original),
                                             (wiki.CORRECTED, '4' * 32, '5' * 32, corrected)):
            self.insert(SourceRelease, release, source_id=wiki.SOURCE_ID, status='ready')
            self.insert(SourceRecord, record, binding_id='1' * 32, release_id=release)
            self.insert(EntryForm, form, record_id=record)
            self.sqlite.execute('UPDATE lexicon_lexiconsource SET active_release_id=?', (release,))
            self.export(path)
        previous = {name: set(keys) for name, keys in self.keys(original).items()}
        expected = {name: set(keys) - previous[name] for name, keys in self.keys(corrected).items()}
        upgrade_postgres_package(original, previous, apply=True, output=lambda _: None)

        def upgrade(apply):
            return upgrade_postgres_package(corrected, expected, previous=previous, apply=apply, output=lambda _: None)

        def active():
            return LexiconSource.objects.get(pk=wiki.SOURCE_ID).active_release_id.hex

        self.assertEqual(upgrade(False)['inserted'], 3)
        self.assertEqual(active(), wiki.PREVIOUS)
        extra = EntryForm.objects.create(record_id='2' * 32, text='local', role='alias')
        for apply in (False, True):
            with self.assertRaisesRegex(BaselineError, '额外来源记录或词形'):
                upgrade(apply)
        self.assertEqual(active(), wiki.PREVIOUS)
        self.assertFalse(SourceRelease.objects.filter(pk=wiki.CORRECTED).exists())
        extra.delete()
        self.assertEqual(upgrade(True)['inserted'], 3)
        self.assertEqual(active(), wiki.CORRECTED)
        self.assertEqual(upgrade(True)['inserted'], 0)
        self.site("UPDATE lexicon_sourcerecord SET definition='local' WHERE id=%s", '2' * 32)
        with self.assertRaisesRegex(BaselineError, 'Wiktionary'):
            upgrade(True)


def applied_migrations():
    with connection.cursor() as cursor:
        return cursor.execute('SELECT app, name FROM django_migrations ORDER BY app, name').fetchall()
