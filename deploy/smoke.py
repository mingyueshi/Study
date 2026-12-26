"""Real Docker rehearsal in a unique project, loopback port and disposable volumes."""
import json
from http.cookies import SimpleCookie
import os
from pathlib import Path
import socket
import subprocess
import tarfile
import tempfile
import urllib.error
import urllib.request
import urllib.parse
from uuid import uuid4

from runtime import (BASELINE_UPGRADE_SOURCES, ENGLISH_UNIT6_BASELINE, ENGLISH_WORD_MARKS_BASELINE,
                     HERITAGE_ANSWERS_BASELINE, STUDY_RECORDS_BASELINE, UPGRADES, digest)
from config.baseline_upgrades import data_changes

ROOT = Path(__file__).resolve().parent.parent


def added_rows_script(source):
    """在应用容器里按发布包和升级记录列出 source 之后新增的行。"""
    return f"""
import json
import uuid
from django.conf import settings
from django.db import connection, transaction
from config.base_data import read_manifest
from config.baseline_upgrades import data_changes, load_history
from config import wiktionary_upgrade as wiki
manifest = read_manifest(settings.BASE_DIR / 'data/baseline')
added = data_changes({source!r}, manifest['digest'], load_history())
switch = {source!r} == wiki.ORIGINAL_BASELINE and wiki.CORRECTED in added.get('lexicon_sourcerelease', set())
"""


def remove_added(source):
    return added_rows_script(source) + """
removed = {}
with transaction.atomic():
    with connection.cursor() as cursor:
        # 新增行之间的外键在发布包里延迟到事务末尾检查，移除时同样整体延迟。
        cursor.execute('SET CONSTRAINTS ALL DEFERRED')
        if switch:
            cursor.execute('UPDATE lexicon_lexiconsource SET active_release_id=%s WHERE id=%s AND active_release_id=%s',
                           [uuid.UUID(wiki.PREVIOUS), wiki.SOURCE_ID, uuid.UUID(wiki.CORRECTED)])
            assert cursor.rowcount == 1
        for table in reversed(manifest['tables']):
            keys = added.get(table['name'])
            if keys:
                column = next(c[0] for c in table['columns'] if c[3])
                cursor.execute('SELECT data_type FROM information_schema.columns WHERE table_name = %s AND column_name = %s',
                               [table['name'], column])
                kind = cursor.fetchone()[0]
                # 发布包沿用 SQLite 的写法：UUID 不带连字符，整数主键是数字。按数据库里的列类型传值。
                values = [uuid.UUID(k) if kind == 'uuid' else int(k) if kind in ('integer', 'bigint') else str(k) for k in keys]
                cursor.execute(f'DELETE FROM {connection.ops.quote_name(table["name"])} '
                               f'WHERE {connection.ops.quote_name(column)} = ANY(%s)', [values])
                removed[table['name']] = cursor.rowcount
        cursor.execute('SET CONSTRAINTS ALL IMMEDIATE')
print(json.dumps(removed, sort_keys=True))
"""


def check_added(source):
    return added_rows_script(source) + """
with connection.cursor() as cursor:
    if switch:
        cursor.execute('SELECT active_release_id, public_allowed FROM lexicon_lexiconsource WHERE id=%s', [wiki.SOURCE_ID])
        assert cursor.fetchone() == (uuid.UUID(wiki.CORRECTED), False)
    for table in manifest['tables']:
        if table['name'] in added:
            cursor.execute(f'SELECT count(*) FROM {connection.ops.quote_name(table["name"])}')
            assert cursor.fetchone()[0] == table['rows'], table['name']
print(len(added))
"""

UNIT6_CHECK = """
from catalog.models import Unit
unit = Unit.objects.get(textbook_book__code='primary-english-first', code='4a-u6')
cards = list(unit.placements.filter(item__kind='word').select_related('item').order_by('order'))
assert [p.order for p in cards] == list(range(26))
assert [p.item.title for p in cards[21:]] == ['right', 'sports centre', 'girl', 'walk', 'aunt']
assert all(p.item.source_key == 'primary:english:4a-u6:4a-u6:' + p.item.title and p.item.status == 'published'
           for p in cards[21:])
straight = next(p.item for p in cards if p.item.title == 'straight')
hint, = [section for section in straight.sections if section['title'] == '记忆提示']
assert hint['text'] == straight.source_payload['memo'] == 'straight 中的 ai 读 /eɪ/，gh 不发音。整个词读 /streɪt/。'
print([p.item_id.hex for p in cards])
"""


def run(*args, **kwargs):
    try:
        return subprocess.run(args, cwd=ROOT, check=True, text=True, **kwargs)
    except subprocess.CalledProcessError as error:
        if kwargs.get('capture_output'):
            print(error.stdout or '', flush=True)
            print(error.stderr or '', flush=True)
        raise


def main():
    image_digest = digest()
    previous_digests = BASELINE_UPGRADE_SOURCES[image_digest]
    if image_digest == ENGLISH_UNIT6_BASELINE:
        assert STUDY_RECORDS_BASELINE in previous_digests, '第六单元教材必须能从站点原有版本升级'
    project = 'primary-smoke-' + uuid4().hex[:8]
    with socket.socket() as sock:
        sock.bind(('127.0.0.1', 0))
        port = sock.getsockname()[1]
    with tempfile.TemporaryDirectory(prefix='primary-docker-test-') as scratch:
        envfile = Path(scratch) / '.env.production'

        # 宿主机环境变量优先于 --env-file，强制所有命令使用本次随机项目和回环端口。
        release_env = {**os.environ, 'XDG_STATE_HOME': scratch, 'COMPOSE_PROJECT_NAME': project,
                       'PRIMARY_PORT': str(port), 'PRIMARY_BIND': '127.0.0.1'}

        def make(target, *args, **kwargs):
            return run('make', target, f'ENV_FILE={envfile}', *args, env=release_env, **kwargs)

        make('env', 'DOMAIN=study.test')
        envfile.write_text(envfile.read_text().replace('COMPOSE_PROJECT_NAME=primary-system',
                          f'COMPOSE_PROJECT_NAME={project}').replace('PRIMARY_PORT=8012', f'PRIMARY_PORT={port}'))
        compose_env = {**release_env, 'PRIMARY_ENV_FILE': str(envfile)}

        def compose(*args, **kwargs):
            return run('docker', 'compose', '--env-file', str(envfile), '-f', 'compose.yaml',
                       *args, env=compose_env, **kwargs)

        def shell(code):
            return compose('exec', '-T', 'app', 'python', 'manage.py', 'shell', '-c', code,
                           capture_output=True).stdout

        def request(path, *, forwarded=True, host='localhost'):
            headers = {'Host': host}
            if forwarded:
                headers['X-Forwarded-Proto'] = 'https'
            req = urllib.request.Request(f'http://127.0.0.1:{port}{path}', headers=headers)
            return urllib.request.urlopen(req, timeout=30)

        try:
            make('deploy')
            unit6_ids = shell(UNIT6_CHECK).splitlines()[-1] if image_digest == ENGLISH_UNIT6_BASELINE else None
            # 只在本次临时 PostgreSQL 集群的新测试库运行；不更改应用角色权限。
            compose('run', '--rm', '--no-deps', '-T', 'ops', 'python', '-c', """
import os
import subprocess
env = {**os.environ, 'PRIMARY_DB_USER': 'postgres',
       'PRIMARY_DB_PASSWORD': os.environ['PRIMARY_PG_ADMIN_PASSWORD'], 'PRIMARY_HTTPS': '0'}
subprocess.run(['python', 'manage.py', 'test', 'learning.tests.ConcurrentProgressTests',
                'words.test_targets.TargetConcurrencyTests', 'incentives.tests.ConcurrentRecordEventTests',
                '--noinput'], env=env, check=True)
""")
            container = compose('ps', '-q', 'db', capture_output=True).stdout.strip()
            bindings = json.loads(run('docker', 'inspect', '--format', '{{json .HostConfig.PortBindings}}',
                                      container, capture_output=True).stdout)
            assert not bindings, '数据库不应向宿主机发布端口'
            for path in ['/', '/accounts/login/', '/admin/login/', '/dictionary/?q=山',
                         '/references/', '/poetry/feihualing/', '/mathbook/',
                         '/history/timeline/timeline.html', '/static/platform.css',
                         '/static/icons/book.svg', '/static/admin/css/base.css']:
                # 非 ASCII 查询字符由 urlopen 调用方编码。
                path = path.replace('山', '%E5%B1%B1')
                with request(path) as response:
                    assert response.status == 200, path
                    assert response.read(), path
                print('HTTP 通过：' + path, flush=True)
            with request('/healthz/', forwarded=False) as response:
                assert json.load(response) == {'status': 'ok'}
            try:
                request('/healthz/', host='untrusted.invalid')
                raise AssertionError('非法 Host 未被拒绝')
            except urllib.error.HTTPError as error:
                assert error.code == 400
            no_redirect = urllib.request.build_opener(NoRedirect)
            try:
                no_redirect.open(f'http://127.0.0.1:{port}/')
                raise AssertionError('HTTP 未跳转 HTTPS')
            except urllib.error.HTTPError as error:
                assert error.code == 301
            shell("""
import os
from django.db import connection
from django.contrib.auth import get_user_model
from django.test import Client
from catalog.models import ContentItem
from learning.models import Progress
from catalog.models import Stage
assert connection.vendor == 'postgresql'
assert 'PRIMARY_PG_ADMIN_PASSWORD' not in os.environ
assert 'POSTGRES_PASSWORD' not in os.environ
with connection.cursor() as cursor:
    cursor.execute('SELECT rolsuper, rolcreatedb, rolcreaterole FROM pg_roles WHERE rolname=current_user')
    assert cursor.fetchone() == (False, False, False)
maximum = Stage.objects.order_by('-pk').first().pk
extra = Stage.objects.create(code='deployment-sequence-test', name='序列测试')
assert extra.pk > maximum
extra.delete()
assert not get_user_model().objects.exists(), '不应创建默认用户'
user = get_user_model().objects.create_user('deploy_learner', password='local-smoke-password')
client = Client(enforce_csrf_checks=True, HTTP_HOST='localhost')
page = client.get('/accounts/login/', secure=True)
token = client.cookies['primary_csrftoken'].value
response = client.post('/accounts/login/', {'username': user.username, 'password': 'local-smoke-password', 'csrfmiddlewaretoken': token}, secure=True, HTTP_REFERER='https://localhost/accounts/login/')
assert response.status_code == 302
assert client.cookies['primary_sessionid']['secure']
assert client.get('/me/', secure=True).status_code == 200
straight = ContentItem.objects.get(source_key='primary:english:4a-u6:4a-u6:straight')
Progress.objects.create(user=user, item=straight, status='mastered', note='部署更新保留学习记录', revision=7)
""")
            # 通过真正的 Gunicorn HTTP 入口检查代理协议、CSRF 和登录 Cookie。
            with request('/accounts/login/') as response:
                csrf = SimpleCookie(response.headers['Set-Cookie'])['primary_csrftoken'].value
            login = urllib.request.Request(f'http://127.0.0.1:{port}/accounts/login/',
                data=urllib.parse.urlencode({'username': 'deploy_learner',
                    'password': 'local-smoke-password', 'csrfmiddlewaretoken': csrf}).encode(),
                headers={'Host': 'localhost', 'X-Forwarded-Proto': 'https',
                    'Referer': 'https://localhost/accounts/login/',
                    'Cookie': 'primary_csrftoken=' + csrf})
            try:
                no_redirect.open(login, timeout=30)
                raise AssertionError('登录未跳转')
            except urllib.error.HTTPError as response:
                assert response.code == 302
                cookies = SimpleCookie('\n'.join(response.headers.get_all('Set-Cookie')))
                assert cookies['primary_sessionid']['secure']
                session = cookies['primary_sessionid'].value
            profile = urllib.request.Request(f'http://127.0.0.1:{port}/me/', headers={
                'Host': 'localhost', 'X-Forwarded-Proto': 'https', 'Cookie': 'primary_sessionid=' + session})
            with no_redirect.open(profile, timeout=30) as response:
                assert response.status == 200
            def container_id(service):
                return compose('ps', '-q', service, capture_output=True).stdout.strip()

            def backups():
                return make('backups', capture_output=True).stdout

            db_id, app_id = container_id('db'), container_id('app')
            before = backups()
            make('rewards-preview')
            assert backups() == before
            shell('from incentives.models import RewardItem; assert RewardItem.objects.count() == 0')
            make('rewards-import')
            shell('from incentives.models import RewardItem; assert RewardItem.objects.count() == 22')
            make('questions-import')
            make('permissions-sync')
            make('index-rebuild')
            assert container_id('app') == app_id
            before = backups()
            make('update-app', 'PULL=0')
            assert backups() == before, '快速应用更新不应生成全量备份'
            assert container_id('app') != app_id
            assert container_id('db') == db_id, '快捷命令不能重建数据库容器'
            make('apply')
            # 普通 restart 不加载修改后的环境；reload-config 才让环境生效。
            envfile.write_text(envfile.read_text().replace('PRIMARY_HTTPS=1', 'PRIMARY_HTTPS=0'))
            app_id = container_id('app')
            make('restart')
            assert container_id('app') == app_id
            shell('from django.conf import settings; assert settings.SECURE_SSL_REDIRECT')
            make('reload-config')
            shell('from django.conf import settings; assert not settings.SECURE_SSL_REDIRECT')
            envfile.write_text(envfile.read_text().replace('PRIMARY_HTTPS=0', 'PRIMARY_HTTPS=1'))
            make('reload-config')
            # 只在本次独立测试库实际退回旧结构，保留完整的迁移依赖关系。
            compose('exec', '-T', 'app', 'python', 'manage.py', 'migrate', 'incentives', '0003', '--noinput')
            app_id = container_id('app')
            try:
                make('apply', capture_output=True)
                raise AssertionError('待执行迁移未阻止快速更新')
            except subprocess.CalledProcessError as exc:
                assert '数据库有待执行迁移' in exc.stderr
            assert container_id('app') == app_id
            with request('/healthz/') as response:
                assert response.status == 200
            make('db-migrate')
            assert container_id('db') == db_id
            shell("from learning.models import Progress; assert Progress.objects.get(user__username='deploy_learner').revision == 7")
            print('快捷场景通过：更新应用、启用镜像、配置生效、待迁移拦截及迁移、兑换/题库/权限/索引单项维护；数据库容器保持不变。', flush=True)

            backup_digest = image_digest
            added = {}
            if previous_digests:
                previous_schema = {
                    ENGLISH_WORD_MARKS_BASELINE: ('learning', '0002'),
                    HERITAGE_ANSWERS_BASELINE: ('heritages', 'zero'),
                }.get(image_digest)
                if previous_schema:
                    # 只在独立演练库退回旧结构，备份含待执行迁移和真实学习记录。
                    compose('exec', '-T', 'app', 'python', 'manage.py', 'migrate', *previous_schema, '--noinput')
                backup_digest = STUDY_RECORDS_BASELINE if unit6_ids is not None else previous_digests[0]
                added = data_changes(backup_digest, image_digest, UPGRADES)
                if unit6_ids is not None:
                    # 只在本次独立演练库复现旧教材。保留 straight 的学习记录，更新与恢复都必须补齐教材。
                    shell(UNIT6_CHECK + """
from django.db import transaction
from catalog.models import ContentItem
with transaction.atomic():
    added = [p.item_id for p in cards[21:]]
    placements, _ = unit.placements.filter(item_id__in=added).delete()
    items, _ = ContentItem.objects.filter(pk__in=added).delete()
    assert placements == items == 5
    hint['text'] = straight.source_payload['memo'] = 'straight 中的 igh 读 /aɪ/，整词不要逐字母拼读。'
    ContentItem.objects.filter(pk=straight.pk).update(sections=straight.sections, source_payload=straight.source_payload)
    assert unit.placements.filter(item__kind='word').count() == 21
""")
                if added:
                    # 只在本次独立演练库移除新版本新增的行；更新与恢复都必须按升级记录原样补齐。
                    removed = json.loads(shell(remove_added(backup_digest)).splitlines()[-1])
                    assert removed == {name: len(keys) for name, keys in added.items()}, '移除的新增行数量与升级记录不符'
                shell(f"""
import json
from pathlib import Path
path = Path('/data/current/deployment.json')
state = json.loads(path.read_text())
state['baseline_digest'] = {backup_digest!r}
path.write_text(json.dumps(state))
""")
            make('backup')
            backup_output = make('backups', capture_output=True).stdout
            backup = [line.split()[0] for line in backup_output.splitlines() if line.startswith('primary-')][-1]
            make('backup-export', f'BACKUP={backup}', f'DEST={Path(scratch) / backup}')
            assert (Path(scratch) / backup).stat().st_size > 0
            with tarfile.open(Path(scratch) / backup, 'r:gz') as archive:
                state = json.load(archive.extractfile('current/deployment.json'))
                assert state['database'] == 'postgresql'
                assert state['baseline_digest'] == backup_digest
                assert archive.getmember('current/database.dump').size > 0
            imported = Path(scratch) / ('primary-import-' + uuid4().hex[:8] + '.tar.gz')
            (Path(scratch) / backup).rename(imported)
            make('backup-import', f'FILE={imported}')
            backup = imported.name
            imported.unlink()
            app_id = container_id('app')
            if added:
                before = backups()
                preview = make('prod-upgrade-plan', capture_output=True).stdout
                assert '基础数据合计' in preview and container_id('app') == app_id and backups() == before
            # 有待补齐的基础数据时走专用入口：先列计划，再按完整更新的顺序备份和写入。
            make('prod-upgrade' if added else 'update', 'PULL=0')
            assert container_id('app') != app_id and container_id('db') == db_id
            published = run('docker', 'image', 'inspect', '--format', '{{.Id}}', f'{project}:local',
                            capture_output=True).stdout.strip()
            active = run('docker', 'container', 'inspect', '--format', '{{.Image}}', container_id('app'),
                         capture_output=True).stdout.strip()
            assert active == published, '完整更新未启用本次构建的镜像'
            shell("from pathlib import Path; assert any(p.read_text() == 'deploy-ready' for p in Path('/backups').glob('*.origin'))")
            check = """
from accounts.models import User
from learning.models import Progress
assert User.objects.filter(username='deploy_learner').count() == 1
p = Progress.objects.get(user__username='deploy_learner', item__source_key='primary:english:4a-u6:4a-u6:straight')
assert (p.status, p.note, p.revision) == ('mastered', '部署更新保留学习记录', 7)
"""
            def check_upgrade():
                shell(check)
                if unit6_ids is not None:
                    assert shell(UNIT6_CHECK).splitlines()[-1] == unit6_ids, '升级前后教材词卡身份或顺序变化'
                if added:
                    assert shell(check_added(backup_digest)).splitlines()[-1] == str(len(added)), '升级后新增数据表的行数与发布包不符'

            check_upgrade()
            shell(f"""
import json
from pathlib import Path
state = json.loads(Path('/data/current/deployment.json').read_text())
assert state['ready'] and state['baseline_digest'] == {image_digest!r}
""")
            if added:
                # 没有待升级时专用入口在停应用和备份之前退出，容器与备份列表保持不变。
                app_id, before = container_id('app'), backups()
                try:
                    make('prod-upgrade', 'PULL=0', capture_output=True)
                    raise AssertionError('没有待升级的基础包时 prod-upgrade 应当退出')
                except subprocess.CalledProcessError as exc:
                    assert '没有待执行的基础包升级' in exc.stdout + exc.stderr
                assert container_id('app') == app_id, 'prod-upgrade 无事可做时不得替换应用'
                assert backups() == before, 'prod-upgrade 无事可做时不得生成备份'
            shell("from learning.models import Progress; Progress.objects.filter(user__username='deploy_learner').update(note='恢复前的修改')")
            make('restore', f'BACKUP={backup}')
            check_upgrade()
            make('down')
            make('start')
            check_upgrade()
            make('stop')
            make('start')
            make('restart')
            make('check-deploy')
            with request('/static/platform.css') as response:
                assert response.status == 200
            print('PostgreSQL Docker 完整演练通过：全量内容导入、普通数据库账号、自增序列、登录、静态资源、更新保留记录、'
                  + ('移除新增数据后经 prod-upgrade 补齐、旧备份恢复时补齐、' if added else '')
                  + 'pg_dump 导出、pg_restore 恢复、容器重建。', flush=True)
        finally:
            # 只删除本次随机项目的卷和镜像；日常服务和其他 Docker 资源不受影响。
            compose('down', '--volumes', '--remove-orphans')
            tags = run('docker', 'image', 'ls', '--filter', f'reference={project}:deploy-success-*',
                       '--format', '{{.Repository}}:{{.Tag}}', capture_output=True).stdout.splitlines()
            for tag in [*tags, f'{project}:local']:
                subprocess.run(['docker', 'image', 'rm', '--no-prune', tag], cwd=ROOT, check=False)


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


if __name__ == '__main__':
    main()
