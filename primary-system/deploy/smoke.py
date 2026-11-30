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

from runtime import BASELINE_UPGRADE_SOURCES, ENGLISH_WORD_MARKS_BASELINE, HERITAGE_ANSWERS_BASELINE, digest

ROOT = Path(__file__).resolve().parent.parent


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
    project = 'primary-smoke-' + uuid4().hex[:8]
    with socket.socket() as sock:
        sock.bind(('127.0.0.1', 0))
        port = sock.getsockname()[1]
    with tempfile.TemporaryDirectory(prefix='primary-docker-test-') as scratch:
        envfile = Path(scratch) / '.env.production'

        release_env = {**os.environ, 'XDG_STATE_HOME': scratch}

        def make(target, *args, **kwargs):
            return run('make', target, f'ENV_FILE={envfile}', *args, env=release_env, **kwargs)

        make('env', 'DOMAIN=study.test')
        envfile.write_text(envfile.read_text().replace('COMPOSE_PROJECT_NAME=primary-system',
                          f'COMPOSE_PROJECT_NAME={project}').replace('PRIMARY_PORT=8012', f'PRIMARY_PORT={port}'))
        compose_env = {**os.environ, 'PRIMARY_ENV_FILE': str(envfile)}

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
Progress.objects.create(user=user, item=ContentItem.objects.first(), status='mastered', note='部署更新保留学习记录', revision=7)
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
            # 本次独立测试库中制造待执行的 choices 迁移，验证先拒绝快速替换，再单独迁移。
            shell("from django.db import connection; from django.db.migrations.recorder import MigrationRecorder; MigrationRecorder(connection).record_unapplied('incentives', '0003_entertainment_category')")
            app_id = container_id('app')
            try:
                make('apply', capture_output=True)
                raise AssertionError('待执行迁移未阻止快速更新')
            except subprocess.CalledProcessError:
                pass
            assert container_id('app') == app_id
            with request('/healthz/') as response:
                assert response.status == 200
            make('db-migrate')
            assert container_id('db') == db_id
            shell("from learning.models import Progress; assert Progress.objects.get(user__username='deploy_learner').revision == 7")
            print('快捷场景通过：更新应用、启用镜像、配置生效、待迁移拦截及迁移、兑换/题库/权限/索引单项维护；数据库容器保持不变。', flush=True)

            backup_digest = image_digest
            if previous_digests:
                previous_schema = {
                    ENGLISH_WORD_MARKS_BASELINE: ('learning', '0002'),
                    HERITAGE_ANSWERS_BASELINE: ('heritages', 'zero'),
                }.get(image_digest)
                if previous_schema:
                    # 只在独立演练库退回旧结构，备份含待执行迁移和真实学习记录。
                    compose('exec', '-T', 'app', 'python', 'manage.py', 'migrate', *previous_schema, '--noinput')
                backup_digest = previous_digests[0]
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
            make('update', 'PULL=0')
            check = """
from accounts.models import User
from learning.models import Progress
assert User.objects.filter(username='deploy_learner').count() == 1
p = Progress.objects.get(user__username='deploy_learner')
assert (p.status, p.note, p.revision) == ('mastered', '部署更新保留学习记录', 7)
"""
            shell(check)
            shell(f"""
import json
from pathlib import Path
state = json.loads(Path('/data/current/deployment.json').read_text())
assert state['ready'] and state['baseline_digest'] == {image_digest!r}
""")
            shell("from learning.models import Progress; Progress.objects.filter(user__username='deploy_learner').update(note='恢复前的修改')")
            make('restore', f'BACKUP={backup}')
            shell(check)
            make('down')
            make('start')
            shell(check)
            make('stop')
            make('start')
            make('restart')
            make('check-deploy')
            with request('/static/platform.css') as response:
                assert response.status == 200
            print('PostgreSQL Docker 完整演练通过：全量内容导入、普通数据库账号、自增序列、登录、静态资源、更新保留记录、pg_dump 导出、pg_restore 恢复、容器重建。', flush=True)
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
