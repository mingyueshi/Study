"""Verify the host policy against the vhost without touching host files."""
from pathlib import Path
import re
import unittest


class StudyLogRotationTests(unittest.TestCase):
    def setUp(self):
        deploy = Path(__file__).resolve().parents[1]
        self.config = (deploy / 'study-nginx.logrotate').read_text()
        self.vhost = (deploy / 'nginx-baota.conf.example').read_text()

    def test_exact_active_log_paths_only(self):
        paths = re.findall(r'^\s*(?:access|error)_log\s+(/www/wwwlogs/[^;\s]+)', self.vhost, re.M)
        targets = next(line for line in self.config.splitlines() if line.startswith('/'))
        self.assertEqual(targets.split(), [*paths, '{'])
        self.assertEqual(len(paths), 2)
        self.assertNotRegex(targets, r'[*?\[]')

    def test_daily_retention_and_guarded_reopen(self):
        lines = [line.strip() for line in self.config.splitlines()]
        for field in ('daily', 'maxsize 128M', 'rotate 14', 'missingok', 'notifempty',
                      'su www www', 'create 0600 www www', 'sharedscripts', 'compress',
                      'delaycompress', 'nodateext', 'firstaction', 'postrotate'):
            self.assertIn(field, lines)
        self.assertNotIn('copytruncate', self.config)
        self.assertEqual(self.config.count('kill -USR1 "$master"'), 1)
        for name in ('firstaction', 'postrotate'):
            script = self.config.split(name, 1)[1].split('endscript', 1)[0]
            self.assertIn('/www/server/nginx/logs/nginx.pid', script)
            self.assertIn(' -ef /www/server/nginx/sbin/nginx || exit 1', script)
            self.assertIn('^nginx: master process ', script)
