"""Exercise actual make/shell dispatch with recording Docker and Git executables."""
import json
import os
from pathlib import Path
import shutil
import socket
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]


class ComposeCommandsTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.config = self.root / 'production.env'
        self.config.write_text('PRIMARY_DB_PASSWORD=test\nPRIMARY_PG_ADMIN_PASSWORD=test\n')
        self.trace = self.root / 'calls.jsonl'
        self.env = {**os.environ, 'PATH': str(self.root) + os.pathsep + os.environ['PATH'],
                    'COMMAND_TRACE': str(self.trace), 'XDG_STATE_HOME': str(self.root),
                    'TEST_REPO': 'test-' + self.root.name.lower()}
        program = f'#!{sys.executable}\n' + '''
import json, os, sys
from pathlib import Path
tool = Path(sys.argv[0]).name
args = sys.argv[1:]
with open(os.environ['COMMAND_TRACE'], 'a') as output:
    output.write(json.dumps([tool, *args]) + '\\n')
if os.environ.get('FAIL_ACTION') in args:
    sys.exit(1)
image_id = 'sha256:' + 'a' * 64
repo = os.environ['TEST_REPO']
if args[-2:] == ['config', '--images']:
    print(repo + ':local')
known = json.loads(os.environ.get('TEST_TAGS', '{}'))
if args[:2] == ['image', 'ls'] and args[-1] == '{{.Repository}}:{{.Tag}} {{.ID}}':
    for tag, ident in known.items():
        print(tag, ident)
if args[:2] == ['image', 'inspect']:
    ref = args[-1]
    if ref == repo + ':local':
        print(image_id)
    elif '.RepoTags' in args[-2] and ref in known:
        # Docker 26 returns []interface{} for a composite inspect template.
        if 'join .RepoTags' in args[-2] or ref == os.environ.get('TEST_INSPECT_FAILED'):
            sys.exit('cannot inspect tags')
        if args[-2] != '{{.Id}}{{range .RepoTags}} {{.}}{{end}}':
            sys.exit('unexpected tag format')
        print(known[ref], ref + (' other:keep' if ref == os.environ.get('TEST_PINNED') else ''))
    elif ref not in known:
        sys.exit(1)
if args[:2] == ['container', 'ls'] and args[-1] == 'ancestor=' + os.environ.get('TEST_STOPPED', '-'):
    print('stopped-container')
if args[-3:] == ['ps', '-q', 'app']:
    print('test-app')
if args[:2] == ['container', 'inspect']:
    template = args[-2]
    if 'auto-cleanup' in template: print(os.environ.get('TEST_CLEANUP', '1'))
    elif 'rollback-keep' in template: print('3')
    else: print(os.environ.get('TEST_LIVE_ID', image_id), repo + ':local true healthy', repo, 'app')
if args[:1] == ['info']:
    print('test-engine')
if tool == 'git' and args == ['rev-parse', 'HEAD']:
    print('test-revision')
if args[-1:] == ['deploy-backup']:
    print(os.environ.get('TEST_DEPLOY_BACKUP', 'primary-test.tar.gz'))
'''
        for tool in ['docker', 'git']:
            path = self.root / tool
            path.write_text(program)
            path.chmod(0o755)

    def run_make(self, action, *, fail='', success=True, pull='0', **variables):
        assignments = [f'ENV_FILE={self.config}', f'PULL={pull}', *(f'{name}={value}' for name, value in variables.items())]
        result = subprocess.run(['make', action, *assignments],
                                cwd=ROOT, env={**self.env, 'FAIL_ACTION': fail}, capture_output=True, text=True)
        self.assertEqual(result.returncode == 0, success, result.stderr + result.stdout)
        return [json.loads(line) for line in self.trace.read_text().splitlines()]

    def docker_commands(self, calls):
        return [call[call.index('compose.yaml') + 1:] for call in calls if call[0] == 'docker' and 'compose.yaml' in call]

    def test_deploy_and_update_prune_only_after_healthy_start(self):
        for action in ('deploy', 'update'):
            with self.subTest(action=action):
                self.trace.unlink(missing_ok=True)
                calls = self.docker_commands(self.run_make(action))
                actions = [call[-1] for call in calls]
                stop = next(i for i, call in enumerate(calls) if call == ['stop', 'app'])
                self.assertLess(actions.index('preflight'), stop)
                self.assertLess(stop, actions.index('deploy-backup'))
                self.assertLess(actions.index('deploy-backup'), actions.index('prepare'))
                start = next(i for i, call in enumerate(calls) if call[0] == 'up' and call[-1] == 'app' and '--wait' in call)
                self.assertLess(actions.index('prepare'), start)
                self.assertIn('--force-recreate', calls[start])
                self.assertFalse(any('--force-recreate' in call for call in calls if call[-1] == 'db'))
                self.assertTrue(any(call[-2:] == ['finish-deploy-backup', 'primary-test.tar.gz'] for call in calls[start + 1:]))

    def test_preflight_conflict_keeps_app_running_without_backup_or_migration(self):
        calls = self.docker_commands(self.run_make('update', fail='preflight', success=False))
        self.assertFalse(any(c[0] == 'stop' or c[-1] in ('deploy-backup', 'prepare') for c in calls))

    def test_unsuccessful_deploy_or_empty_database_skips_cleanup(self):
        for fail in ('deploy-backup', 'prepare', '--no-build', ''):
            with self.subTest(fail=fail):
                self.trace.unlink(missing_ok=True)
                self.env['TEST_DEPLOY_BACKUP'] = 'primary-test.tar.gz' if fail else ''
                calls = self.docker_commands(self.run_make('deploy', fail=fail, success=not fail))
                self.assertFalse(any('finish-deploy-backup' in call for call in calls))

    def test_image_rotation_uses_success_history_and_protects_other_references(self):
        repo = self.env['TEST_REPO']
        ids = ['sha256:' + ch * 64 for ch in 'abcdef012']
        tags = [repo + ':deploy-success-' + value[7:] for value in ids]
        history = self.root / 'lexuetang' / 'test-engine' / repo / 'successful-images'
        history.parent.mkdir(parents=True)
        history.write_text('\n'.join(ids[1:3] + ids[:1] + ids[3:-1]) + '\n')
        known = dict(zip(tags, ids))
        known[tags[6]] = ids[2]  # 过期标签已被改指。
        self.env.update(TEST_TAGS=json.dumps(known), TEST_STOPPED=ids[4], TEST_PINNED=tags[5])
        for enabled in ('0', '1'):
            self.trace.unlink(missing_ok=True)
            self.env['TEST_CLEANUP'] = enabled
            calls = self.run_make('apply')
            removed = [call[-1] for call in calls if call[0:3] == ['docker', 'image', 'rm']]
            self.assertEqual(removed, [] if enabled == '0' else [tags[7]])
            self.assertEqual(history.read_text().splitlines(), ids[:-1])

    def test_tag_inspection_failure_skips_deletion_and_warns(self):
        repo = self.env['TEST_REPO']
        ids = ['sha256:' + ch * 64 for ch in 'abcdef']
        tags = [repo + ':deploy-success-' + value[7:] for value in ids]
        history = self.root / 'lexuetang' / 'test-engine' / repo / 'successful-images'
        history.parent.mkdir(parents=True)
        history.write_text('\n'.join(ids) + '\n')
        self.env.update(TEST_TAGS=json.dumps(dict(zip(tags, ids))), TEST_INSPECT_FAILED=tags[4])
        result = subprocess.run(['make', 'apply', f'ENV_FILE={self.config}'], cwd=ROOT, env=self.env,
                                capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn('cannot inspect tags', result.stderr)
        self.assertIn('告警', result.stderr)
        calls = [json.loads(line) for line in self.trace.read_text().splitlines()]
        self.assertFalse(any(call[:3] == ['docker', 'image', 'rm'] for call in calls))

    def test_changed_live_version_skips_registration_and_cleanup(self):
        self.env['TEST_LIVE_ID'] = 'sha256:' + 'b' * 64
        calls = self.run_make('deploy')
        self.assertFalse(any('finish-deploy-backup' in call or call[:3] in
                             (['docker', 'image', 'tag'], ['docker', 'image', 'rm']) for call in calls))

    def test_cleanup_failure_warns_and_preserves_successful_deployment(self):
        for fail in ('finish-deploy-backup', 'tag'):
            with self.subTest(fail=fail):
                result = subprocess.run(['make', 'deploy', f'ENV_FILE={self.config}'], cwd=ROOT,
                                        env={**self.env, 'FAIL_ACTION': fail}, capture_output=True, text=True)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertIn('部署完成', result.stdout)
                self.assertIn('告警', result.stderr)

    def test_update_app_builds_then_checks_before_recreating_only_app(self):
        calls = self.docker_commands(self.run_make('update-app'))
        build = calls.index(['build', 'app'])
        check = next(i for i, call in enumerate(calls) if call[-1] == 'check-app')
        start = next(i for i, call in enumerate(calls) if call[0] == 'up')
        self.assertLess(build, check)
        self.assertLess(check, start)
        self.assertIn('--no-deps', calls[start])
        self.assertIn('--no-build', calls[start])
        self.assertFalse(any('db' in call or call[-1] in ('prepare', 'backup', 'migrate') for call in calls))
        mark = next(i for i, call in enumerate(calls) if call[-1] == 'mark-release')
        self.assertIn(['ps', '-q', 'app'], calls[mark + 1:])

    def test_invalid_candidate_does_not_stop_or_replace_existing_app(self):
        calls = self.docker_commands(self.run_make('apply', fail='check-app', success=False))
        self.assertFalse(any(call[0] in ('up', 'stop', 'restart', 'build') for call in calls))
        self.assertFalse(Path(str(self.config) + '.deploy-lock').exists())

    def test_config_reload_recreates_app_without_building_or_touching_db(self):
        calls = self.docker_commands(self.run_make('reload-config'))
        start = next(call for call in calls if call[0] == 'up')
        self.assertIn('--force-recreate', start)
        self.assertFalse(any(call[0] == 'build' or 'db' in call for call in calls))

    def test_unhealthy_candidate_is_stopped_and_not_marked_successful(self):
        calls = self.docker_commands(self.run_make('apply', fail='up', success=False))
        self.assertIn(['stop', 'app'], calls)
        self.assertFalse(any(call[-1] == 'mark-release' for call in calls))

    def test_failed_migration_stops_after_backup_without_starting_app(self):
        calls = self.docker_commands(self.run_make('db-migrate', fail='migrate', success=False))
        backup = next(i for i, call in enumerate(calls) if call[-1] == 'backup')
        self.assertLess(calls.index(['stop', 'app']), backup)
        self.assertEqual(calls[-1][-1], 'migrate')
        self.assertFalse(any(call[0] in ('up', 'build') for call in calls))

    def test_restart_keeps_existing_image_and_environment(self):
        calls = self.docker_commands(self.run_make('restart'))
        self.assertIn(['restart', 'app'], calls)
        self.assertFalse(any(call[0] in ('build', 'run') or 'db' in call for call in calls))
        self.assertTrue(all('--no-recreate' in call and '--no-deps' in call for call in calls if call[0] == 'up'))

    def test_pull_only_uses_git(self):
        calls = self.run_make('pull')
        self.assertIn(['git', 'pull', '--ff-only'], calls)
        self.assertFalse(any(call[0] == 'docker' for call in calls))

    def run_local_upgrade(self, port):
        return subprocess.run(['make', 'local-upgrade', f'PORT={port}', 'BOOTSTRAP=echo bootstrap-ran'],
                              cwd=ROOT, env=self.env, capture_output=True, text=True)

    def test_prod_upgrade_plan_only_runs_the_preview_in_the_built_image(self):
        trace = self.run_make('prod-upgrade-plan', pull='1')
        self.assertFalse(any(call[0] == 'git' for call in trace))
        self.assertEqual(self.docker_commands(trace), [
            ['config', '--quiet'], ['config', '--images'],
            ['run', '--rm', '--no-deps', '-T', 'ops', 'python', 'deploy/runtime.py', 'upgrade-preview'],
        ])

    def test_prod_upgrade_lists_the_plan_before_stopping_and_then_follows_the_full_update(self):
        trace = self.run_make('prod-upgrade', pull='1')
        calls = self.docker_commands(trace)
        order = [call[-1] for call in calls]
        stop = calls.index(['stop', 'app'])
        build = next(i for i, call in enumerate(trace) if 'compose.yaml' in call and call[-2:] == ['build', 'app'])
        self.assertLess(trace.index(['git', 'pull', '--ff-only']), build)
        self.assertLess(order.index('upgrade-plan'), order.index('preflight'))
        self.assertLess(order.index('preflight'), stop)
        self.assertLess(stop, order.index('deploy-backup'))
        self.assertLess(order.index('deploy-backup'), order.index('prepare'))
        start = next(i for i, call in enumerate(calls) if call[0] == 'up' and call[-1] == 'app' and '--wait' in call)
        self.assertLess(order.index('prepare'), start)
        self.assertTrue(any(call[-2:] == ['finish-deploy-backup', 'primary-test.tar.gz'] for call in calls[start + 1:]))

    def test_prod_upgrade_without_a_pending_package_change_never_stops_the_app(self):
        calls = self.docker_commands(self.run_make('prod-upgrade', fail='upgrade-plan', success=False))
        self.assertIn(['run', '--rm', '--no-deps', '-T', 'ops', 'python', 'deploy/runtime.py', 'upgrade-plan'], calls)
        self.assertFalse(any(c[0] == 'stop' or c[-1] in ('preflight', 'deploy-backup', 'prepare') for c in calls))
        self.assertFalse(Path(str(self.config) + '.deploy-lock').exists())

    def test_local_upgrade_waits_for_a_free_port_and_only_adds_missing_rows(self):
        # The bootstrap command is replaced, so this check never reaches a database.
        listener = socket.socket()
        self.addCleanup(listener.close)
        listener.bind(('127.0.0.1', 0))
        port = listener.getsockname()[1]
        if not shutil.which('lsof'):
            self.skipTest('lsof is needed to tell whether the port is in use.')
        listener.listen(1)
        result = self.run_local_upgrade(port)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('有本地服务在监听', result.stderr + result.stdout)
        self.assertNotIn('bootstrap-ran', result.stdout + result.stderr)
        listener.close()
        result = self.run_local_upgrade(port)
        self.assertEqual(result.returncode, 0, result.stderr + result.stdout)
        self.assertIn('bootstrap-ran --skip-install --add-only', result.stdout)
        self.assertNotIn('--refresh-data', result.stdout)

    def test_existing_host_lock_blocks_quick_update(self):
        Path(str(self.config) + '.deploy-lock').mkdir()
        calls = self.docker_commands(self.run_make('apply', success=False))
        self.assertEqual(calls, [['config', '--quiet']])
