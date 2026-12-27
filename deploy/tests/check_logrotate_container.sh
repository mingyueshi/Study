#!/bin/sh
# Disposable network-disabled Alpine or AlmaLinux container only. Never run on the host.
set -eu
test -e /.dockerenv && test ! -e /www || exit 2
if test -f /etc/alpine-release; then
    addgroup -S www
    adduser -S -G www www
elif test -f /etc/almalinux-release; then
    groupadd -r www
    useradd -r -M -g www www
else
    exit 2
fi
mkdir -p /www/server/nginx/sbin /www/server/nginx/logs /www/wwwlogs
ln -s /usr/sbin/nginx /www/server/nginx/sbin/nginx
chown www:www /www/wwwlogs
chmod 0701 /www/wwwlogs
pid=/www/server/nginx/logs/nginx.pid
base=/www/wwwlogs/study.shimingyue.com
cat >/tmp/site.conf <<EOF
user www;
pid $pid;
worker_processes 1;
error_log $base.error.log warn;
events {}
http {
    access_log $base.log;
    server { listen 127.0.0.1:8100; location / { return 200 'ok'; } }
}
EOF
policy=/tmp/study-nginx
cp /policy "$policy"
chmod 0644 "$policy"
nginx -c /tmp/site.conf
rotate() { logrotate -s /tmp/state "$@" "$policy"; }
request() { wget -q -O /dev/null "http://127.0.0.1:8100/$1"; }
request before
master=$(cat "$pid")
echo error-before >>"$base.error.log"
echo preserved >"$base.log.maintenance-sample.gz"
echo other > /www/wwwlogs/other.log
rotate -d >/tmp/dry.log 2>&1
sleep 90 &
other_process=$!
sed -e 's/nginx.pid/other.pid/g' -e 's/study.shimingyue.com/second-site/g' -e 's/8100/8101/g' /tmp/site.conf >/tmp/other.conf
nginx -c /tmp/other.conf
other_master=$(cat /www/server/nginx/logs/other.pid)
for invalid in 0 1 invalid "$other_process" "$other_master"; do
    echo "$invalid" >"$pid"
    if rotate -f >/tmp/rejected.log 2>&1; then exit 3; fi
    test ! -e "$base.log.1"
    test ! -e "$base.error.log.1"
done
echo "$master" >"$pid"
# EL8 logrotate 3.14 cannot later compress a root-owned 0644 file under su www.
chown root:root "$base.log"
chmod 0644 "$base.log"
if rotate -f >/tmp/wrong-owner.log 2>&1; then exit 5; fi
test ! -e "$base.log.1"
chown www:www "$base.log" "$base.error.log"
chmod 0700 "$base.log" "$base.error.log"
rotate -f
wait_for_reopen() {
    i=0
    while ! grep -q "/$1 " "$base.log"; do
        i=$((i+1))
        test "$i" -le 40 || exit 4
        sleep 0.05
        request "$1"
    done
}
wait_for_reopen after
test "$(stat -c '%a:%U:%G' "$base.log")" = '600:www:www'
grep -q '/before ' "$base.log.1"
grep -q 'error-before' "$base.error.log.1"
test ! -e "$base.log.1.gz"
test "$(cat "$pid")" = "$master"
# Same day and below the limit. No second rotation.
rotate
test ! -e "$base.log.2.gz"
# Also exercise the size policy and the oldest numeric archive.
truncate -s 134217729 "$base.log"
echo oldest | gzip >"$base.log.14.gz"
chown www:www "$base.log.14.gz"
rotate
wait_for_reopen fresh
gzip -cd "$base.log.2.gz" | grep -q '/before '
test ! -e "$base.log.14.gz"
test ! -e "$base.error.log.2.gz"
grep -q preserved "$base.log.maintenance-sample.gz"
grep -q other /www/wwwlogs/other.log
test "$(cat "$pid")" = "$master"
echo 'PASS: guarded reopen, both logs, owner, maxsize, delaycompress, empty log and retention'
