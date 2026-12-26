"""Container lifecycle for PostgreSQL, private assets and portable backups."""
import argparse
from contextlib import contextmanager
from datetime import datetime, timezone
import fcntl
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import shutil
import stat
import subprocess
import sys
import tarfile
import tempfile
from uuid import uuid4

import postgres as pg

ROOT = Path(__file__).resolve().parent.parent
DATA = Path('/data')
BACKUPS = Path('/backups')
CURRENT = DATA / 'current'
sys.path.insert(0, str(ROOT))
from config.base_data import read_manifest
from config import wiktionary_upgrade as wiki
from config.baseline_upgrades import (
    INITIAL_BASELINE, REWARD_CATEGORY_BASELINE, ENGLISH_WORD_MARKS_BASELINE, HERITAGE_ANSWERS_BASELINE,
    STUDY_RECORDS_BASELINE, data_changes, load_history, textbook_changes, upgrade_sources,
)

ENGLISH_UNIT6_BASELINE = 'c44b3ebd3effe3969126f107788d44d3c13754054fe0ccb81d3db7bc38664ca0'
UPGRADES = load_history()
BASELINE_UPGRADE_SOURCES = upgrade_sources(UPGRADES)


def manage(*args, directory=None, database=None):
    env = os.environ.copy()
    if directory:
        env['PRIMARY_REFERENCE_ROOT'] = str(directory / 'reference-assets')
    if database:
        env['PRIMARY_DB_NAME'] = database
    subprocess.run([sys.executable, str(ROOT / 'manage.py'), *args], cwd=ROOT, env=env, check=True)


def digest():
    return read_manifest(ROOT / 'data/baseline')['digest']


def read_state(directory=None, *, compatible=True, allow_baseline_upgrade=False):
    directory = directory or CURRENT
    if (directory / 'db.sqlite3').exists():
        raise RuntimeError('检测到旧 SQLite 数据卷，拒绝覆盖；请使用新项目名部署 PostgreSQL，个人数据需单独迁移。')
    if not (directory / 'deployment.json').is_file():
        raise RuntimeError('缺少部署记录，拒绝接管已有数据。')
    state = json.loads((directory / 'deployment.json').read_text())
    if state.get('format') != 2 or state.get('database') != 'postgresql' or not state.get('identity'):
        raise RuntimeError('部署记录不是 PostgreSQL 格式，拒绝覆盖。')
    if compatible:
        stored_digest, image_digest = state.get('baseline_digest'), digest()
        if stored_digest != image_digest:
            if stored_digest not in BASELINE_UPGRADE_SOURCES.get(image_digest, ()):
                raise RuntimeError(f'基础包身份已改变（部署 {str(stored_digest)[:12]}，镜像 {image_digest[:12]}），'
                                   '没有已验证的正向升级路径。请核对镜像版本与 deploy/baseline_upgrades.json。')
            if not allow_baseline_upgrade:
                raise RuntimeError('基础包身份需要兼容升级，请运行 make update 或 make deploy 完成备份和迁移。')
    return state


def save_state(directory, state):
    temporary = directory / '.deployment.tmp'
    temporary.write_text(json.dumps(state, ensure_ascii=False) + '\n')
    temporary.replace(directory / 'deployment.json')


def write_state(directory, ready, identity=None):
    identity = identity or read_state(directory)['identity']
    save_state(directory, {
        'format': 2, 'database': 'postgresql', 'baseline_digest': digest(), 'ready': ready,
        'identity': identity, 'code_revision': os.environ.get('PRIMARY_IMAGE_REVISION', 'unknown'),
        'updated_at': datetime.now(timezone.utc).isoformat(),
    })


def check_identity(state, database=None):
    if pg.get_identity(database) != state['identity']:
        raise RuntimeError('PostgreSQL 数据库与资料卷不配套，拒绝启动或覆盖。请检查卷配置或恢复完整备份。')


@contextmanager
def operation_lock():
    DATA.mkdir(parents=True, exist_ok=True)
    with (DATA / '.operation.lock').open('a') as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError as exc:
            raise RuntimeError('另一个数据维护操作正在运行。') from exc
        with pg.maintenance_lock():
            yield


def upgrade_textbook(state, *, apply=False, database=None):
    source, target = state['baseline_digest'], digest()
    if source != target and any(textbook_changes(source, target, UPGRADES)):
        manage('upgrade_textbook_baseline', '--from-digest', source,
               *(['--apply'] if apply else []), database=database)


def upgrade_data(state, *, apply=False, database=None):
    source, target = state['baseline_digest'], digest()
    if source != target and data_changes(source, target, UPGRADES):
        manage('upgrade_baseline_data', '--from-digest', source,
               *(['--apply'] if apply else []), database=database)


def upgrade_plan(*, preview=False):
    """Read-only. Non-zero when nothing is pending, so the caller keeps the app running."""
    state = read_state(allow_baseline_upgrade=True)
    check_identity(state)
    source, target = state['baseline_digest'], digest()
    if source == target:
        if preview:
            print('已构建镜像与部署基础包一致，没有待执行的基础包升级。')
            return
        raise RuntimeError('没有待执行的基础包升级；只更新代码请使用 make update-app。')
    added, hints = textbook_changes(source, target, UPGRADES)
    changes = data_changes(source, target, UPGRADES)
    print(f'部署摘要 {source[:12]} → 镜像摘要 {target[:12]}')
    print(f'教材：新增词卡 {len(added)} 张，修正记忆提示 {len(hints)} 张')
    if source == wiki.ORIGINAL_BASELINE and wiki.previous_keys(target, UPGRADES):
        print('Wiktionary：核对原版身份与内容后切换内部生效版本，保留原证据和公开准入设置。')
    for name, keys in changes.items():
        print(f'数据：{name} 新增 {len(keys)} 行')
    print(f'基础数据合计：新增 {sum(map(len, changes.values()))} 行', flush=True)


def preflight(*, allow_baseline_upgrade=False):
    pg.validate_config()
    state = None
    if CURRENT.exists():
        state = read_state(allow_baseline_upgrade=allow_baseline_upgrade)
        check_identity(state)
        if allow_baseline_upgrade:
            # A code-only release may also introduce migrations. Check before stopping the app.
            manage('check_deployment_database', '--allow-pending')
            upgrade_textbook(state)
            upgrade_data(state)
    elif not pg.is_empty():
        raise RuntimeError('数据库非空但没有部署记录，拒绝接管或覆盖。')
    manage('check', '--deploy', '--fail-level', 'ERROR')
    return state


def verify_assets(directory=None, database=None):
    manage('verify_deployment_assets', directory=directory, database=database)


def load_questions(directory=None, database=None):
    for batch in sorted((ROOT / 'questionbank/data/questions').glob('*.json')):
        manage('import_questions', '--input', str(batch), directory=directory, database=database)


def check_existing(*, allow_pending=False, require_ready=True):
    if not CURRENT.exists():
        raise RuntimeError('快捷命令只用于已部署站点；首次请运行 make deploy。')
    state = read_state()
    if require_ready and not state.get('ready'):
        raise RuntimeError('上次部署未完成，请先用 make update 或 make db-migrate 修复。')
    preflight()
    manage('check_deployment_database', *(['--allow-pending'] if allow_pending else []))


def migrate_only():
    check_existing(allow_pending=True, require_ready=False)
    write_state(CURRENT, ready=False)
    manage('migrate', '--noinput')
    manage('check_deployment_database')
    manage('check')
    write_state(CURRENT, ready=True)


def maintenance(action):
    check_existing()
    if action == 'rewards-preview':
        manage('import_rewards', '--dry-run')
    elif action == 'index-rebuild':
        manage('build_feihualing_index')
    else:
        # 单项数据维护仍保留恢复点，不停应用、不重复初始化和扫描全部资料。
        backup()
        if action == 'rewards-import':
            manage('import_rewards')
        elif action == 'questions-import':
            load_questions()
        elif action == 'permissions-sync':
            manage('seed_platform')
            manage('seed_lexicon_roles')


def promote(stage, database):
    previous_db = pg.STAGE_PREFIX + uuid4().hex
    previous_files = DATA / ('.previous-' + uuid4().hex)
    old_state = read_state(allow_baseline_upgrade=True) if CURRENT.exists() else None
    if old_state:
        save_state(CURRENT, {**old_state, 'ready': False})
    try:
        pg.swap_database(database, previous_db)
    except BaseException:
        if old_state:
            save_state(CURRENT, old_state)
        raise
    try:
        if CURRENT.exists():
            CURRENT.rename(previous_files)
        stage.rename(CURRENT)
    except BaseException:
        # SQL 更名在同一事务中完成；文件发布失败则将完整旧库切回。
        pg.swap_database(previous_db, database)
        if previous_files.exists():
            previous_files.rename(CURRENT)
        if old_state:
            save_state(CURRENT, old_state)
        raise
    pg.drop_stage(previous_db)
    if previous_files.exists():
        shutil.rmtree(previous_files)


def prepare():
    state = preflight(allow_baseline_upgrade=True)
    if state is None:
        staged_db = pg.create_stage()
        try:
            with tempfile.TemporaryDirectory(prefix='.initialize-', dir=DATA) as scratch:
                stage = Path(scratch) / 'current'
                stage.mkdir()
                manage('prepare_deployment_schema', database=staged_db)
                manage('restore_postgres_baseline', directory=stage, database=staged_db)
                manage('migrate', '--noinput', database=staged_db)
                manage('seed_platform', database=staged_db)
                manage('seed_lexicon_roles', database=staged_db)
                load_questions(stage, staged_db)
                identity = uuid4().hex
                pg.set_identity(staged_db, identity)
                write_state(stage, ready=False, identity=identity)
                promote(stage, staged_db)
        finally:
            pg.drop_stage(staged_db)
    else:
        identity = state['identity']
        save_state(CURRENT, {**state, 'ready': False})
        manage('migrate', '--noinput')
        manage('seed_platform')
        manage('seed_lexicon_roles')
        load_questions()
        verify_assets()
    manage('build_feihualing_index', '--if-needed')
    manage('check_deployment_database')
    manage('check')
    if state is not None:
        # Commit the content transaction last. A crash before write_state is safe to retry.
        upgrade_textbook(state, apply=True)
        upgrade_data(state, apply=True)
    write_state(CURRENT, ready=True, identity=identity)
    print('PostgreSQL 部署数据已就绪。', flush=True)


def sha256(path):
    with path.open('rb') as source:
        return hashlib.file_digest(source, 'sha256').hexdigest()


def deploy_backup_keep():
    value = os.environ.get('PRIMARY_DEPLOY_BACKUP_KEEP', '2')
    if not value.isascii() or not value.isdecimal() or int(value) < 1:
        raise RuntimeError('PRIMARY_DEPLOY_BACKUP_KEEP 必须为正整数。')
    return int(value)


def publish_backup(archive, destination, origin):
    if destination.exists() or destination.is_symlink():
        raise RuntimeError('同名备份已存在，拒绝覆盖。')
    # 先原子发布来源标记，避免中断时已完成的新归档被误认作旧版备份。
    marker = archive.parent / 'origin'
    marker.write_text(origin)
    marker.replace(destination.with_suffix('.gz.origin'))
    archive.chmod(0o600)
    archive.replace(destination)


def backup(*, deployment=False):
    log = sys.stderr if deployment else sys.stdout
    if not CURRENT.exists():
        if not pg.is_empty():
            raise RuntimeError('未知的非空数据库，拒绝跳过备份。')
        print('首次部署，无现有数据库需要备份。', file=log, flush=True)
        return
    state = read_state(compatible=False)
    check_identity(state)
    BACKUPS.mkdir(parents=True, exist_ok=True)
    name = 'primary-' + datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ-') + uuid4().hex[:8] + '.tar.gz'
    with tempfile.TemporaryDirectory(prefix='.backup-', dir=BACKUPS) as scratch:
        scratch = Path(scratch)
        dump = scratch / 'database.dump'
        pg.dump(dump)
        state_file = CURRENT / 'deployment.json'
        checksums = scratch / 'backup.json'
        checksums.write_text(json.dumps({'format': 2, 'database_sha256': sha256(dump), 'state_sha256': sha256(state_file)}) + '\n')
        archive_path = scratch / name
        with tarfile.open(archive_path, 'w:gz', compresslevel=1) as archive:
            archive.add(dump, arcname='current/database.dump')
            archive.add(state_file, arcname='current/deployment.json')
            archive.add(checksums, arcname='current/backup.json')
            archive.add(CURRENT / 'reference-assets', arcname='current/reference-assets')
        origin = 'maintenance'
        if deployment:
            origin = 'pending-ready' if state.get('ready') else 'pending-incomplete'
        publish_backup(archive_path, BACKUPS / name, origin)
    print('备份完成：' + name, file=log, flush=True)
    return name


def finish_deploy_backup(name):
    archive = backup_path(name)
    marker = archive.with_suffix('.gz.origin')
    if marker.is_symlink() or not marker.is_file():
        raise RuntimeError('未找到本次部署的备份来源。')
    origin = marker.read_text()
    if origin in ('pending-ready', 'pending-incomplete'):
        with tempfile.TemporaryDirectory(prefix='.finish-', dir=BACKUPS) as scratch:
            completed = Path(scratch) / 'origin'
            completed.write_text(origin.replace('pending-', 'deploy-', 1))
            completed.replace(marker)
    elif origin not in ('deploy-ready', 'deploy-incomplete'):
        raise RuntimeError('当前归档不属于本次完整部署。')
    enabled = os.environ.get('DEPLOY_AUTO_CLEANUP', '1')
    if enabled == '0':
        print('自动清理已暂停，保留全部部署备份。', flush=True)
    elif enabled == '1':
        prune_deploy_backups(name)
    else:
        raise RuntimeError('DEPLOY_AUTO_CLEANUP 应为 0 或 1，已跳过备份清理。')


def prune_deploy_backups(new_name):
    keep = deploy_backup_keep()
    latest = backup_path(new_name)
    legacy_cleaned = BACKUPS / '.legacy-backups-cleaned'
    first_cleanup = not legacy_cleaned.exists()
    legacy = []
    candidates = {}
    for archive in BACKUPS.glob('primary-*.tar.gz'):
        if archive.is_symlink() or not archive.is_file():
            continue
        marker = archive.with_suffix('.gz.origin')
        if marker.is_symlink():
            continue
        if not marker.exists():
            if first_cleanup:
                legacy.append(archive)
            continue
        if not marker.is_file():
            continue
        origin = marker.read_text()
        if origin in ('deploy-ready', 'deploy-incomplete'):
            candidates[archive] = origin
    if latest not in candidates:
        raise RuntimeError('找不到本次部署的备份标记，已跳过清理。')

    def retention_order(archive):
        # 恢复工具仅接受 ready 归档；重试时先保留这些恢复点。
        return candidates[archive] == 'deploy-ready', archive == latest, archive.stat().st_mtime_ns, archive.name

    expired = sorted(candidates, key=retention_order, reverse=True)[keep:]
    clean_legacy = first_cleanup and 'deploy-ready' in candidates.values()
    if clean_legacy:
        expired.extend(legacy)
    for archive in expired:
        archive.unlink()
        archive.with_suffix('.gz.origin').unlink(missing_ok=True)
        print('已清理旧备份：' + archive.name, flush=True)
    if clean_legacy:
        legacy_cleaned.touch()


def checked_name(name):
    if not name or Path(name).name != name or not name.startswith('primary-') or not name.endswith('.tar.gz'):
        raise RuntimeError('BACKUP 必须是 primary-*.tar.gz 备份文件名。')
    return name


def backup_path(name):
    path = BACKUPS / checked_name(name)
    if not path.is_file() or path.is_symlink():
        raise RuntimeError('找不到指定备份。')
    return path


def extract_backup(path, destination):
    required = {'current/database.dump', 'current/deployment.json', 'current/backup.json', 'current/reference-assets'}
    with tarfile.open(path, 'r:gz') as archive:
        members, seen = archive.getmembers(), set()
        for member in members:
            name = PurePosixPath(member.name)
            if (member.name in seen or name.is_absolute() or '..' in name.parts
                    or not (member.isfile() or member.isdir())
                    or not (member.name in required or member.name.startswith('current/reference-assets/'))):
                raise RuntimeError('备份包含非法路径、链接或重复文件。')
            seen.add(member.name)
        if not required <= seen:
            raise RuntimeError('备份缺少必要文件，或属于旧 SQLite 格式。')
        archive.extractall(destination, filter='data')
    stage = destination / 'current'
    state = read_state(stage, allow_baseline_upgrade=True)
    if not state.get('ready'):
        raise RuntimeError('该备份来自未完成的部署，不能自动恢复。')
    checksums = json.loads((stage / 'backup.json').read_text())
    if (checksums.get('format') != 2 or checksums.get('database_sha256') != sha256(stage / 'database.dump')
            or checksums.get('state_sha256') != sha256(stage / 'deployment.json')):
        raise RuntimeError('备份摘要校验失败。')
    pg.client('pg_restore', '--list', stage / 'database.dump', stdout=subprocess.DEVNULL)
    return stage, state


@contextmanager
def validated_backup(path):
    with tempfile.TemporaryDirectory(prefix='.restore-', dir=DATA) as scratch:
        stage, state = extract_backup(path, Path(scratch))
        database = pg.create_stage()
        try:
            pg.restore_dump(stage / 'database.dump', database)
            check_identity(state, database)
            if state['baseline_digest'] != digest():
                # 兼容旧备份也可能缺少新迁移，先在临时库完成升级，再校验和发布。
                manage('check_deployment_database', '--allow-pending', database=database)
                manage('migrate', '--noinput', directory=stage, database=database)
                upgrade_textbook(state, apply=True, database=database)
                upgrade_data(state, apply=True, database=database)
            manage('check_deployment_database', database=database)
            verify_assets(stage, database)
            yield stage, database, state
        finally:
            pg.drop_stage(database)


def import_backup(name):
    destination = BACKUPS / checked_name(name)
    BACKUPS.mkdir(parents=True, exist_ok=True)
    if destination.exists():
        raise RuntimeError('同名备份已存在，拒绝覆盖。')
    with tempfile.TemporaryDirectory(prefix='.import-', dir=BACKUPS) as scratch:
        archive = Path(scratch) / name
        with archive.open('wb') as output:
            shutil.copyfileobj(sys.stdin.buffer, output)
        with validated_backup(archive):
            pass
        publish_backup(archive, destination, 'import')
    print('已导入并验证 PostgreSQL 备份：' + name, flush=True)


def restore(name, validate_only=False):
    with validated_backup(backup_path(name)) as (stage, database, state):
        if validate_only:
            print('备份已在临时 PostgreSQL 库中完整恢复并通过校验。', flush=True)
            return
        write_state(stage, ready=False, identity=state['identity'])
        (stage / 'database.dump').unlink()
        (stage / 'backup.json').unlink()
        promote(stage, database)
        shutil.rmtree(DATA / 'cache', ignore_errors=True)
        manage('build_feihualing_index', '--if-needed')
        write_state(CURRENT, ready=True)
    print('恢复完成：' + name, flush=True)


def main():
    os.umask(0o077)
    parser = argparse.ArgumentParser(description=__doc__)
    maintenance_actions = ['rewards-preview', 'rewards-import', 'questions-import', 'permissions-sync', 'index-rebuild']
    parser.add_argument('action', choices=[
        'preflight', 'prepare', 'upgrade-plan', 'upgrade-preview', 'backup', 'deploy-backup', 'finish-deploy-backup', 'backups',
        'export', 'import', 'validate-backup', 'restore', 'serve', 'check-app', 'check-migrate',
        'migrate', 'mark-release', *maintenance_actions,
    ])
    parser.add_argument('name', nargs='?')
    args = parser.parse_args()
    if args.action == 'serve':
        state = read_state()
        if not state.get('ready'):
            raise RuntimeError('部署尚未完成，请运行 make deploy 并检查输出。')
        check_identity(state)
        manage('check_deployment_database')
        os.execvp('gunicorn', ['gunicorn', '--config', 'deploy/gunicorn.conf.py', 'config.wsgi:application'])
    elif args.action == 'backups':
        for path in sorted(BACKUPS.glob('primary-*.tar.gz')):
            try:
                entry = path.lstat()
            except FileNotFoundError:  # 正在执行部署清理。
                continue
            if stat.S_ISREG(entry.st_mode):
                print(f'{path.name}\t{entry.st_size // 1024 // 1024} MiB')
    elif args.action == 'export':
        with backup_path(args.name).open('rb') as source:
            shutil.copyfileobj(source, sys.stdout.buffer)
    else:
        with operation_lock():
            if args.action == 'preflight':
                preflight(allow_baseline_upgrade=True)
            elif args.action == 'prepare': prepare()
            elif args.action == 'upgrade-plan': upgrade_plan()
            elif args.action == 'upgrade-preview': upgrade_plan(preview=True)
            elif args.action == 'backup': backup()
            elif args.action == 'deploy-backup':
                name = backup(deployment=True)
                if name:
                    print(name)
            elif args.action == 'finish-deploy-backup': finish_deploy_backup(args.name)
            elif args.action == 'import': import_backup(args.name)
            elif args.action == 'check-app': check_existing()
            elif args.action == 'check-migrate': check_existing(allow_pending=True, require_ready=False)
            elif args.action == 'migrate': migrate_only()
            elif args.action == 'mark-release':
                check_existing()
                write_state(CURRENT, ready=True)
            elif args.action in maintenance_actions: maintenance(args.action)
            else: restore(args.name, validate_only=args.action == 'validate-backup')


if __name__ == '__main__':
    try:
        main()
    except Exception as error:
        print(f'部署操作失败：{error}', file=sys.stderr)
        raise SystemExit(1)
