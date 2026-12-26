"""Merge rows added by a baseline release into PostgreSQL without reimporting the package."""
from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import IntegrityError, connection

from config import wiktionary_upgrade as wiki
from config.base_data import read_manifest
from config.baseline_upgrades import data_changes, load_history
from config.postgres_upgrade import upgrade_postgres_package


class Command(BaseCommand):
    requires_system_checks = []
    help = '检查发布包新增的基础数据，完整部署备份后才使用 --apply 写入。'

    def add_arguments(self, parser):
        parser.add_argument('--from-digest', required=True)
        parser.add_argument('--apply', action='store_true')

    def handle(self, *args, **options):
        if connection.vendor != 'postgresql':
            raise CommandError('部署基础数据升级仅支持 PostgreSQL。')
        root = settings.BASE_DIR / 'data/baseline'
        try:
            source, target, steps = options['from_digest'], read_manifest(root)['digest'], load_history()
            expected = data_changes(source, target, steps)
            # Earlier sites receive the source with its corrected pointer on first insert.
            previous = wiki.previous_keys(target, steps) if source == wiki.ORIGINAL_BASELINE else {}
            summary = upgrade_postgres_package(root, expected, apply=options['apply'],
                                               output=self.stdout.write, previous=previous)
            if previous:
                self.stdout.write('Wiktionary 内部版本' + ('已核对并切换到修订版。' if options['apply']
                                                        else '核对通过，升级时启用修订版。'))
        except IntegrityError as exc:
            # A site row can collide with an added row on a unique key or break a foreign key.
            raise CommandError('新增数据与站点现有数据在外键或唯一约束上冲突，未写入任何行：'
                               + str(exc).splitlines()[0]) from exc
        except (LookupError, TypeError, ValueError, OSError) as exc:
            raise CommandError(f'基础数据增量与发布包不匹配：{exc}') from exc
        action = '已补齐' if options['apply'] else '预检通过，待同步'
        self.stdout.write(
            f"基础数据{action}：{summary['tables']} 张表，新增 {summary['inserted']} 行，已存在 {summary['present']} 行。")
