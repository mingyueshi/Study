"""Merge published textbook changes into PostgreSQL without reimporting the catalog."""
from dataclasses import dataclass
import json
from uuid import UUID

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import connection, transaction
from django.db.models import Q

from catalog.models import ContentItem, Placement, Unit
from config.base_data import read_manifest
from config.baseline_diff import catalog_rows, checked_word
from config.baseline_upgrades import load_history, textbook_changes


@dataclass
class Target:
    card: ContentItem
    unit: dict
    book: dict
    order: int
    added: bool
    old_hints: set


def targets(root, source):
    manifest = read_manifest(root)
    added, hints = textbook_changes(source, manifest['digest'], load_history())

    def rows(name):
        return catalog_rows(root, manifest, 'catalog_' + name)

    items, places = rows('contentitem'), rows('placement')
    units, books, modules = rows('unit'), rows('textbookbook'), rows('module')
    result = []
    for pk in added | hints.keys():
        row = items[pk]
        location, = [p for p in places.values() if p['item_id'] == pk]
        unit = units[location['unit_id']]
        book = books[unit['textbook_book_id']]
        checked_word(row, unit, book, modules, pk in added)
        payload = json.loads(row['source_payload'])
        card = ContentItem(**{**row, 'id': UUID(pk), 'sections': json.loads(row['sections']),
                              'source_payload': payload})
        result.append(Target(card, unit, book, location['order'], pk in added, hints.get(pk, set())))
    return sorted(result, key=lambda t: (t.unit['id'], t.order))


def check_target(target, *, insert, place, correct):
    """Plan first. A partially completed release can be checked again without writing."""
    card = target.card
    uid = target.unit['id']

    def conflict(reason):
        raise CommandError(f'教材升级冲突，{card.source_key}（{card.pk}）：{reason}。请核对该词卡和编排。')

    if not Unit.objects.filter(
        pk=uid, code=target.unit['code'], textbook_book_id=target.book['id'],
        textbook_book__code=target.book['code'], textbook_book__module_id=card.module_id,
        textbook_book__module__code='english', textbook_book__textbook_id=target.book['textbook_id'],
        textbook_book__is_published=target.book['is_published'],
    ).exists():
        conflict('教材册、单元或模块身份不同')

    matches = list(ContentItem.objects.filter(Q(pk=card.pk) | Q(source_key=card.source_key)))
    if len(matches) > 1 or any(c.pk != card.pk or c.source_key != card.source_key for c in matches):
        conflict('词卡 UUID 或来源键已被占用')
    occupied = Placement.objects.filter(unit_id=uid).exclude(item_id=card.pk)
    if occupied.filter(Q(order=target.order) | Q(item__kind='word', item__title=card.title)).exists():
        conflict('同一单元已有同名词或排序位置被占用')
    if not matches:
        if not target.added:
            conflict('找不到需要修正的原词卡')
        insert.append(card)
        place.append(target)
        return

    live = matches[0]
    positions = list(live.placements.values_list('unit_id', 'order'))
    if positions != [(uid, target.order)] and not (target.added and not positions):
        conflict('已有编排与发布位置不同')
    if any(getattr(live, key) != getattr(card, key) for key in ('module_id', 'kind', 'title', 'status', 'summary')):
        conflict('已有词卡的归属、状态或释义不同')

    # Keep all unrelated local annotations. Never overwrite an unknown or inconsistent hint.
    payload, sections = live.source_payload, live.sections
    if not isinstance(payload, dict) or not isinstance(sections, list):
        conflict('已有词卡内容格式异常')
    if any(payload.get(k) != card.source_payload.get(k) for k in ('key', 'unitId', 'en')):
        conflict('原词卡来源与当前单元或词头不符')
    hint = [s for s in sections if isinstance(s, dict) and s.get('title') == '记忆提示']
    old, new = payload.get('memo'), card.source_payload['memo']
    if len(hint) != 1 or not isinstance(old, str) or hint[0].get('text') != old:
        conflict('原记忆提示缺失或两处提示不一致')
    if old != new and old not in target.old_hints:
        conflict('原记忆提示已经人工修改')
    if live.import_locked and (old != new or not positions):
        conflict('词卡受人工保护')
    payload['memo'] = hint[0]['text'] = new
    if target.added and (payload != card.source_payload or sections != card.sections or live.body != card.body):
        conflict('已有补充词卡内容不同')
    if old != new:
        correct.append(live)
    if not positions:
        place.append(target)


def pending(entries):
    insert, place, correct = [], [], []
    for target in entries:
        check_target(target, insert=insert, place=place, correct=correct)
    return insert, place, correct


@transaction.atomic
def synchronize(entries, apply):
    if apply and connection.vendor == 'postgresql':
        # New cards and empty slots have no rows to lock. Readers can continue during the merge.
        with connection.cursor() as cursor:
            cursor.execute('LOCK TABLE catalog_contentitem, catalog_placement, catalog_unit, '
                           'catalog_textbookbook, catalog_module IN SHARE ROW EXCLUSIVE MODE')
    insert, place, correct = pending(entries)
    if apply:
        for card in insert:
            card.save(force_insert=True)
        for target in place:
            # The stable pair is (unit, item). Keep the local PostgreSQL sequence and any private placements.
            Placement.objects.create(unit_id=target.unit['id'], item_id=target.card.pk, order=target.order)
        for card in correct:
            ContentItem.objects.filter(pk=card.pk).update(source_payload=card.source_payload, sections=card.sections)
        if any(pending(entries)):
            raise CommandError('教材补充后核对失败，整批回滚。')
    return [len(insert), len(place), len(correct)]


class Command(BaseCommand):
    requires_system_checks = []
    help = '检查发布包的教材增量，完整部署备份后才使用 --apply 写入。'

    def add_arguments(self, parser):
        parser.add_argument('--from-digest', required=True)
        parser.add_argument('--apply', action='store_true')

    def handle(self, *args, **options):
        if connection.vendor != 'postgresql':
            raise CommandError('部署教材升级仅支持 PostgreSQL。')
        try:
            entries = targets(settings.BASE_DIR / 'data/baseline', options['from_digest'])
        except (KeyError, TypeError, ValueError, OSError) as exc:
            raise CommandError(f'教材增量与发布包不匹配：{exc}') from exc
        cards, links, hints = synchronize(entries, options['apply'])
        action = '已同步' if options['apply'] else '预检通过，待同步'
        self.stdout.write(f'教材{action}：新增词卡 {cards} 张，编排 {links} 条，修正记忆提示 {hints} 张。')
