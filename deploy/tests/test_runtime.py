from contextlib import nullcontext
import io
import json
import os
from pathlib import Path
import shutil
import sys
import tarfile
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch
from uuid import uuid4

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import runtime


class PublishedBaselineTests(unittest.TestCase):
    def test_published_manifest_has_an_explicit_upgrade_policy(self):
        self.assertIn(runtime.digest(), runtime.BASELINE_UPGRADE_SOURCES,
                      '基础包没有可验证的升级记录，请检查正式导出结果和 deploy/baseline_upgrades.json。')
        self.assertEqual(runtime.digest(), runtime.UPGRADES[-1]['to'])

    def test_only_forward_changes_since_the_deployed_release_are_combined(self):
        from config.base_data import BaselineError
        from config.baseline_upgrades import validate_history
        first = runtime.UPGRADES[0]
        self.assertEqual((first['from'], first['to']), (runtime.STUDY_RECORDS_BASELINE, runtime.ENGLISH_UNIT6_BASELINE))
        self.assertEqual((len(first['add']), len(first['memo'])), (5, 1))
        pk = first['add'][0]
        second = {'from': first['to'], 'to': 'a' * 64, 'add': [], 'memo': {pk: '旧提示'}}
        steps = [first, second]
        validate_history(steps)
        added, hints = runtime.textbook_changes(runtime.INITIAL_BASELINE, second['to'], steps)
        self.assertEqual(added, set(first['add']))
        self.assertEqual(set(hints), {pk, *first['memo']})
        self.assertEqual(runtime.textbook_changes(first['to'], second['to'], steps), (set(), {pk: {'旧提示'}}))
        for invalid in ([second], [first, first], [first, dict(second, to=first['from'])],
                        [first, dict(second, add=[pk], memo={})]):
            with self.assertRaises(BaselineError):
                validate_history(invalid)


class RuntimeTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        root = Path(self.temp.name)
        self.data, self.backups = root / 'data', root / 'backups'
        self.current = self.data / 'current'
        self.current.mkdir(parents=True)
        for name, value in [('DATA', self.data), ('CURRENT', self.current), ('BACKUPS', self.backups)]:
            self.mock(runtime, name, new=value)
        self.mock(runtime, 'digest', return_value='baseline-v1')
        self.manage = self.mock(runtime, 'manage')
        self.databases = {'live': {'identity': 'installation-1', 'note': '学习记录', 'revision': 7}}
        self.mock(runtime.pg, 'validate_config')
        self.mock(runtime.pg, 'maintenance_lock', side_effect=nullcontext)
        self.mock(runtime.pg, 'get_identity', side_effect=lambda name=None: self.databases[name or 'live'].get('identity'))
        self.mock(runtime.pg, 'is_empty', side_effect=lambda name=None: not self.databases[name or 'live'])
        self.mock(runtime.pg, 'create_stage', side_effect=self.create_stage)
        self.mock(runtime.pg, 'drop_stage', side_effect=lambda name: self.databases.pop(name, None))
        self.mock(runtime.pg, 'swap_database', side_effect=self.swap_database)
        self.mock(runtime.pg, 'dump', side_effect=lambda path: path.write_text(json.dumps(self.databases['live'])))
        self.mock(runtime.pg, 'restore_dump', side_effect=lambda path, name: self.databases.__setitem__(name, json.loads(path.read_text())))
        self.mock(runtime.pg, 'client')
        runtime.write_state(self.current, ready=True, identity='installation-1')
        (self.current / 'reference-assets').mkdir()
        (self.current / 'reference-assets/source.txt').write_text('固定来源')

    def mock(self, target, name, **kwargs):
        patcher = patch.object(target, name, **kwargs)
        self.addCleanup(patcher.stop)
        return patcher.start()

    def create_stage(self):
        name = runtime.pg.STAGE_PREFIX + uuid4().hex
        self.databases[name] = {}
        return name

    def swap_database(self, staged, previous):
        self.databases[previous] = self.databases.pop('live')
        self.databases['live'] = self.databases.pop(staged)

    def backup(self):
        runtime.backup()
        return next(self.backups.glob('*.tar.gz'))

    def use_legacy_baseline(self, previous_digest=runtime.ENGLISH_WORD_MARKS_BASELINE,
                            image_digest=runtime.HERITAGE_ANSWERS_BASELINE):
        state = {**runtime.read_state(), 'baseline_digest': previous_digest}
        runtime.save_state(self.current, state)
        self.mock(runtime, 'digest', return_value=image_digest)
        return state, image_digest

    def test_shortcuts_refuse_fresh_or_unfinished_installations(self):
        runtime.write_state(self.current, ready=False)
        with self.assertRaisesRegex(RuntimeError, '未完成'):
            runtime.check_existing()
        shutil.rmtree(self.current)
        with self.assertRaisesRegex(RuntimeError, '首次'):
            runtime.check_existing()
        self.manage.assert_not_called()

    def test_pending_migration_blocks_quick_update_without_changing_state(self):
        before = (self.current / 'deployment.json').read_bytes()
        def command(*args, **kwargs):
            if args[0] == 'check_deployment_database':
                raise RuntimeError('待执行迁移')
        self.manage.side_effect = command
        with self.assertRaisesRegex(RuntimeError, '待执行迁移'):
            runtime.check_existing()
        self.assertEqual((self.current / 'deployment.json').read_bytes(), before)

    def test_full_update_checks_migration_dependencies_even_without_a_package_change(self):
        before = runtime.read_state()
        self.manage.side_effect = RuntimeError('迁移依赖不完整')
        with self.assertRaisesRegex(RuntimeError, '迁移依赖不完整'):
            runtime.preflight(allow_baseline_upgrade=True)
        self.manage.assert_called_once_with('check_deployment_database', '--allow-pending')
        self.assertEqual(runtime.read_state(), before)

    def test_preview_and_index_never_backup_or_import(self):
        backup = self.mock(runtime, 'backup')
        for action, command in [('rewards-preview', ('import_rewards', '--dry-run')),
                                ('index-rebuild', ('build_feihualing_index',))]:
            self.manage.reset_mock()
            runtime.maintenance(action)
            self.assertEqual(self.manage.call_args.args, command)
            self.assertFalse(any(call.args[0] in ('migrate', 'seed_platform', 'import_questions')
                                 for call in self.manage.call_args_list))
        backup.assert_not_called()

    def test_data_maintenance_does_not_write_if_backup_fails(self):
        self.mock(runtime, 'backup', side_effect=OSError('backup disk full'))
        with self.assertRaisesRegex(OSError, 'disk full'):
            runtime.maintenance('rewards-import')
        self.assertFalse(any(call.args[0] == 'import_rewards' for call in self.manage.call_args_list))
        self.assertTrue(runtime.read_state()['ready'])

    def test_rewards_import_only_imports_requested_catalog_after_backup(self):
        events = []
        self.mock(runtime, 'backup', side_effect=lambda: events.append('backup'))
        self.manage.side_effect = lambda *args, **kwargs: events.append(args[0])
        runtime.maintenance('rewards-import')
        self.assertEqual(events, ['check', 'check_deployment_database', 'backup', 'import_rewards'])
        self.assertEqual(self.databases['live']['revision'], 7)

    def test_migration_failure_keeps_readiness_false_and_can_be_retried(self):
        def command(*args, **kwargs):
            if args[0] == 'migrate':
                raise RuntimeError('migration failed')
        self.manage.side_effect = command
        with self.assertRaisesRegex(RuntimeError, 'migration failed'):
            runtime.migrate_only()
        self.assertFalse(runtime.read_state()['ready'])
        self.manage.side_effect = None
        self.manage.reset_mock()
        runtime.migrate_only()
        self.assertTrue(runtime.read_state()['ready'])
        self.assertFalse(any(call.args[0] in ('seed_platform', 'import_questions', 'build_feihualing_index', 'restore_postgres_baseline')
                             for call in self.manage.call_args_list))

    def test_snapshot_restore_preserves_records_assets_and_cleans_staging(self):
        archive = self.backup()
        self.assertEqual(archive.stat().st_mode & 0o777, 0o600)
        self.databases['live']['note'] = '恢复前修改'
        runtime.restore(archive.name)
        self.assertEqual(self.databases['live']['note'], '学习记录')
        self.assertEqual(self.databases['live']['revision'], 7)
        self.assertEqual(set(self.databases), {'live'})
        self.assertEqual((self.current / 'reference-assets/source.txt').read_text(), '固定来源')
        self.assertTrue(runtime.read_state()['ready'])

    def test_deployment_retention_cleans_legacy_once_and_protects_manual_and_imported_backups(self):
        manual = self.backup()
        imported = self.backups / 'primary-import.tar.gz'
        with patch.object(runtime.sys, 'stdin', SimpleNamespace(buffer=io.BytesIO(manual.read_bytes()))):
            runtime.import_backup(imported.name)
        legacy = self.backups / 'primary-old.tar.gz'
        legacy.write_bytes(manual.read_bytes())
        link = self.backups / 'primary-link.tar.gz'
        link.symlink_to(manual)
        directory = self.backups / 'primary-dir.tar.gz'
        directory.mkdir()
        partial = self.backups / '.backup-partial'
        partial.touch()

        deployments = []
        for i in range(3):
            name = runtime.backup(deployment=True)
            deployments.append(self.backups / name)
            os.utime(deployments[-1], (i + 1, i + 1))
            runtime.finish_deploy_backup(name)
            if i == 0:
                self.assertFalse(legacy.exists())
                legacy.touch()  # 首次清理后由运维人员另行放入的文件。
        self.assertFalse(deployments[0].exists())
        self.assertTrue(all(p.exists() for p in [*deployments[1:], manual, imported, legacy, link, directory, partial]))

        with patch.dict(os.environ, PRIMARY_DEPLOY_BACKUP_KEEP='1'):
            runtime.prune_deploy_backups(deployments[-1].name)
        self.assertFalse(deployments[1].exists())
        runtime.restore(deployments[-1].name)

    def test_retry_from_unfinished_deployment_preserves_restorable_checkpoint(self):
        self.backups.mkdir()
        legacy = self.backups / 'primary-legacy.tar.gz'
        legacy.touch()
        runtime.write_state(self.current, ready=False)
        incomplete = runtime.backup(deployment=True)
        runtime.finish_deploy_backup(incomplete)
        self.assertTrue(legacy.exists())
        runtime.write_state(self.current, ready=True)
        ready = runtime.backup(deployment=True)
        runtime.finish_deploy_backup(ready)
        runtime.write_state(self.current, ready=False)
        retry = runtime.backup(deployment=True)
        with patch.dict(os.environ, PRIMARY_DEPLOY_BACKUP_KEEP='1'):
            runtime.finish_deploy_backup(retry)
        self.assertEqual(list(self.backups.glob('*.tar.gz')), [self.backups / ready])
        self.assertFalse(legacy.exists())
        runtime.restore(ready)

    def test_paused_cleanup_and_failed_release_protect_recovery_points(self):
        failed = runtime.backup(deployment=True)
        first = runtime.backup(deployment=True)
        paused = runtime.backup(deployment=True)
        with patch.dict(os.environ, PRIMARY_DEPLOY_BACKUP_KEEP='1', DEPLOY_AUTO_CLEANUP='0'):
            runtime.finish_deploy_backup(first)
            runtime.finish_deploy_backup(paused)
        self.assertTrue((self.backups / first).is_file())
        with patch.dict(os.environ, PRIMARY_DEPLOY_BACKUP_KEEP='1', DEPLOY_AUTO_CLEANUP='1'):
            runtime.finish_deploy_backup(paused)
        self.assertEqual({p.name for p in self.backups.glob('*.tar.gz')}, {failed, paused})

    def test_invalid_retention_or_missing_deployment_marker_preserves_backups(self):
        manual = self.backup()
        ready = runtime.backup(deployment=True)
        before = set(self.backups.iterdir())
        for value in ('0', '-1', '', 'two', '1.5'):
            with self.subTest(value=value), patch.dict(os.environ, PRIMARY_DEPLOY_BACKUP_KEEP=value):
                with self.assertRaisesRegex(RuntimeError, '正整数'):
                    runtime.prune_deploy_backups(ready)
        with self.assertRaisesRegex(RuntimeError, '备份标记'):
            runtime.prune_deploy_backups(manual.name)
        self.assertEqual(set(self.backups.iterdir()), before)

    def test_existing_update_never_restores_baseline_or_replaces_records(self):
        runtime.prepare()
        self.assertNotIn('restore_postgres_baseline', [call.args[0] for call in self.manage.call_args_list])
        self.assertEqual(self.databases['live']['note'], '学习记录')

    def test_changed_baseline_refuses_before_any_migration(self):
        with patch.object(runtime, 'digest', return_value='changed'):
            with self.assertRaisesRegex(RuntimeError, '基础包身份'):
                runtime.prepare()
        self.manage.assert_not_called()
        self.assertTrue(runtime.read_state()['ready'])

    def test_initial_baseline_can_upgrade_to_all_supported_images(self):
        old_state, _ = self.use_legacy_baseline(runtime.INITIAL_BASELINE, runtime.REWARD_CATEGORY_BASELINE)
        for image_digest in (runtime.REWARD_CATEGORY_BASELINE, runtime.ENGLISH_WORD_MARKS_BASELINE,
                             runtime.HERITAGE_ANSWERS_BASELINE):
            with self.subTest(image_digest=image_digest), patch.object(runtime, 'digest', return_value=image_digest):
                self.assertEqual(runtime.preflight(allow_baseline_upgrade=True), old_state)

    def test_reward_category_baseline_can_upgrade_to_newer_images(self):
        old_state, _ = self.use_legacy_baseline(runtime.REWARD_CATEGORY_BASELINE, runtime.ENGLISH_WORD_MARKS_BASELINE)
        for image_digest in (runtime.ENGLISH_WORD_MARKS_BASELINE, runtime.HERITAGE_ANSWERS_BASELINE):
            with self.subTest(image_digest=image_digest), patch.object(runtime, 'digest', return_value=image_digest):
                self.assertEqual(runtime.preflight(allow_baseline_upgrade=True), old_state)

    def test_study_records_upgrade_preserves_all_previous_baselines(self):
        state = runtime.read_state()
        with patch.object(runtime, 'digest', return_value=runtime.STUDY_RECORDS_BASELINE):
            for source in (runtime.INITIAL_BASELINE, runtime.REWARD_CATEGORY_BASELINE,
                           runtime.ENGLISH_WORD_MARKS_BASELINE, runtime.HERITAGE_ANSWERS_BASELINE):
                with self.subTest(source=source):
                    old = {**state, 'baseline_digest': source}
                    runtime.save_state(self.current, old)
                    self.assertEqual(runtime.preflight(allow_baseline_upgrade=True), old)

    def test_known_baseline_upgrade_requires_full_update_and_preserves_data(self):
        old_state, image_digest = self.use_legacy_baseline()
        with self.assertRaisesRegex(RuntimeError, 'make update'):
            runtime.check_existing(allow_pending=True)
        self.manage.assert_not_called()
        runtime.preflight(allow_baseline_upgrade=True)
        self.manage.assert_any_call('check_deployment_database', '--allow-pending')
        self.assertEqual(runtime.read_state(compatible=False), old_state)

        archive = self.backup()
        runtime.prepare()

        with tarfile.open(archive) as backup:
            self.assertEqual(json.load(backup.extractfile('current/deployment.json')), old_state)
        state = runtime.read_state()
        self.assertTrue(state['ready'])
        self.assertEqual(state['identity'], old_state['identity'])
        self.assertEqual(state['baseline_digest'], image_digest)
        self.manage.assert_any_call('migrate', '--noinput')
        self.manage.assert_any_call('check_deployment_database')
        self.assertNotIn('restore_postgres_baseline', [call.args[0] for call in self.manage.call_args_list])
        self.assertEqual(self.databases['live']['note'], '学习记录')
        self.assertEqual((self.current / 'reference-assets/source.txt').read_text(), '固定来源')

    def test_textbook_updates_require_preflight_and_retry_before_advancing_digest(self):
        source, target = runtime.STUDY_RECORDS_BASELINE, runtime.ENGLISH_UNIT6_BASELINE
        previous, _ = self.use_legacy_baseline(source, target)
        with self.assertRaisesRegex(RuntimeError, 'make update'):
            runtime.check_existing()
        self.manage.assert_not_called()
        command = ('upgrade_textbook_baseline', '--from-digest', source)

        def fail_check(*args, **kwargs):
            if args == command:
                raise RuntimeError('教材冲突')

        self.manage.side_effect = fail_check
        with self.assertRaisesRegex(RuntimeError, '教材冲突'):
            runtime.preflight(allow_baseline_upgrade=True)
        self.assertEqual(runtime.read_state(compatible=False), previous)

        def fail_apply(*args, **kwargs):
            if args == (*command, '--apply'):
                raise RuntimeError('事务失败')

        self.manage.side_effect = fail_apply
        with self.assertRaisesRegex(RuntimeError, '事务失败'):
            runtime.prepare()
        self.assertEqual(runtime.read_state(compatible=False), {**previous, 'ready': False})
        self.manage.side_effect = None
        self.manage.reset_mock()
        runtime.prepare()
        commands = [call.args for call in self.manage.call_args_list]
        self.assertLess(commands.index(command), commands.index(('migrate', '--noinput')))
        self.assertLess(commands.index(('migrate', '--noinput')), commands.index((*command, '--apply')))
        self.assertEqual(runtime.read_state()['baseline_digest'], target)
        self.manage.reset_mock()
        runtime.prepare()
        self.assertFalse(any(c.args[0] == command[0] for c in self.manage.call_args_list))

    def test_old_textbook_backup_is_upgraded_only_in_the_temporary_database(self):
        source, target = runtime.STUDY_RECORDS_BASELINE, runtime.ENGLISH_UNIT6_BASELINE
        previous, _ = self.use_legacy_baseline(source, target)
        archive = self.backup()

        def command(*args, database=None, **kwargs):
            if args[0] == 'upgrade_textbook_baseline':
                self.assertEqual(args[1:], ('--from-digest', source, '--apply'))
                self.assertTrue(database.startswith(runtime.pg.STAGE_PREFIX))
                self.databases[database]['words'] = 26

        self.manage.side_effect = command
        runtime.restore(archive.name, validate_only=True)
        self.assertEqual(runtime.read_state(compatible=False), previous)
        self.assertNotIn('words', self.databases['live'])
        runtime.restore(archive.name)
        self.assertEqual(self.databases['live']['words'], 26)
        self.assertEqual(runtime.read_state()['baseline_digest'], target)
        self.assertEqual((self.current / 'reference-assets/source.txt').read_text(), '固定来源')

    def test_known_baseline_upgrade_preflight_rejects_unknown_migrations(self):
        old_state, _ = self.use_legacy_baseline()
        self.manage.side_effect = RuntimeError('未知的迁移')

        with self.assertRaisesRegex(RuntimeError, '未知的迁移'):
            runtime.preflight(allow_baseline_upgrade=True)

        self.manage.assert_called_once_with('check_deployment_database', '--allow-pending')
        self.assertEqual(runtime.read_state(compatible=False), old_state)

    def test_failed_baseline_upgrade_keeps_old_digest_for_retry(self):
        old_state, image_digest = self.use_legacy_baseline()

        def fail(*args, **kwargs):
            if args[0] == 'verify_deployment_assets':
                raise RuntimeError('资料校验失败')

        self.manage.side_effect = fail
        with self.assertRaisesRegex(RuntimeError, '资料校验失败'):
            runtime.prepare()
        self.assertEqual(runtime.read_state(compatible=False), {**old_state, 'ready': False})

        self.manage.side_effect = None
        runtime.prepare()
        self.assertTrue(runtime.read_state()['ready'])
        self.assertEqual(runtime.read_state()['baseline_digest'], image_digest)
        with patch.object(runtime, 'digest', return_value=old_state['baseline_digest']):
            with self.assertRaisesRegex(RuntimeError, '基础包身份'):
                runtime.preflight(allow_baseline_upgrade=True)

    def test_pre_upgrade_backup_can_be_restored_with_the_new_image(self):
        old_state, image_digest = self.use_legacy_baseline()
        archive = self.backup()
        runtime.prepare()
        self.databases['live']['note'] = '更新后的修改'

        def command(*args, database=None, **kwargs):
            if args[0] == 'migrate':
                self.assertTrue(database.startswith(runtime.pg.STAGE_PREFIX))
                self.databases[database]['heritage_answers_migration'] = True
            if args == ('check_deployment_database',) and not self.databases[database].get('heritage_answers_migration'):
                raise RuntimeError('数据库有待执行迁移')

        self.manage.side_effect = command
        runtime.restore(archive.name, validate_only=True)
        self.assertEqual(self.databases['live']['note'], '更新后的修改')
        runtime.restore(archive.name)

        state = runtime.read_state()
        self.assertTrue(state['ready'])
        self.assertEqual(state['identity'], old_state['identity'])
        self.assertEqual(state['baseline_digest'], image_digest)
        self.assertEqual(self.databases['live']['note'], '学习记录')
        self.assertTrue(self.databases['live']['heritage_answers_migration'])
        self.assertEqual(set(self.databases), {'live'})

    def test_failed_migration_of_compatible_backup_never_switches_current(self):
        self.use_legacy_baseline()
        archive = self.backup()
        runtime.prepare()
        state = runtime.read_state()
        self.databases['live']['note'] = '更新后的修改'

        def command(*args, **kwargs):
            if args[0] == 'migrate':
                raise RuntimeError('备份迁移失败')

        self.manage.side_effect = command
        with self.assertRaisesRegex(RuntimeError, '备份迁移失败'):
            runtime.restore(archive.name)
        self.assertEqual(runtime.read_state(), state)
        self.assertEqual(self.databases['live']['note'], '更新后的修改')
        self.assertEqual(set(self.databases), {'live'})

    def test_failed_update_is_not_ready(self):
        def fail(*args, **kwargs):
            if args[0] == 'migrate': raise RuntimeError('模拟迁移失败')
        self.manage.side_effect = fail
        with self.assertRaisesRegex(RuntimeError, '模拟迁移失败'):
            runtime.prepare()
        self.assertFalse(runtime.read_state()['ready'])

    def test_unknown_populated_database_is_not_adopted(self):
        shutil.rmtree(self.current)
        with self.assertRaisesRegex(RuntimeError, '数据库非空'):
            runtime.prepare()
        self.manage.assert_not_called()
        self.assertEqual(self.databases['live']['note'], '学习记录')

    def test_sqlite_volume_is_refused_without_overwriting_it(self):
        old = self.current / 'db.sqlite3'
        old.write_bytes(b'old sqlite data')
        with self.assertRaisesRegex(RuntimeError, '旧 SQLite'):
            runtime.prepare()
        self.assertEqual(old.read_bytes(), b'old sqlite data')
        self.manage.assert_not_called()

    def test_mismatched_postgres_and_asset_volumes_are_refused(self):
        self.databases['live']['identity'] = 'another-installation'
        with self.assertRaisesRegex(RuntimeError, '不配套'):
            runtime.prepare()
        self.manage.assert_not_called()

    def test_failed_pg_restore_never_switches_live_database(self):
        archive = self.backup()
        with patch.object(runtime.pg, 'restore_dump', side_effect=RuntimeError('损坏的 dump')):
            with self.assertRaisesRegex(RuntimeError, '损坏的 dump'):
                runtime.restore(archive.name)
        self.assertTrue(runtime.read_state()['ready'])
        self.assertEqual(set(self.databases), {'live'})

    def test_incompatible_schema_refuses_before_replacing_current(self):
        archive = self.backup()
        self.manage.side_effect = RuntimeError('需要匹配的代码版本')
        with self.assertRaisesRegex(RuntimeError, '代码版本'):
            runtime.restore(archive.name)
        self.assertTrue(runtime.read_state()['ready'])
        self.assertEqual(set(self.databases), {'live'})

    def test_failed_file_promotion_rolls_back_database_switch(self):
        archive = self.backup()
        self.databases['live']['note'] = '应当保留的当前记录'
        rename = Path.rename
        def fail(path, target):
            if path.name == 'current' and path.parent.name.startswith('.restore-'):
                raise OSError('模拟文件发布失败')
            return rename(path, target)
        with patch.object(Path, 'rename', fail):
            with self.assertRaisesRegex(OSError, '文件发布失败'):
                runtime.restore(archive.name)
        self.assertEqual(self.databases['live']['note'], '应当保留的当前记录')
        self.assertTrue(runtime.read_state()['ready'])
        self.assertEqual(set(self.databases), {'live'})

    def test_import_validates_without_changing_live_database_or_overwriting_backup(self):
        archive = self.backup()
        payload = archive.read_bytes()
        archive.unlink()
        self.databases['live']['note'] = '导入时的新记录'
        with patch.object(runtime.sys, 'stdin', SimpleNamespace(buffer=io.BytesIO(payload))):
            runtime.import_backup(archive.name)
        self.assertEqual(self.databases['live']['note'], '导入时的新记录')
        self.assertEqual(archive.stat().st_mode & 0o777, 0o600)
        with self.assertRaisesRegex(RuntimeError, '拒绝覆盖'):
            runtime.import_backup(archive.name)

    def test_dump_checksum_is_verified_before_restoring(self):
        archive = self.backup()
        with tarfile.open(archive, 'r:gz') as source:
            members = [(member, source.extractfile(member).read() if member.isfile() else None) for member in source.getmembers()]
        with tarfile.open(archive, 'w:gz') as target:
            for member, payload in members:
                if member.name == 'current/database.dump': payload = b'tampered'
                if payload is not None: member.size = len(payload)
                target.addfile(member, io.BytesIO(payload) if payload is not None else None)
        with self.assertRaisesRegex(RuntimeError, '摘要校验失败'):
            runtime.restore(archive.name)
        self.assertTrue(runtime.read_state()['ready'])

    def test_archive_traversal_and_symlinks_are_rejected(self):
        for name, kind in [('../escape', tarfile.REGTYPE), ('current/reference-assets/link', tarfile.SYMTYPE)]:
            archive = self.data / 'bad.tar.gz'
            with tarfile.open(archive, 'w:gz') as output:
                item = tarfile.TarInfo(name)
                item.type = kind
                item.linkname = '/etc/passwd' if kind == tarfile.SYMTYPE else ''
                output.addfile(item, io.BytesIO(b''))
            with self.assertRaisesRegex(RuntimeError, '非法路径'):
                runtime.extract_backup(archive, self.data / 'extract')

    def test_backup_path_cannot_escape_volume(self):
        with self.assertRaises(RuntimeError): runtime.backup_path('../primary-other.tar.gz')

    def test_concurrent_maintenance_is_rejected(self):
        with runtime.operation_lock():
            with self.assertRaisesRegex(RuntimeError, '正在运行'):
                with runtime.operation_lock(): pass

    def test_failed_initialization_preserves_empty_target_and_cleans_staging(self):
        shutil.rmtree(self.current)
        self.databases['live'] = {}
        def fail(*args, **kwargs):
            if args[0] == 'restore_postgres_baseline': raise RuntimeError('模拟基础包损坏')
        self.manage.side_effect = fail
        with self.assertRaisesRegex(RuntimeError, '模拟基础包损坏'):
            runtime.prepare()
        self.assertFalse(self.current.exists())
        self.assertEqual(self.databases, {'live': {}})
        self.assertFalse(list(self.data.glob('.initialize-*')))
