#!/bin/sh
# 由 compose.sh 在项目发布锁内、应用通过验收后调用。只管理成功登记的应用镜像。
set -eu
env_file=$1
image_ref=$2
expected=$3
backup=$4
repo=${image_ref%:local}
compose() { docker compose --env-file "$env_file" -f compose.yaml "$@"; }
warn() { echo "发布维护告警：$*" >&2; }

live_app() {
    active=$(compose ps -q app) || return 1
    [ -n "$active" ] && [ "$active" = "$container" ] || return 1
    state=$(docker container inspect --format '{{.Image}} {{.Config.Image}} {{.State.Running}} {{.State.Health.Status}} {{index .Config.Labels "com.docker.compose.project"}} {{index .Config.Labels "com.docker.compose.service"}}' "$active") || return 1
    [ "$state" = "$expected $image_ref true healthy $repo app" ] || return 1
    local_id=$(docker image inspect --format '{{.Id}}' "$image_ref") || return 1
    [ "$local_id" = "$expected" ]
}

container=$(compose ps -q app)
if ! printf '%s\n' "$expected" | awk 'length != 71 || !/^sha256:[a-f0-9]+$/ {exit 1}' || ! live_app; then
    warn '当前容器、健康状态或 :local 镜像与本次发布不符，保留现场。'
    exit 1
fi
enabled=$(docker container inspect --format '{{index .Config.Labels "io.shimingyue.study.auto-cleanup"}}' "$container")
keep=$(docker container inspect --format '{{index .Config.Labels "io.shimingyue.study.rollback-keep"}}' "$container")

if [ -n "$backup" ]; then
    if ! compose run --rm --no-deps -T -e "DEPLOY_AUTO_CLEANUP=$enabled" ops python deploy/runtime.py finish-deploy-backup "$backup"; then
        warn '部署备份登记或清理未完成，请查看 make backups。'
    fi
fi

# 成功顺序写到宿主机，按 Docker 引擎及 Compose 项目隔离；镜像创建时间不能表示发布顺序。
umask 077
engine=$(docker info --format '{{.ID}}')
case "$engine" in ''|*[!a-zA-Z0-9:-]*) warn '无法识别 Docker 引擎。'; exit 1;; esac
directory="${XDG_STATE_HOME:-$HOME/.local/state}/lexuetang/$engine/$repo"
mkdir -p "$directory"
history="$directory/successful-images"
temporary=$(mktemp -d "$directory/.release.XXXXXX")
trap 'rm -rf "$temporary"' EXIT
if [ -f "$history" ]; then
    awk 'length != 71 || !/^sha256:[a-f0-9]+$/ || seen[$0]++ {exit 1}' "$history" || {
        warn "成功记录格式异常，保留记录及镜像：$history"; exit 1;
    }
fi
success_tag="$repo:deploy-success-${expected#sha256:}"
# 列表查询区分标签不存在与 Docker 查询失败，已有标签须仍指向预期镜像。
tag_ids=$(docker image ls --no-trunc --filter "reference=$success_tag" --format '{{.ID}}')
if [ -n "$tag_ids" ] && [ "$tag_ids" != "$expected" ]; then
    warn "成功标签指向其他镜像，保留 $success_tag"; exit 1
fi
live_app || { warn '登记前线上版本已变化。'; exit 1; }
docker image tag "$expected" "$success_tag"
printf '%s\n' "$expected" > "$temporary/history"
if [ -f "$history" ]; then
    awk -v current="$expected" '$0 != current' "$history" >> "$temporary/history"
fi
mv "$temporary/history" "$history"
echo "已登记成功镜像 $success_tag"

case "$enabled" in 0) echo '自动清理已暂停，保留全部镜像。'; exit 0;; 1) ;; *) warn 'DEPLOY_AUTO_CLEANUP 应为 0 或 1，跳过清理。'; exit 1;; esac
case "$keep" in ''|*[!0-9]*) warn 'DEPLOY_ROLLBACK_KEEP 应为非负整数，跳过镜像清理。'; exit 1;; esac
# 仅从成功记录与现存成功标签的交集中选候选。缺少标签的历史版本不再占用回滚名额。
docker image ls --no-trunc --filter "reference=$repo:deploy-success-*" --format '{{.Repository}}:{{.Tag}} {{.ID}}' > "$temporary/tags"
awk -v repo="$repo" -v keep="$keep" '
    FILENAME == ARGV[1] { tags[$1]=$2; next }
    { tag=repo ":deploy-success-" substr($0,8)
      if (tag in tags && tags[tag] != $0) { print "保留指向已变化的标签 " tag > "/dev/stderr"; next }
      if (tag in tags && ++versions > keep+1) print $0, tag }
' "$temporary/tags" "$history" > "$temporary/expired"

while read -r id tag; do
    live_app || { warn '清理前线上版本已变化，停止清理。'; exit 1; }
    users=$(docker container ls --all --quiet --filter "ancestor=$id")
    if [ -n "$users" ]; then echo "保留 ${tag}：有容器引用该镜像或其派生镜像。"; continue; fi
    digests=$(docker image inspect --format '{{range .RepoDigests}}{{println .}}{{end}}' "$tag")
    if ! printf '%s\n' "$digests" | awk -v prefix="$repo@" 'NF && index($0,prefix) != 1 {exit 1}'; then
        echo "保留 ${tag}：有其他仓库摘要引用。"; continue
    fi
    # Docker 26 的复合模板中 RepoTags 可能为 []interface{}，用 range 逐个输出并保留完整引用校验。
    refs=$(docker image inspect --format '{{.Id}}{{range .RepoTags}} {{.}}{{end}}' "$tag")
    if [ "$refs" != "$id $tag" ]; then echo "保留 ${tag}：标签已变更或有其他标签引用。"; continue; fi
    if docker image rm --no-prune "$tag"; then echo "已移除过期成功标签 $tag"
    else warn "清理 $tag 失败，下次成功发布重试。"; fi
done < "$temporary/expired"
