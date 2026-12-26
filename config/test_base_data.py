"""Small SQLite fixtures covering restore identity and destructive-operation guards."""

import contextlib
import io
import json
import os
from pathlib import Path
import sqlite3
import subprocess
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch
from uuid import uuid4

import bootstrap
from config import base_data as base


@contextlib.contextmanager
def isolated_bootstrap(root, database, *options):
    python = root / ".venv" / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
    python.parent.mkdir(parents=True, exist_ok=True)
    python.touch()
    with (
        patch.object(bootstrap, "__file__", str(root / "bootstrap.py")),
        patch.dict(os.environ, PRIMARY_SQLITE_PATH=str(database), PRIMARY_PRODUCTION="0"),
        patch("sys.argv", ["bootstrap.py", "--skip-install", *options]),
        contextlib.redirect_stdout(io.StringIO()),
    ):
        yield


class PackageTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        self.source = self.root / "source.sqlite3"
        self.package = self.root / "baseline"
        self.tables = patch.object(base, "TABLES", ("catalog_grade",))
        self.tables.start()
        self.addCleanup(self.tables.stop)
        self.make_database(self.source, [(1, "primary-4"), (2, "primary-5")])
        base.export_package(self.source, self.package)

    def make_database(self, path, grades):
        with sqlite3.connect(path) as db:
            db.executescript(
                """
                CREATE TABLE django_migrations (app TEXT, name TEXT);
                INSERT INTO django_migrations VALUES ('catalog', '0001');
                CREATE TABLE catalog_grade (id INTEGER PRIMARY KEY AUTOINCREMENT, code TEXT NOT NULL);
                CREATE TABLE accounts_user (id INTEGER PRIMARY KEY, grade_id INTEGER REFERENCES catalog_grade(id), name TEXT);
                CREATE TABLE learning_progress (id INTEGER PRIMARY KEY, grade_id INTEGER REFERENCES catalog_grade(id));
                CREATE TABLE django_session (key TEXT, value TEXT);
                INSERT INTO django_session VALUES ('session', 'preserve');
            """
            )
            db.executemany("INSERT INTO catalog_grade VALUES (?,?)", grades)

    def test_deterministic_export_preserves_source_and_allows_valid_replace(self):
        before = base.sha_file(self.source)
        other = self.root / "second"
        base.export_package(self.source, other)
        self.assertEqual(before, base.sha_file(self.source))
        expected = {p.name: p.read_bytes() for p in self.package.iterdir()}
        self.assertEqual(expected, {p.name: p.read_bytes() for p in other.iterdir()})
        self.assertEqual(next(self.package.glob("*.gz")).read_bytes()[4:8], b"\0" * 4)
        base.export_package(self.source, self.package, replace=True)
        self.assertEqual(
            expected, {p.name: p.read_bytes() for p in self.package.iterdir()}
        )

    def test_replace_rejects_ordinary_directory_symlink_and_extra_files(self):
        ordinary = self.root / "project"
        ordinary.mkdir()
        keep = ordinary / "keep.txt"
        keep.write_text("user data")
        with self.assertRaises((base.BaselineError, OSError)):
            base.export_package(self.source, ordinary, replace=True)
        self.assertEqual(keep.read_text(), "user data")
        alias = self.root / "alias"
        alias.symlink_to(self.package, target_is_directory=True)
        with self.assertRaises(base.BaselineError):
            base.export_package(self.source, alias, replace=True)
        extra = self.package / "local-note.txt"
        extra.write_text("keep")
        with self.assertRaises(base.BaselineError):
            base.export_package(self.source, self.package, replace=True)
        self.assertEqual(extra.read_text(), "keep")

    def test_empty_restore_repeat_and_missing_only_with_personal_records(self):
        target = self.root / "target.sqlite3"
        self.make_database(target, [])
        self.assertEqual(
            base.restore_package(target, self.package)["status"], "completed_missing"
        )
        with sqlite3.connect(target) as db:
            db.execute("INSERT INTO accounts_user VALUES (1,1,'learner')")
            db.execute("INSERT INTO learning_progress VALUES (1,1)")
        before = base.sha_file(target)
        self.assertEqual(
            base.restore_package(target, self.package)["status"], "unchanged"
        )
        self.assertEqual(before, base.sha_file(target))
        with sqlite3.connect(target) as db:
            db.execute("DELETE FROM catalog_grade WHERE id=2")
        result = base.restore_package(
            target, self.package, refresh=True, backup_dir=self.root / "backups"
        )
        self.assertEqual(result["status"], "completed_missing")
        self.assertTrue(Path(result["backup"]).is_file())
        with sqlite3.connect(target) as db:
            self.assertEqual(
                db.execute("SELECT * FROM accounts_user").fetchall(),
                [(1, 1, "learner")],
            )
            self.assertEqual(
                db.execute("SELECT * FROM learning_progress").fetchall(), [(1, 1)]
            )
            self.assertEqual(
                db.execute("SELECT * FROM django_session").fetchall(),
                [("session", "preserve")],
            )

    def test_default_refuses_and_explicit_replace_maps_account_grade(self):
        target = self.root / "old.sqlite3"
        self.make_database(target, [(3, "primary-4"), (4, "primary-5")])
        with sqlite3.connect(target) as db:
            db.execute("INSERT INTO accounts_user VALUES (1,3,'administrator')")
        before = base.sha_file(target)
        with self.assertRaisesRegex(base.BaselineError, "--refresh-data"):
            base.restore_package(target, self.package)
        self.assertEqual(before, base.sha_file(target))
        with patch.object(base, "replacement_blockers", return_value=[]):
            result = base.restore_package(
                target, self.package, refresh=True, backup_dir=self.root / "backups"
            )
        self.assertEqual(result["status"], "refreshed")
        with sqlite3.connect(target) as db:
            self.assertEqual(
                db.execute("SELECT * FROM accounts_user").fetchone(),
                (1, 1, "administrator"),
            )
            self.assertFalse(db.execute("PRAGMA foreign_key_check").fetchall())

    def test_add_only_uses_the_selected_database_and_backs_up_once(self):
        from catalog.management.commands import restore_base_data

        default = self.root / "db.sqlite3"
        target = self.root / "independent copy.sqlite3"
        self.make_database(default, [(1, "primary-4")])
        self.make_database(target, [(1, "primary-4")])
        original = base.sha_file(default)
        with sqlite3.connect(target) as db:
            db.execute("INSERT INTO learning_progress VALUES (1,1)")
            db.execute("UPDATE sqlite_sequence SET seq=10 WHERE name='catalog_grade'")
        results = []

        def run(command, *, env, **kwargs):
            args = command[1:]
            self.assertEqual(Path(env["PRIMARY_SQLITE_PATH"]), target.resolve())
            if args == ["manage.py", "restore_base_data", "--add-only"]:
                # Execute the actual parser, command and SQLite transaction against the small package.
                settings = SimpleNamespace(
                    BASE_DIR=self.root,
                    REFERENCE_ARCHIVE_ROOT=self.root / "unused",
                    DATABASES={"default": {
                        "ENGINE": "django.db.backends.sqlite3", "NAME": env["PRIMARY_SQLITE_PATH"],
                    }},
                )
                output = io.StringIO()
                with patch.object(restore_base_data, "settings", settings):
                    cmd = restore_base_data.Command(stdout=output)
                    parser = cmd.create_parser(*args[:2])
                    cmd.handle(**vars(parser.parse_args([*args[2:], "--input", str(self.package)])))
                results.append(json.loads(output.getvalue()))
            else:
                self.assertIn(args, [["scripts/check_nova_wheel.py"], ["manage.py", "migrate", "--check"]])
            return subprocess.CompletedProcess(command, 0)

        with isolated_bootstrap(self.root, target, "--add-only"), patch.object(
            bootstrap.subprocess, "run", side_effect=run
        ):
            bootstrap.main()
            after = base.sha_file(target)
            bootstrap.main()
        self.assertEqual([r["status"] for r in results], ["completed_missing", "unchanged"])
        self.assertEqual(base.sha_file(default), original)
        self.assertEqual(base.sha_file(target), after)
        backups = list((self.root / ".backups/base-data").glob("*.sqlite3"))
        self.assertEqual(backups, [Path(results[0]["backup"])])
        with sqlite3.connect(backups[0]) as db:
            self.assertEqual(db.execute("SELECT * FROM catalog_grade").fetchall(), [(1, "primary-4")])
        with sqlite3.connect(target) as db:
            self.assertEqual(db.execute("SELECT count(*) FROM catalog_grade").fetchone(), (2,))
            self.assertEqual(db.execute("SELECT * FROM learning_progress").fetchall(), [(1, 1)])
            self.assertEqual(db.execute("SELECT seq FROM sqlite_sequence WHERE name='catalog_grade'").fetchone(), (10,))

    def test_add_only_never_replaces_an_editorial_decision_or_audit(self):
        target = self.root / "edited.sqlite3"
        self.make_database(target, [(1, "primary-4")])
        for path in (self.source, target):
            with sqlite3.connect(path) as db:
                db.executescript("""
                    CREATE TABLE lexicon_entrymatch (id INTEGER PRIMARY KEY, status TEXT, note TEXT);
                    INSERT INTO lexicon_entrymatch VALUES (1, 'pending', '');
                    CREATE TABLE lexicon_lexiconaudit (id INTEGER PRIMARY KEY, actor_id INTEGER, action TEXT);
                """)
        with sqlite3.connect(target) as db:
            db.execute("UPDATE lexicon_entrymatch SET status='distinct', note='人工判定'")
            db.execute("INSERT INTO lexicon_lexiconaudit VALUES (1, 7, 'distinct_entries')")
        before = base.sha_file(target)
        with patch.object(base, "TABLES", ("catalog_grade", "lexicon_entrymatch", "lexicon_lexiconaudit")):
            package = self.root / "matches"
            base.export_package(self.source, package)
            with self.assertRaisesRegex(base.BaselineError, "保留原库"):
                base.restore_package(target, package, add_only=True)
        self.assertEqual(before, base.sha_file(target))
        self.assertFalse((self.root / ".backups").exists())

    def test_add_only_cannot_create_or_migrate_a_database(self):
        missing = self.root / "missing" / "db.sqlite3"
        with isolated_bootstrap(self.root, missing, "--add-only"), contextlib.redirect_stderr(io.StringIO()):
            with self.assertRaises(SystemExit):
                bootstrap.main()
        self.assertFalse(missing.parent.exists())
        target = self.root / "older.sqlite3"
        self.make_database(target, [(1, "primary-4")])
        with sqlite3.connect(target) as db:
            db.execute("DELETE FROM django_migrations")
        before = base.sha_file(target)
        with isolated_bootstrap(self.root, target, "--add-only"), patch.object(
            bootstrap.subprocess, "run", side_effect=[None, subprocess.CalledProcessError(1, "migrate --check")]
        ) as run:
            with self.assertRaisesRegex(SystemExit, "待应用迁移"):
                bootstrap.main()
            self.assertEqual(run.call_args.args[0][1:], ["manage.py", "migrate", "--check"])
        with self.assertRaisesRegex(base.BaselineError, "迁移状态"):
            base.restore_package(target, self.package, add_only=True)
        self.assertEqual(before, base.sha_file(target))
        self.assertFalse((self.root / ".backups").exists())

    def test_corruption_rejects_before_target_creation(self):
        part = next(self.package.glob("*.gz"))
        part.write_bytes(part.read_bytes() + b"corrupt")
        target = self.root / "never-created.sqlite3"
        with self.assertRaises(base.BaselineError):
            base.restore_package(target, self.package, refresh=True)
        self.assertFalse(target.exists())


class InitialSelectionTests(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        self.addCleanup(self.db.close)
        (
            self.content,
            self.sense,
            self.pron,
            self.evidence,
            self.binding,
            self.source,
        ) = [uuid4().hex for _ in range(6)]
        self.editorial = {
            "sense_revision": 0,
            "definition": "",
            "pronunciation_revision": 0,
            "pronunciation": "",
        }
        self.db.executescript(
            """
            CREATE TABLE catalog_contentitem (id TEXT, source_key TEXT);
            CREATE TABLE lexicon_sense (id TEXT, revision INTEGER, editorial_definition TEXT);
            CREATE TABLE lexicon_pronunciation (id TEXT, revision INTEGER, editorial_value TEXT);
            CREATE TABLE lexicon_lexiconsource (id TEXT, code TEXT);
            CREATE TABLE lexicon_sourcebinding (id TEXT, source_id TEXT, external_key TEXT, sense_id TEXT, pronunciation_id TEXT);
            CREATE TABLE lexicon_sourcerecord (id TEXT, binding_id TEXT, headword TEXT, lexical_hash TEXT);
            CREATE TABLE lexicon_contentlinkselection (id INTEGER, link_id INTEGER);
            CREATE TABLE lexicon_contententrylink (id INTEGER, content_id TEXT, slot TEXT, sense_id TEXT, pronunciation_id TEXT,
                evidence_id TEXT, editorial_snapshot TEXT, selected_headword TEXT, selection_revision INTEGER,
                chinese_version_id TEXT, presentation_revision INTEGER, method TEXT, review_note TEXT);
        """
        )
        self.db.execute(
            "INSERT INTO catalog_contentitem VALUES (?,?)",
            (self.content, "primary:test"),
        )
        self.db.execute("INSERT INTO lexicon_sense VALUES (?,0,'')", (self.sense,))
        self.db.execute(
            "INSERT INTO lexicon_pronunciation VALUES (?,0,'')", (self.pron,)
        )
        self.db.execute(
            "INSERT INTO lexicon_lexiconsource VALUES (?,?)",
            (self.source, "primary-english"),
        )
        self.db.execute(
            "INSERT INTO lexicon_sourcebinding VALUES (?,?,?,?,?)",
            (self.binding, self.source, "primary:test", self.sense, self.pron),
        )
        self.db.execute(
            "INSERT INTO lexicon_sourcerecord VALUES (?,?,?,?)",
            (self.evidence, self.binding, "test", "hash"),
        )
        self.db.execute(
            "INSERT INTO lexicon_contententrylink VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)",
            (
                1,
                self.content,
                "main",
                self.sense,
                self.pron,
                self.evidence,
                json.dumps(self.editorial),
                "test",
                1,
                None,
                0,
                "inherited",
                "沿用现有教学词卡的释义与读音；不代表权威词典审校。",
            ),
        )
        self.db.execute("INSERT INTO lexicon_contentlinkselection VALUES (1,1)")
        self.selection = {
            "sense_id": str(base.UUID(self.sense)),
            "pronunciation_id": str(base.UUID(self.pron)),
            "evidence_id": str(base.UUID(self.evidence)),
            "editorial_snapshot": self.editorial,
            "headword": "test",
            "chinese_version_id": None,
            "presentation_revision": 0,
        }
        self.history = {
            "revision": 1,
            "reason": "首次明确选择／继承教学关联",
            "link_id": 1,
            "selection": json.dumps(self.selection),
        }
        self.equivalent = {
            ("primary:test", "main", "primary-english", "primary:test", "hash")
        }

    def allowed(self):
        return base.initial_inherited_selection(self.db, self.history, self.equivalent)

    def test_initial_code_and_migration_records(self):
        self.assertTrue(self.allowed())
        self.history["reason"] = "继承旧关联：冻结迁移时选择，不逆推历史学习版本"
        self.assertTrue(self.allowed())

    def test_changed_history_and_snapshot_are_blocked(self):
        for field, value in [("reason", "人工确认"), ("revision", 2)]:
            old = self.history[field]
            self.history[field] = value
            self.assertFalse(self.allowed())
            self.history[field] = old
        for field, value in [
            ("presentation_revision", 1),
            ("chinese_version_id", str(uuid4())),
            ("sense_id", str(uuid4())),
            ("headword", "other"),
        ]:
            self.history["selection"] = json.dumps(
                dict(self.selection, **{field: value})
            )
            self.assertFalse(self.allowed())
        self.history["selection"] = json.dumps(self.selection)
        self.db.execute("INSERT INTO lexicon_contentlinkselection VALUES (2,1)")
        self.assertFalse(self.allowed())

    def test_changed_link_provenance_and_editorial_are_blocked(self):
        cases = [
            ("lexicon_contententrylink", "slot", "extra"),
            ("lexicon_contententrylink", "selection_revision", 2),
            ("lexicon_contententrylink", "chinese_version_id", uuid4().hex),
            ("lexicon_contententrylink", "presentation_revision", 1),
            ("lexicon_contententrylink", "sense_id", uuid4().hex),
            ("lexicon_contententrylink", "method", "manual"),
            ("lexicon_contententrylink", "review_note", "changed"),
            ("lexicon_lexiconsource", "code", "other"),
            ("lexicon_sourcebinding", "external_key", "other"),
            ("lexicon_sourcerecord", "lexical_hash", "other"),
            ("lexicon_sense", "editorial_definition", "changed"),
        ]
        for table, field, value in cases:
            with self.subTest(table=table, field=field):
                self.db.execute("SAVEPOINT change")
                self.db.execute(f"UPDATE {table} SET {field}=?", (value,))
                self.assertFalse(self.allowed())
                self.db.execute("ROLLBACK TO change")
                self.db.execute("RELEASE change")


class BootstrapProtectionTests(unittest.TestCase):
    def test_pending_migration_and_personal_records_refuse_before_backup_or_migrate(
        self,
    ):
        with tempfile.TemporaryDirectory() as directory:
            database = Path(directory) / "personal.sqlite3"
            with sqlite3.connect(database) as db:
                db.executescript(
                    "CREATE TABLE learning_progress (id INTEGER); INSERT INTO learning_progress VALUES (1);"
                )
            before = base.sha_file(database)
            calls = []

            def run(command, **kwargs):
                calls.append(command)
                return subprocess.CompletedProcess(
                    command, 1 if "--check" in command else 0
                )

            with patch(
                "sys.argv",
                [
                    "bootstrap.py",
                    "--skip-install",
                    "--refresh-data",
                    "--database",
                    str(database),
                ],
            ), patch.object(bootstrap.subprocess, "run", side_effect=run), patch.object(
                base, "backup_database"
            ) as backup, contextlib.redirect_stdout(
                io.StringIO()
            ):
                with self.assertRaisesRegex(SystemExit, "原库未改动"):
                    bootstrap.main()
                backup.assert_not_called()
            self.assertEqual(before, base.sha_file(database))
            self.assertFalse(
                any("migrate" in call and "--noinput" in call for call in calls)
            )

    def test_repair_backs_up_before_importing_a_missing_batch_and_skips_all_writes_on_retry(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            database = root / "current.sqlite3"
            batches = root / "questionbank/data/questions"
            batches.mkdir(parents=True)
            for batch in ("first.json", "last.json"):
                (batches / batch).write_text("{}")
            with sqlite3.connect(database) as db:
                db.executescript("""
                    CREATE TABLE questionbank_importreceipt (batch TEXT PRIMARY KEY);
                    INSERT INTO questionbank_importreceipt VALUES ('first.json');
                """)
            commands = []

            def run(command, **kwargs):
                commands.append(tuple(command[1:]))
                if "import_questions" in command:
                    batch = Path(command[command.index("--input") + 1]).name
                    with sqlite3.connect(database) as db:
                        exists = db.execute("SELECT 1 FROM questionbank_importreceipt WHERE batch=?", (batch,)).fetchone()
                        if "--verify-only" in command:
                            return subprocess.CompletedProcess(command, int(not exists))
                        self.assertEqual(len(list((root / ".backups/base-data").glob("*.sqlite3"))), 1)
                        if not exists:
                            db.execute("INSERT INTO questionbank_importreceipt VALUES (?)", (batch,))
                return subprocess.CompletedProcess(command, 0)

            with isolated_bootstrap(root, database, "--refresh-data"), patch.object(
                bootstrap.subprocess, "run", side_effect=run
            ):
                bootstrap.main()
                self.assertTrue(any("--backup-already" in command for command in commands))
                commands.clear()
                before = base.sha_file(database)
                bootstrap.main()
            self.assertIn(("manage.py", "migrate", "--check"), commands)
            self.assertIn(("manage.py", "restore_base_data", "--verify-only"), commands)
            self.assertEqual(sum("import_questions" in c and "--verify-only" in c for c in commands), 2)
            self.assertFalse(any("--noinput" in c or "--refresh-data" in c or
                                 ("import_questions" in c and "--verify-only" not in c) for c in commands))
            self.assertEqual(before, base.sha_file(database))
            backup, = (root / ".backups/base-data").glob("*.sqlite3")
            for path, count in ((backup, 1), (database, 2)):
                with sqlite3.connect(path) as db:
                    self.assertEqual(db.execute("SELECT count(*) FROM questionbank_importreceipt").fetchone(), (count,))


if __name__ == "__main__":
    unittest.main()
