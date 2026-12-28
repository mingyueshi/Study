# Docker 部署与日常维护

本方案面向单台服务器：已有 Nginx／宝塔负责域名、证书和 HTTPS，转发到 `127.0.0.1:8012`；应用容器使用 Gunicorn、WhiteNoise，数据库运行在独立的 **PostgreSQL 16 Docker 容器**中。数据库仅在 Compose 内网提供 5432，不向宿主机发布端口。部署文件、内容包及素材随仓库一起发布。下列命令均在仓库根目录执行。

从旧目录布局升级时，先在仓库根目录执行 `git pull --ff-only`。将原 `primary-system/.env.production` 移到根目录，沿用原有的 Compose 项目名和凭据，再从根目录运行 `make update PULL=0`。使用外部 `ENV_FILE` 的部署继续指定原文件。

## 首次部署

服务器需安装 Docker Engine（启用默认的 BuildKit 构建器）、Docker Compose v2.20+ 和 GNU Make。首次构建需访问 Python／PostgreSQL 镜像、Debian／PostgreSQL 软件源、PyPI 与 requirements 中固定提交的两个 GitHub 依赖；初始化学习内容不访问外网。无需宿主机 Python、Node 或 PostgreSQL。

```sh
make deploy DOMAIN=study.example.com
make admin
```

将 `study.example.com` 替换成自己的域名。`make deploy` 自动创建权限为 0600 的 `.env.production`，分别生成 Django 密钥、应用数据库密码和数据库管理密码。已有配置只补充缺少的 PostgreSQL 字段，不更换已有密钥、密码或域名。需要预先调整配置时先运行 `make env DOMAIN=study.example.com`，编辑后再 `make deploy`。

部署流程：构建镜像及静态资源 → 等待数据库健康 → 校验配置 → 停应用 → 备份已有数据 → 初始化或升级 → 构建飞花令索引 → 启动 → 等待健康检查。只有最后检查通过才显示「部署完成」。首次需解压和恢复约 250 万行基础内容，通常比以后更新耗时更长。磁盘应同时容纳镜像、数据库、WAL 日志、私有资料、备份及恢复时的临时副本，建议至少预留 20 GiB 可用空间，之后按备份增长扩容。

新卷使用项目发布的基础包，不会带入开发机的账号、学习历史或人工修订，也不创建默认账号。管理账号通过 `make admin` 创建，普通学习账号可以从注册页创建。已有线上库只合并经验证的增量，不全量重导基础包，也不调用 `bootstrap.py --refresh-data`。

首次初始化在独立的临时 PostgreSQL 数据库中，通过 Django 创建基础包声明的历史结构，将发布包的 JSONL 导入 PostgreSQL。导入按历史模型转换 UUID、布尔、JSON 和 UTC 时间，逐表读回核对语义摘要与行数，验证外键并重置自增序列，再正常应用后续迁移。完成后切换数据库和资料目录；失败不会把半成品标记为可用。发布包仍保持原始摘要，不伪造迁移记录或对已有库执行向后迁移。

## Nginx／宝塔

为域名申请并配置证书，启用 HTTP → HTTPS 跳转。将以下规则放入该域名的 HTTPS `server` 块；完整片段见 [nginx.conf.example](../deploy/nginx.conf.example)。

```nginx
location / {
    proxy_pass http://127.0.0.1:8012;
    proxy_http_version 1.1;
    proxy_set_header Host $host;
    proxy_set_header X-Real-IP $remote_addr;
    proxy_set_header X-Forwarded-For $remote_addr;
    proxy_set_header X-Forwarded-Proto $scheme;
    proxy_set_header Connection "";
    proxy_set_header Upgrade "";
    proxy_connect_timeout 5s;
    proxy_send_timeout 60s;
    proxy_read_timeout 90s;
    proxy_redirect off;
    proxy_intercept_errors off;
    proxy_cache off;
}
```

宝塔若已有匹配 CSS、JS、图片的正则 `location`，关闭这些规则或改为同样转发，避免它们绕过应用而产生 404。容器会提供 `/static/` 下的全部资源，无需在宿主机重复执行 `collectstatic`。私有资料不会作为静态目录公开。

`study.shimingyue.com` 使用宝塔时，可直接采用 [完整站点配置](../deploy/nginx-baota.conf.example)，替换「网站 → 设置 → 配置文件」中的整个站点配置，而不是粘到单条反向代理规则中。它保留宝塔证书及验证 include，使用 TLS 1.2／1.3、到应用的连接复用和较短的代理超时；普通 HTTP 请求以 308 跳转并保留路径、查询参数与请求方法，`/.well-known/` 留给证书文件验证。已有 `http2 on` 配置可继续使用；不同域名须同步更改文件中的域名及路径。

完整示例不使用 `location ^~ /`，让隐藏文件、配置文件及备份的正则拦截生效。移除无用的 `proxy_cache_path`（单有这一行并不表示已经缓存页面），并显式关闭代理缓存；登录、积分、学习记录和私有资料仍由应用鉴权。对 `/static/` 下的文本资源启用 gzip，保留 WhiteNoise 的缓存与条件请求头，不强制给没有内容哈希的资源设置一年缓存。HSTS 由入口统一输出，隐藏应用的重复同名头。当前应用没有 WebSocket，不依赖额外的 `$connection_upgrade` 映射。

多音字页 `/hanzi/polyphones/`、诗词目录 `/poetry/` 和数字编号的诗词详情页仅对不带 Cookie、Authorization 和非空 `study_return` 的 GET、HEAD 启用 gzip。扩展到其他域名时，确保 http 层的 map 变量和 upstream 名称唯一。

Study 全站禁止爬取。宝塔完整配置在 HTTP 和 HTTPS 上直接提供 `/robots.txt`，对 `User-agent: *` 声明 `Disallow: /`。除该文件和证书验证路径外，入口对匹配 `$study_crawler` 的搜索、AI、预览和自动化客户端以及空 User-Agent 返回 403，覆盖页面、静态文件和接口。Django 容器内的健康探测不经过公网入口。普通访客仍可访问，伪装成普通浏览器的抓取可能无法识别。发布后核对 robots.txt 正文、正常浏览器与爬虫的状态码。设备或浏览器名称如 CUBOT、SogouMobileBrowser 和 YandexBrowser 不应单独触发拦截，含爬虫标识的混合请求仍需拒绝。

应用前先备份原站点配置，再替换并检查：

```sh
/www/server/nginx/sbin/nginx -t && /www/server/nginx/sbin/nginx -s reload
```

只改宿主机 Nginx 配置无需执行 `make deploy`、重建镜像或重启应用。实际服务器上的 `extension/*.conf` 和证书验证 include 仍由宝塔管理；检查其中没有重复 location、旧的静态文件规则或单独启用的代理缓存。后续通过宝塔反向代理编辑器重新生成规则时，也要核对这些设置。

以上示例面向直接接收公网请求的单层代理，覆盖 `X-Forwarded-For` 和 `X-Forwarded-Proto`，不直接透传客户端的同名请求头。前方另有 CDN／负载均衡时，应先配置可信来源的 Real IP 规则，再使用解析后的客户端地址。默认仅绑定同机回环地址，不需要开放服务器 8012 防火墙端口。代理运行在另一台机器或另一个 Docker 网络时，需要自行配置可信内网连接并限制后端来源；不能一边公开后端端口，一边信任任意请求的代理头。

上线后访问 `https://自己的域名/` 和 `/admin/`。`/healthz/` 返回最小数据库就绪结果，正常为 200，数据库异常为 503；应用允许对该路径进行容器内部 HTTP 探测，宝塔完整示例的公网入口仍跳转 HTTPS。

### 站点日志轮转

[宿主机 logrotate 样例](../deploy/study-nginx.logrotate)只管理本站访问和错误日志。默认每日检查，非空文件保留 14 代，超过 128 MiB 时在下次检查提前轮转。该阈值不会持续监控文件。最新一代延迟到下次实际轮换时压缩，需为当前日志和未压缩的上一代预留空间。既有手工归档不参与轮转。

安装前确认宝塔面板和系统未重复管理这两份日志。核实日志目录及两个非空日志归 www 用户和组所有，属主可读写，宿主机的 PID 文件和 Nginx 路径与样例一致。先在目标环境单独用 `logrotate -d` 检查样例，另行批准后才可放入 `/etc/logrotate.d/`。配置文件应由 root 持有，不授予组或其他用户写权限。使用原有每日任务，不另外设清理任务。无须重载站点配置。

轮换前校验主进程、二进制和文件句柄，轮换后再核对旧文件句柄并发送 USR1 重开日志。新文件归 www 所有，权限 0600。核收时确认新请求写入新文件，旧文件不再增长，并复核后续压缩归档。流程失败时先检查日志句柄，特别注意轮换后重开失败的情况。停用该单条规则，不覆盖新日志或删除旧日志；修复实际写入路径后再恢复轮转。

## 配置

| 配置 | 默认值或用途 |
| --- | --- |
| `COMPOSE_PROJECT_NAME` | `primary-system`；决定容器、网络和卷名称，上线后保持不变 |
| `PRIMARY_SECRET_KEY` | 自动生成，不应在更新时重建；另行安全备份配置文件 |
| `PRIMARY_DB_NAME` / `PRIMARY_DB_USER` | `primary_system` / `primary_app`；首次部署后保持不变 |
| `PRIMARY_DB_PASSWORD` | 应用数据库账号随机密码；账号无超级用户、建库和建角色权限 |
| `PRIMARY_PG_ADMIN_PASSWORD` | 数据库管理随机密码，仅数据库和临时维护容器接收，应用容器不接收 |
| `PRIMARY_ALLOWED_HOSTS` | 域名及 `localhost,127.0.0.1`；保留这两个本机名称供探针使用，不使用通配符 |
| `PRIMARY_CSRF_TRUSTED_ORIGINS` | 带 `https://` 的外部域名，多项用逗号分隔 |
| `PRIMARY_BIND` / `PRIMARY_PORT` | `127.0.0.1` / `8012`；容器内始终使用 8012 |
| `PRIMARY_MEMORY_LIMIT` | `1g`；限制服务及一次性维护容器的内存与文件缓存，需要时可提高到 `2g` |
| `PRIMARY_DB_MEMORY_LIMIT` | `1g`；PostgreSQL 容器内存上限 |
| `DEPLOY_ROLLBACK_KEEP` | 当前应用镜像以外保留的不同历史成功镜像数。默认 `3`，允许 `0` |
| `DEPLOY_AUTO_CLEANUP` | 默认 `1`。`0` 暂停镜像和部署备份的自动删除，继续登记成功版本、创建备份 |
| `PRIMARY_DEPLOY_BACKUP_KEEP` | 完整部署的自动备份保留份数，默认为 `2`；设为 `1` 只留最近一份，须为正整数 |
| `PRIMARY_HTTPS` | `1`：强制 HTTPS、Secure Cookie 和 HSTS；仅本地 HTTP 演练可改为 `0` |
| `PRIMARY_TRUST_PROXY` | `1`：信任同机代理覆盖后的协议头 |

所有 Make 运维命令支持 `ENV_FILE=/绝对路径/配置文件`。配置由 Compose 加载，不通过 shell `source` 执行。生产、调试、数据库类型和持久化路径由 Compose 固定，避免误连接开发库。

数据库用户、密码和空库只在 PostgreSQL 数据卷首次创建时初始化。修改已有配置文件中的密码不会自动修改数据库角色密码；密码轮换需同步更新角色和配置后重建相关容器，不能删除数据卷来重置密码。

默认开启当前域名的 HSTS，但没有承诺所有子域都只支持 HTTPS，也没有启用浏览器 HSTS 预加载。因此 Django 部署检查中的 `security.W005` 和 `security.W021` 为预期提示，不影响健康检查；只有确认子域和长期 HTTPS 运维条件后，才应调整相应设置。

应用和维护容器以 UID/GID 10001 运行，应用镜像只读。PostgreSQL 数据保存在 `<项目名>_postgres` 卷；私有资料和部署状态在 `<项目名>_data` 卷的 `current/`，可重建的飞花令索引位于 `cache/`；备份在独立的 `<项目名>_backups` 卷。数据库与部署状态通过唯一标记关联，挂错卷时拒绝启动。`stop`、`down`、重建镜像和容器都不会删除这些卷。**不要运行 `docker compose down -v` 或对这些卷执行清理**。

飞花令索引沿用应用的只读 SQLite 缓存文件，可随时从 PostgreSQL 内容重建；账号、学习记录和业务数据均保存在 PostgreSQL。

## 一键更新

```sh
make update
```

这会检查 Git 工作区干净，执行当前分支的 `git pull --ff-only`，然后部署。拉取或构建失败时原服务继续运行。服务器需配置好 Git 远端和访问权限；不会自动切分支、强制覆盖修改或处理合并冲突。

如果代码通过文件复制、发布系统或人工 Git 操作提前同步，使用：

```sh
make update PULL=0
```

完整更新（`make update` 或 `make deploy`）会在停服前核对数据库和资料卷的身份、迁移兼容性、待更新词卡和待补齐的基础数据。停服后先备份，再执行 Django 迁移、幂等权限配置和题库导入，最后合并教材增量和基础包新增的数据行。原有题库批次的指纹不符时拒绝覆盖。文件型教材与专题随新镜像生效。

**只查看计划**时，先在已同步的目标代码下执行 `make build`，再执行 `make prod-upgrade-plan`。预览使用已构建镜像和运行中的数据库，对比摘要并列出登记内容，不拉取、不停服、不备份、不写库。实际更新时另做数据冲突预检。**`make prod-upgrade` 有待升级且预检通过就会自动停服、备份并执行，不等待确认。** 已同步代码可加 `PULL=0`。

已有 PostgreSQL 站点可沿[升级记录](../deploy/baseline_upgrades.json)跨版本更新。由 `ba8cb5f54012…` 起补齐四上英语第 6 单元的 5 张词卡和 5 条编排，修正 straight 的记忆提示。由 `c44b3ebd3eff…` 起加入 Wiktionary 原版和修正版，共补 149,706 行，首次插入来源时即指向修正版。已装原版 `5524e2d9e44d…` 的站点补 43,907 行，核对原版内容后将来源 7 的内部生效版本切至修正版，保留原始证据和学习记录，公开准入仍关闭。新版基础包摘要为 `f03a2a83a2ac…`。

遇到 Wiktionary 身份、原始证据、来源设置或相关义项及读音不符，按日志核对站点改动，保留本地修订。写入事务内会再次加锁核对，补行或切换失败整批回滚。请勿手改部署摘要。

- 预检发现未知版本、降级、缺少升级路径、迁移依赖断档、词卡冲突或数据主键冲突时，保留运行中的应用。迁移依赖断档时先核对代码版本、数据库迁移记录和备份，不要手工补登迁移。遇到词卡冲突，根据日志里的来源键、UUID 和原因核查人工保护、提示内容与排序，处理后再更新。遇到「主键已被占用」，按日志里的表名和主键核对站点自己的那条记录，处理后重试。
- 迁移和资料校验完成后，在同一事务内复核、合并并读回教材。基础包新增的数据行同样在一个事务内写入：插入[升级记录](../deploy/baseline_upgrades.json)登记过的主键，执行上述已登记的内部切换，读回逐列核对后重置自增序列；与站点数据在唯一键或外键上冲突时整批回滚，不会留下部分结果；同一版本若还带有教材增量，教材部分已先行单独提交。准备失败时保留旧摘要和恢复点，排除故障后可重试。已成功写入的内容不会重复添加。通过检查后才记录新摘要。
- 发布包的差异识别和登记规则见[基础包维护](local-development.md#基础包维护)。快捷命令不处理基础包升级。

这是有短暂停服的单机部署。数据库已使用 PostgreSQL；验证码仍使用进程内缓存，因此配置保留 **1 个 Gunicorn 进程、4 个线程**。增加应用进程或副本前，需要先接入共享缓存并验证验证码流程。

`make update` 更新应用。PostgreSQL 16 的小版本镜像升级使用 `make db-update`：先拉取镜像，再停应用并备份，最后重建数据库容器、等待就绪并启动应用。不要直接修改镜像大版本号复用旧数据卷；跨大版本升级需要单独演练。

## 日常命令

执行 `make help` 按场景浏览所有命令：Docker 部署与更新、服务与排查、PostgreSQL 与备份、线上内容与权限，以及本地开发、测试与检查、教材与资料生成。终端中用青色标题、绿色命令和黄色示例参数区分层级，重定向或管道输出自动去除颜色。可使用 `COLOR=always` 强制彩色、`COLOR=never` 关闭颜色；非空的 `NO_COLOR` 优先关闭颜色。

### 按改动选择更新方式

首次部署使用 `make deploy`；已有站点无需每次执行完整部署。以下快捷命令要求数据库已运行、站点已有完整部署记录。

首次从旧版部署脚本升级，先 `git pull --ff-only`。若同时需要同步基础包摘要或执行迁移，使用 `make update PULL=0`；仅更新应用时使用 `make update-app PULL=0`。两条命令都会将新增维护脚本装入应用镜像。

| 场景 | 命令 | 执行范围 |
| --- | --- | --- |
| 只同步服务器工作区 | `make pull` | 仅 `git pull --ff-only`；运行中的页面不变 |
| 修改模板、CSS、JS、文件型专题或无迁移的 Python 代码／依赖 | `make update-app` | 拉取、构建镜像（含静态资源）、检查兼容性、替换应用并等待健康 |
| 代码已拉取／复制到服务器 | `make update-app PULL=0` | 同上，省略 Git 拉取 |
| 镜像已通过 `make build` 构建 | `make apply` | 检查后启用已构建镜像，不再拉取和构建 |
| 修改域名、CSRF、HTTPS、应用端口或应用内存等配置 | `make reload-config` | 使用已构建镜像和当前配置重建应用，不构建镜像或重建数据库 |
| 应用进程需要重启 | `make restart` | 重启现有容器，保留原镜像和环境；不加载新配置 |
| 只处理已构建镜像中的数据库迁移 | `make db-migrate` | 预检查、停应用、备份、迁移、启用应用；不导入题库或重建索引 |
| 首次导入／补充积分兑换目录 | `make rewards-preview` → `make rewards-import` | 预览无写入；正式导入先备份，只补缺及补齐分类，不停应用 |
| 只导入题库批次 | `make questions-import` | 先备份，再校验和导入镜像内各批次，不停应用 |
| 同步基础目录及权限组 | `make permissions-sync` | 先备份，再执行两项幂等配置命令，不停应用 |
| 飞花令索引缺失或需要重建 | `make index-rebuild` | 原子重建可丢弃缓存，不备份、不停应用 |
| 查看已构建镜像的升级计划 | `make prod-upgrade-plan` | 数据库须已运行，只读列出差异 |
| 执行基础包升级 | `make prod-upgrade`（支持 `PULL=0`） | 拉取、构建、列计划并自动执行更新，无待升级时在停服前退出 |
| 涉及迁移、权限、题库等多项变更，或不确定更新范围 | `make update` | 保留完整更新流程 |

`update-app`、`apply` 和 `reload-config` 不创建全量备份，不执行迁移、题库导入、资料扫描或索引重建，也不会重建 PostgreSQL 容器。它们在替换应用**之前**检查基础包身份、部署就绪状态、数据库连接和迁移兼容性；有待执行迁移时失败并保留现有应用。发现这种情况改用 `make update PULL=0`，或明确只需要结构迁移时使用 `make db-migrate`。健康检查失败则停止新应用并返回错误，不报告成功。

这些命令不能自动判断 Python 代码是否包含业务数据升级要求。涉及数据契约、题库批次、资料库或初始化逻辑的变更，应按对应升级步骤或完整更新处理；快捷命令不会自动补做这些步骤。

应用代码和资源封装在镜像中：只 `git pull` 或 `restart` 不会更新页面。文件型课程仍须在开发机先生成发布文件并提交；服务器不临时运行 Node 生成步骤。只改文件型课程可用 `update-app`，修改题库源需先构建并启用新镜像，再执行 `questions-import`。数据维护命令同样读取**已构建镜像**中的文件，不读取宿主机未构建的修改。不要并行执行 Git 拉取与构建／部署。

构建时将基础包校验单独缓存：只改页面或业务代码时，不再重复扫描约 250 万行 JSONL；基础包或校验器改变时自动重新验证。静态文件仍在镜像构建时收集，无需宿主机手工执行 `collectstatic`。

例如，更新兑换目录后：

```sh
make update-app
make rewards-preview
make rewards-import
```

只导入当前镜像内已有的 22 项兑换奖励，直接执行后两条即可。自定义源文件或下架旧目录等高级参数仍通过 `make manage ARGS='import_rewards ...'` 操作。

`reload-config` 不修改数据库角色密码，也不应用 PostgreSQL 容器的内存等配置；数据库配置调整应走数据库维护流程。若刚构建了尚未启用的应用镜像，`apply` 与 `reload-config` 都会启用该镜像。`db-migrate` 失败时保持应用停止和未就绪标记，可修复后重试；它不承担权限组或内容数据同步。

### 其他日常操作

| 命令 | 用途 |
| --- | --- |
| `make` | 查看全部命令 |
| `make status` / `make logs` | 状态／实时日志；日志自动轮转 |
| `make check-deploy` | Django 部署检查和健康探针 |
| `make stop` / `make start` / `make restart` | 停止两项服务／启动两项服务／重启应用，保留数据 |
| `make down` | 删除容器和网络，保留卷；随后用 `make start` 重建 |
| `make build` | 只构建镜像，不停服 |
| `make admin` | 在容器内创建管理员 |
| `make app-shell` / `make container-shell` | Django shell／容器 shell |
| `make db-shell` / `make db-logs` | 使用应用账号进入 psql／查看数据库日志 |
| `make db-update` | 备份后更新 PostgreSQL 16 小版本镜像 |
| `make manage ARGS='showmigrations'` | 查看迁移状态 |
| `make manage ARGS='changepassword 用户名'` | 重置指定账号密码 |
| `make manage ARGS='clearsessions'` | 清理过期 Django 会话 |
| `make backup` / `make backups` | 创建／列出恢复点 |
| `make test-deploy` | 本地部署逻辑回归测试，需本地开发依赖，不需要数据库容器 |
| `make test-docker` | 用独立项目、回环端口和临时卷执行真实 Docker 演练 |

原有 `install`、`run`、`test`、`test-frontend`、`migrate`、`shell`、`superuser` 等继续面向**本地开发环境**。线上操作使用上表 Docker 命令，结构迁移由 `deploy/update` 或 `db-migrate` 备份后执行。

## 发布镜像与回滚保留

生产应用在容器的 `/app` 中运行 Gunicorn。模板和前端文件随 Django 镜像发布，构建时执行 `collectstatic`。应用 `app` 和临时运维容器 `ops` 共用 `<项目名>:local`；数据库使用独立的 PostgreSQL 镜像。项目没有独立的前端构建目录，镜像轮换只处理应用仓库中的成功标签。

完整部署、`make update-app`、`make apply`、`make reload-config` 和 `make db-migrate` 在各自的检查全部通过后登记镜像。单独构建、服务重启和失败的发布均不登记。在项目锁内，脚本核对健康容器的 Compose 项目、服务、不可变镜像 ID 和当前 `:local` 标签，并为该镜像添加 `deploy-success-<完整ID>` 标签。重新发布同一 ID 只更新成功顺序。

默认保留当前版和最近 3 个历史成功镜像，第 5 个不同版本成功后才检查最早的一版。在 `.env.production` 设置 `DEPLOY_ROLLBACK_KEEP=5` 可保留当前版加前 5 版。要暂停全部自动删除，设置 `DEPLOY_AUTO_CLEANUP=0`；改回 `1` 后，下次成功发布会重新检查镜像，部署备份则在下次成功的完整部署时检查。

超过保留数的镜像，每次删除前都会再查线上版本、运行和已停止的容器、标签归属和仓库引用。只按本项目登记的标签移除，使用中的镜像、手动保留标签、其他仓库引用以及指向发生变化的标签都会跳过并记录原因。成功记录从启用这一版起积累；此前的镜像、悬空镜像和没有登记的历史标签留给运维人员单独盘点。构建缓存、源码、日志和数据卷均在此范围之外。

以默认项目为例，先查看镜像 ID。需要为某个数据库恢复点长期保留配套镜像时，给已核实的镜像添加独立标签：

```sh
docker image ls --no-trunc --filter 'reference=primary-system:*'
docker image tag primary-system:deploy-success-完整ID primary-system:keep-restore-20261130
```

将命令中的 `完整ID` 替换为成功标签中的 64 位值；自定义 Compose 项目使用自己的仓库名。成功 ID 按最近一次发布顺序记录在宿主机 `${XDG_STATE_HOME:-$HOME/.local/state}/lexuetang/<Docker引擎ID>/<项目名>/successful-images`。生产应使用同一运维账号执行发布。登记或清理失败会单独告警，已经通过验收的发布仍返回成功。

## 备份与恢复

```sh
make backup
make backups
make backup-export BACKUP=primary-时间-标识.tar.gz DEST=/安全目录/primary-时间-标识.tar.gz
```

备份通过 PostgreSQL 16 的 `pg_dump` 自定义格式取得数据库一致快照，再与私有资料、部署元数据和 SHA-256 校验清单打包，文件权限 0600。包含账号、学习记录及业务数据；不包含整个集群的角色、密钥或飞花令缓存。角色由首次初始化创建，缓存恢复时重建，因此需单独安全保存 `.env.production`。文件名采用 UTC 时间。备份卷仍在同一服务器，定期导出并复制到独立存储才能应对主机故障。

`make deploy` 和完整的 `make update` 会在新备份写完且应用通过健康检查后清理部署备份，默认保留最近 **2 份**。只想留 1 份时，在 `.env.production` 写入 `PRIMARY_DEPLOY_BACKUP_KEEP=1`，下次完整部署生效。首次空库部署、备份失败或部署失败都会跳过清理。失败或中断的部署会保留其备份，单独管理，不占成功部署的保留份数。重试时，来自就绪站点的恢复点优先保留。

**首次轮换会清空旧版备份。** 一旦备份卷中有新版从就绪站点生成的部署备份，成功部署会一次性删除卷内旧版的 `primary-*.tar.gz` 归档，包括旧版手动创建及导入的归档。新版的 `make backup`、`backup-import` 和其他维护命令创建的恢复点独立保留。清理范围限于备份卷，宿主机导出的副本由运维人员管理。每个删除的文件名都会显示在部署日志里，可用 `make backups` 查看剩余恢复点。

恢复会用备份内容替换当前数据，备份之后新增的学习记录将不在恢复后的库中。先选择正确的恢复点与对应代码版本，再运行：

```sh
make restore BACKUP=primary-时间-标识.tar.gz
```

工具先校验归档路径和摘要，在独立临时库中通过 `pg_restore --single-transaction --exit-on-error` 实际恢复，检查部署身份、资料文件和迁移兼容性；通过后再停应用，为当前库另存恢复点，重新恢复并切换数据库和资料目录，重建缓存，最后等待健康检查。不兼容备份不会直接覆盖当前库。只导入自己可信来源的备份，数据库归档包含可执行的数据库对象定义。

有完整升级路径的旧版 PostgreSQL 备份，可用支持该升级的新镜像导入和恢复。工具在临时库中检查迁移、应用待处理迁移、教材增量与基础包新增的数据行、校验资料和库状态。冲突或校验失败时不切换当前库。恢复成功后，部署记录使用新镜像的基础包摘要，原备份保留。

在新主机或需要导入离机备份时，先准备同版本代码、原配置和镜像，再导入并恢复；可在空卷上恢复，无须重新初始化基础包：

```sh
make build
make backup-import FILE=/安全目录/primary-时间-标识.tar.gz
make restore BACKUP=primary-时间-标识.tar.gz
```

`backup-import` 在临时 PostgreSQL 库中完成恢复验证后存入备份卷，不修改当前库，拒绝覆盖同名文件。部署脚本拒绝直接接管没有部署元数据的已有库或旧 SQLite 部署卷。此方案部署新站点，不自动搬运本机 SQLite 账号和学习记录；已有个人数据迁移需另行设计与验证，不能直接换连接配置。旧 SQLite 试用部署与新的 PostgreSQL 部署应使用不同的 `COMPOSE_PROJECT_NAME`。

## 失败处理与验证

迁移或健康检查失败时命令返回非零，服务保持停止，终端会列出备份文件名。先看 `make logs` 和命令输出，修复后可重跑 `make update PULL=0`。上述基础包摘要升级可使用新镜像恢复升级前的兼容备份。其他需要退回旧代码的场景，检出对应版本、`make build`，再用匹配恢复点执行 `make restore`。备份中的 `current/deployment.json` 记录代码提交与基础包摘要。

并发部署用宿主机配置锁、同名 Compose 项目的主机锁（`/tmp/lexuetang-<项目名>.deploy-lock`）、卷内文件锁和 PostgreSQL advisory lock 拒绝。若宿主机异常退出遗留项目锁或 `<配置文件>.deploy-lock`，确认没有运维命令和临时初始化容器仍在执行后，再删除该空锁目录。断电可能遗留 `primary_stage_*` 临时库或暂存资料；先核实数据库与资料的部署身份、保留恢复点，再处理残留，不批量删除。切换过程中的普通异常会回滚数据库和目录，强制中断后的未就绪状态会阻止应用启动。

`make test-docker` 会实际构建镜像和 PostgreSQL 容器、导入全量基础数据，在独立测试库运行学习进度、单词状态及积分的并发测试，检查普通数据库账号、自增序列、首页、后台、资料页、静态资源、HTTPS 代理头、登录和 Cookie。它会验证快捷更新不备份且不重建数据库、重启不加载新环境、配置刷新生效、待迁移拦截、单独迁移及兑换／题库／权限／索引维护，再验证完整更新保留学习记录、pg_dump 导出、备份导入、pg_restore 恢复及删除容器后的数据持久性。新版本基础包新增了数据行时，演练还会先在独立演练库里按升级记录移除这些行，先用 `make prod-upgrade-plan` 验证预览不影响服务和备份，再经 `make prod-upgrade` 备份、补齐并核对词典内部版本及公开状态，并核对各表行数与发布包一致；随后确认没有待升级时该命令在停应用和备份之前退出，恢复升级前的备份时在临时库补齐。结束时只清理该次随机项目的容器、卷与镜像，不接触日常开发库和服务。生产服务器的 DNS、证书及真实 Nginx 入口仍需上线时验证。

实现依据：[Docker Compose 健康等待](https://docs.docker.com/reference/cli/docker/compose/up/)、[PostgreSQL pg_dump](https://www.postgresql.org/docs/16/app-pgdump.html)、[pg_restore](https://www.postgresql.org/docs/16/app-pgrestore.html)、[Psycopg COPY](https://www.psycopg.org/psycopg3/docs/basic/copy.html)、[Django 部署检查](https://docs.djangoproject.com/en/dev/howto/deployment/checklist/)、[WhiteNoise 静态文件服务](https://whitenoise.readthedocs.io/en/stable/django.html)。
