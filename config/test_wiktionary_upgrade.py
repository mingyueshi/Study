"""Pin the one internal switch, including its SQLite conflict and retry behavior."""
from copy import deepcopy
from pathlib import Path
import sqlite3
import tempfile
from unittest import TestCase
from unittest.mock import patch

from . import base_data as base, baseline_upgrades as upgrades, wiktionary_upgrade as wiki


class CorrectionHistoryTests(TestCase):
    def test_only_registered_versions_can_switch(self):
        steps = upgrades.load_history()
        correction = next(i for i, step in enumerate(steps) if step['to'] == wiki.CORRECTED_BASELINE)
        previous = wiki.previous_keys(wiki.CORRECTED_BASELINE, steps)
        self.assertEqual(previous[wiki.SOURCE], {wiki.SOURCE_ID})
        self.assertEqual(len(previous['lexicon_sourcerecord']), 17572)
        self.assertNotIn('lexicon_entrymatch', previous)
        self.assertFalse(wiki.previous_keys(wiki.ORIGINAL_BASELINE, steps))
        for change in ('delete', 'reversed'):
            invalid = deepcopy(steps)
            if change == 'delete':
                del invalid[correction]['wiktionary']
            else:
                invalid[correction]['wiktionary'] = {'from': wiki.CORRECTED, 'to': wiki.PREVIOUS}
            with self.assertRaisesRegex(base.BaselineError, 'Wiktionary'):
                upgrades.validate_history(invalid)


class SQLiteCorrectionTests(TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        root = Path(temp.name)
        self.package, self.database = root / 'package', root / 'site.sqlite3'
        required = {wiki.SOURCE: {wiki.SOURCE_ID}, 'lexicon_sourcerecord': {1}}
        self.enterContext(patch.object(base, 'TABLES', tuple(required)))
        self.enterContext(patch.object(wiki, 'previous_keys', return_value=required))
        self.enterContext(patch.object(upgrades, 'load_history', return_value=[]))
        self.db = sqlite3.connect(self.database, isolation_level=None)
        self.addCleanup(self.db.close)
        self.db.executescript("""
            CREATE TABLE django_migrations (app TEXT, name TEXT);
            INSERT INTO django_migrations VALUES ('lexicon', '0001');
            CREATE TABLE lexicon_lexiconsource (
                id INTEGER PRIMARY KEY, code TEXT, enabled INTEGER, public_allowed INTEGER, active_release_id TEXT);
            CREATE TABLE lexicon_sourcerecord (id INTEGER PRIMARY KEY, evidence TEXT);
            INSERT INTO lexicon_sourcerecord VALUES (1, 'original'), (2, 'corrected');
        """)
        self.db.execute("INSERT INTO lexicon_lexiconsource VALUES (?, 'english-wiktionary', 1, 0, ?)",
                        (wiki.SOURCE_ID, wiki.CORRECTED))
        base.export_package(self.database, self.package)
        self.db.execute("UPDATE lexicon_lexiconsource SET active_release_id=?", (wiki.PREVIOUS,))
        self.db.execute("DELETE FROM lexicon_sourcerecord WHERE id=2")

    def upgrade(self):
        return base.restore_package(self.database, self.package, add_only=True)

    def test_switch_once_after_backup(self):
        result = self.upgrade()
        self.assertEqual(result['wiktionary'], wiki.SWITCH)
        with base.open_readonly(result['backup']) as backup:
            self.assertEqual(backup.execute('SELECT active_release_id FROM lexicon_lexiconsource').fetchone(),
                             (wiki.PREVIOUS,))
        self.assertEqual(self.db.execute('SELECT active_release_id, public_allowed FROM lexicon_lexiconsource').fetchone(),
                         (wiki.CORRECTED, 0))
        self.assertEqual(self.db.execute('SELECT * FROM lexicon_sourcerecord').fetchall(),
                         [(1, 'original'), (2, 'corrected')])
        self.assertEqual(self.upgrade()['status'], 'unchanged')

    def test_protect_manual_edit_missing_evidence_and_different_source_policy(self):
        for mutation in ("UPDATE lexicon_sourcerecord SET evidence='edited'",
                         "DELETE FROM lexicon_sourcerecord",
                         "UPDATE lexicon_lexiconsource SET public_allowed=1",
                         "UPDATE lexicon_lexiconsource SET active_release_id='local'"):
            with self.subTest(mutation=mutation):
                self.db.execute(mutation)
                before = base.sha_file(self.database)
                with self.assertRaises(base.BaselineError):
                    self.upgrade()
                self.assertEqual(base.sha_file(self.database), before)
                self.db.execute("INSERT OR REPLACE INTO lexicon_sourcerecord VALUES (1, 'original')")
                self.db.execute("UPDATE lexicon_lexiconsource SET public_allowed=0, active_release_id=?", (wiki.PREVIOUS,))

    def test_pointer_failure_rolls_back_new_evidence(self):
        self.db.executescript("""
            CREATE TRIGGER refuse BEFORE UPDATE ON lexicon_lexiconsource
            BEGIN SELECT RAISE(IGNORE); END;
        """)
        with self.assertRaisesRegex(base.BaselineError, 'Wiktionary'):
            self.upgrade()
        self.assertEqual(self.db.execute('SELECT * FROM lexicon_sourcerecord').fetchall(), [(1, 'original')])
