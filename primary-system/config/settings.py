"""Independent database and cookies; never reads idiom-chain's configuration."""
import os
import secrets
from pathlib import Path
from django.core.exceptions import ImproperlyConfigured

BASE_DIR = Path(__file__).resolve().parent.parent
DEBUG = os.environ.get('PRIMARY_DEBUG', '0') == '1'
PRODUCTION = os.environ.get('PRIMARY_PRODUCTION', '0') == '1'
SECRET_KEY = os.environ.get('PRIMARY_SECRET_KEY', '')
if not SECRET_KEY:
    if PRODUCTION:
        raise ImproperlyConfigured('PRIMARY_SECRET_KEY is required in production.')
    secret_file = BASE_DIR / '.local-secret'
    try:
        fd = os.open(secret_file, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    except FileExistsError:
        pass
    else:
        with os.fdopen(fd, 'w') as output:
            output.write(secrets.token_urlsafe(64))
    SECRET_KEY = secret_file.read_text().strip()

ALLOWED_HOSTS = [s.strip() for s in os.environ.get('PRIMARY_ALLOWED_HOSTS', 'localhost,127.0.0.1').split(',') if s.strip()]
INSTALLED_APPS = [
    'nova_admin', 'nova_slider_captcha',
    'config.apps.StudyAdminConfig', 'django.contrib.auth', 'django.contrib.contenttypes',
    'django.contrib.sessions', 'django.contrib.messages', 'django.contrib.staticfiles',
    'accounts', 'catalog', 'learning', 'lexicon', 'chain', 'words', 'reference_library', 'science','hanzi','poetry','geography','astronomy','arithmetic', 'idioms', 'phonetics', 'writing', 'questionbank', 'grammar', 'plurals', 'phrases', 'mathbook', 'chinesebook', 'mathformulas', 'incentives',
    'mysteries', 'humanorigins', 'historystudy', 'geographystudy', 'classical', 'mathbeauty', 'mathcamp', 'measurement',
    'heritages',
]
MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware', 'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware', 'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware', 'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
]
# Docker 镜像提供静态文件服务，本地开发仍由 runserver 处理。
if os.environ.get('PRIMARY_DOCKER') == '1':
    MIDDLEWARE.insert(1, 'whitenoise.middleware.WhiteNoiseMiddleware')
    WHITENOISE_MAX_AGE = 60
ROOT_URLCONF = 'config.urls'
TEMPLATES = [{
    'BACKEND': 'django.template.backends.django.DjangoTemplates',
    'DIRS': [BASE_DIR / 'templates'], 'APP_DIRS': True,
    'OPTIONS': {'context_processors': [
        'django.template.context_processors.request', 'django.contrib.auth.context_processors.auth',
        'django.contrib.messages.context_processors.messages', 'nova_admin.context_processors.theme',
    ]},
}]
WSGI_APPLICATION = 'config.wsgi.application'
ASGI_APPLICATION = 'config.asgi.application'
if os.environ.get('PRIMARY_DB_ENGINE', 'sqlite') == 'postgres':
    DATABASES = {'default': {
        'ENGINE': 'django.db.backends.postgresql',
        'NAME': os.environ.get('PRIMARY_DB_NAME', 'primary_system'),
        'USER': os.environ.get('PRIMARY_DB_USER', ''),
        'PASSWORD': os.environ.get('PRIMARY_DB_PASSWORD', ''),
        'HOST': os.environ.get('PRIMARY_DB_HOST', '127.0.0.1'),
        'PORT': os.environ.get('PRIMARY_DB_PORT', '5432'),
        'CONN_MAX_AGE': 0,
    }}
elif os.environ.get('PRIMARY_DB_ENGINE', 'sqlite') == 'sqlite':
    DATABASES = {'default': {
        'ENGINE': 'django.db.backends.sqlite3',
        'NAME': os.environ.get('PRIMARY_SQLITE_PATH', str(BASE_DIR / 'db.sqlite3')),
        'OPTIONS': {'timeout': 20, 'transaction_mode': 'IMMEDIATE'},
    }}
else:
    raise ImproperlyConfigured('PRIMARY_DB_ENGINE must be sqlite or postgres.')

AUTH_USER_MODEL = 'accounts.User'
# 自用家庭系统，不设密码复制度限制（长度/常见密码/全数字/与用户名相似都不拦）；
# 表单侧仍要求两次输入一致，注册页会提示忘记密码联系管理员重置。
AUTH_PASSWORD_VALIDATORS = []
LOGIN_URL = 'login'
LOGIN_REDIRECT_URL = 'home'
LOGOUT_REDIRECT_URL = 'home'
LANGUAGE_CODE = 'zh-hans'
TIME_ZONE = 'Asia/Shanghai'
USE_I18N = True
USE_TZ = True
STATIC_URL = '/static/'
STATIC_ROOT = BASE_DIR / 'staticfiles'
STATICFILES_DIRS = [BASE_DIR / 'static']
DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'
SESSION_COOKIE_NAME = 'primary_sessionid'
CSRF_COOKIE_NAME = 'primary_csrftoken'
SESSION_COOKIE_HTTPONLY = True
SESSION_COOKIE_SAMESITE = 'Lax'
SESSION_COOKIE_AGE = 86400 * 14
CSRF_TRUSTED_ORIGINS = [s.strip() for s in os.environ.get('PRIMARY_CSRF_TRUSTED_ORIGINS', '').split(',') if s.strip()]
X_FRAME_OPTIONS = 'DENY'
SECURE_CONTENT_TYPE_NOSNIFF = True
DATA_UPLOAD_MAX_MEMORY_SIZE = 256 * 1024
NOVA_ADMIN_ENABLED = True
NOVA_ADMIN_DEFAULT_MODE = 'light'
NOVA_ADMIN_BRANDING = {
    'name': '乐学堂',
    'login_background': 'admin/study-login-atlas.webp',
}
NOVA_ADMIN_LOGIN_LAYOUT = 'workspace'
NOVA_ADMIN_PRINT = False
NOVA_ADMIN_CAPTCHA_POLICY = 'always'
NOVA_SLIDER_PURPOSES = ['login']
# 导航扩展：只重排 AdminSite 已按权限过滤的应用，不新增页面或查询。
NOVA_ADMIN_NAVIGATION = True
NOVA_ADMIN_NAV_FAVORITES = True
NOVA_ADMIN_NAV_GROUPS = [
    {'key': 'catalog', 'label': '课程内容', 'icon': 'iconoir:presentation', 'apps': ['catalog']},
    {'key': 'lexicon', 'label': '基础词库', 'icon': 'lucide:database', 'apps': ['lexicon']},
    {'key': 'chain', 'label': '游戏中心', 'icon': 'lucide:link', 'apps': ['chain']},
    {'key': 'learning', 'label': '学习记录', 'icon': 'lucide:chart-line', 'apps': ['learning', 'incentives']},
    {'key': 'questionbank', 'label': '挑战题库', 'icon': 'lucide:clipboard-check', 'apps': ['questionbank']},
    {'key': 'people', 'label': '账号与权限', 'icon': 'lucide:shield-check', 'apps': ['accounts', 'auth']},
]
NOVA_ADMIN_NAV_COMMON_MODELS = ['catalog.contentitem', 'catalog.textbookbook', 'lexicon.lexicalentry', 'chain.chainword']
NOVA_ADMIN_NAV_ICONS = {
    'catalog': 'heroicons:building-library',
    'catalog.stage': 'tag', 'catalog.grade': 'tag', 'catalog.subject': 'tag',
    'catalog.textbookedition': 'tabler:building-bank',
    'catalog.textbook': 'heroicons:document-text',
    'catalog.module': 'lucide:package',
    'catalog.textbookbook': 'bootstrap:box-seam',
    'catalog.unit': 'heroicons:document-duplicate',
    'catalog.contentitem': 'lucide:file-text',
    'catalog.placement': 'lucide:link',
    'lexicon': 'heroicons:circle-stack',
    'lexicon.lexiconsource': 'lucide:landmark',
    'lexicon.sourcerelease': 'heroicons:arrow-path',
    'lexicon.lexicalentry': 'tabler:file-text',
    'lexicon.sense': 'lucide:message-square',
    'lexicon.pronunciation': 'lucide:headset',
    'lexicon.sourcebinding': 'lucide:link',
    'lexicon.sourcerecord': 'lucide:database',
    'lexicon.entryform': 'lucide:copy',
    'lexicon.contententrylink': 'heroicons:link',
    'lexicon.entrymatch': 'heroicons:document-duplicate',
    'lexicon.lexiconaudit': 'lucide:clipboard-list',
    'lexicon.chinesesenseversion': 'heroicons:document-duplicate',
    'lexicon.chinesereview': 'lucide:clipboard-check',
    'lexicon.contentlinkselection': 'bootstrap:list-check',
    'chain': 'bootstrap:diagram-3',
    'chain.chainword': 'tabler:link',
    'chain.gameround': 'lucide:refresh-cw',
    'learning': 'tabler:chart-line',
    'learning.progress': 'heroicons:chart-bar',
    'incentives': 'lucide:badge-check',
    'incentives.badgeaward': 'tabler:rosette-discount-check',
    'incentives.checkin': 'lucide:calendar',
    'incentives.pointevent': 'lucide:receipt-text',
    'incentives.redemption': 'lucide:ticket',
    'incentives.rewarditem': 'lucide:shopping-bag',
    'questionbank': 'lucide:clipboard-list',
    'questionbank.question': 'iconoir:help-square',
    'questionbank.answerrecord': 'iconoir:page-edit',
    'questionbank.importreceipt': 'lucide:upload',
    'words': 'heroicons:chat-bubble-left-right',
    'words.scenario': 'lucide:map-pin',
    'words.scenarioword': 'lucide:message-square',
    'words.learningtarget': 'heroicons:viewfinder-circle',
    'words.targetchineseadoption': 'lucide:clipboard-check',
    'words.wordprogress': 'lucide:chart-line',
    'writing': 'lucide:pencil',
    'writing.writingdraft': 'iconoir:page-edit',
    'accounts': 'lucide:users',
    'accounts.user': 'lucide:user',
    'auth': 'lucide:shield-check',
    'auth.group': 'iconoir:group',
}
NOVA_ADMIN_NAV_BADGE_PROVIDER = 'config.admin_navigation.badges'
if PRODUCTION:
    if DEBUG or len(SECRET_KEY) < 50 or not ALLOWED_HOSTS or any('*' in host for host in ALLOWED_HOSTS):
        raise ImproperlyConfigured('Production requires DEBUG=0, a strong secret and explicit hosts.')
    for setting, default in [('PRIMARY_HTTPS', '1'), ('PRIMARY_TRUST_PROXY', '0')]:
        if os.environ.get(setting, default) not in {'0', '1'}:
            raise ImproperlyConfigured(f'{setting} must be 0 or 1.')
    https = os.environ.get('PRIMARY_HTTPS', '1') == '1'
    SESSION_COOKIE_SECURE = https
    CSRF_COOKIE_SECURE = https
    SECURE_SSL_REDIRECT = https
    SECURE_HSTS_SECONDS = 31536000 if https else 0
    # 仅为容器内健康探针放行；此端点不读写会话、不返回业务数据。
    SECURE_REDIRECT_EXEMPT = [r'^healthz/$']
    if os.environ.get('PRIMARY_TRUST_PROXY', '0') == '1':
        SECURE_PROXY_SSL_HEADER = ('HTTP_X_FORWARDED_PROTO', 'https')

# Privately managed reference sources; never served as static/media wholesale.
REFERENCE_ARCHIVE_ROOT = BASE_DIR / 'data' / 'reference-archives'
REFERENCE_STORAGE_ROOT = Path(os.environ.get('PRIMARY_REFERENCE_ROOT', str(BASE_DIR / '.reference-assets')))
FEIHUALING_INDEX_ROOT = Path(os.environ.get('PRIMARY_FEIHUALING_INDEX_ROOT', str(BASE_DIR / '.feihualing-cache')))
