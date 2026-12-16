"""从两个发布包生成可重放的英语教材差异，只保存新增身份与被替换的原提示。"""
import json
from pathlib import Path
import re
from tempfile import TemporaryDirectory

from config.base_data import BaselineError, encoded, package_rows, read_manifest, sha_file


class UnsupportedUpgrade(BaselineError):
    """导出仍有效，现有部署不能自动接收这个差异。"""


def catalog_rows(root, manifest, name):
    table = next(t for t in manifest['tables'] if t['name'] == name)
    for part in table['files']:
        if sha_file(Path(root) / part['path']) != part['sha256']:
            raise BaselineError('基础包分片摘要不符：' + part['path'])
    fields = [column[0] for column in table['columns']]
    rows = [dict(zip(fields, row, strict=True)) for row in package_rows(root, table)]
    index = {row['id']: row for row in rows}
    if len(index) != len(rows) or len(rows) != table['rows']:
        raise BaselineError('教材表行数或主键不符：' + name)
    return index


def take_memo(item):
    """分离提示，保留两份 JSON 中的所有其他内容以便逐字段比较。"""
    payload = json.loads(item['source_payload'])
    sections = json.loads(item['sections'])
    if (not isinstance(payload, dict) or not isinstance(sections, list)
            or not all(isinstance(s, dict) for s in sections)):
        raise UnsupportedUpgrade('教材词卡分节格式不符：' + item['id'])
    hints = [s for s in sections if s.get('title') == '记忆提示']
    memo = payload.pop('memo', None)
    if (not isinstance(memo, str) or not memo.strip() or len(hints) != 1
            or hints[0].pop('text', None) != memo):
        raise UnsupportedUpgrade('记忆提示不唯一、缺失或不一致：' + item['id'])
    return memo, dict(item, source_payload=payload, sections=sections)


def checked_word(row, unit, book, modules, added):
    """导出和部署共用同一套词卡身份与内容检查。"""
    pk = row['id']
    memo, data = take_memo(row)
    raw = data['source_payload']
    key = f"{unit['code']}:{row['title']}"
    if (not re.fullmatch('[0-9a-f]{32}', pk) or row['kind'] != 'word'
            or row['status'] != 'published' or row['import_locked']
            or modules[row['module_id']]['code'] != 'english' or book['module_id'] != row['module_id']
            or raw.get('unitId') != unit['code'] or raw.get('en') != row['title']
            or raw.get('key') != key or row['source_key'] != f"primary:english:{unit['code']}:{key}"):
        raise UnsupportedUpgrade('非公开英语词卡、受保护或教材归属不符：' + pk)
    if added and raw.get('tag') != 'review':
        raise UnsupportedUpgrade('新增内容不是复习补词：' + pk)
    return memo, data


def compare_packages(old_root, new_root):
    old, new = read_manifest(old_root), read_manifest(new_root)
    if old['digest'] == new['digest']:
        return None
    if not set(map(tuple, old['required_migrations'])) <= set(map(tuple, new['required_migrations'])):
        raise UnsupportedUpgrade('迁移登记有删除')
    step = {'from': old['digest'], 'to': new['digest'], 'add': [], 'memo': {}}
    for before, after in zip(old['tables'], new['tables'], strict=True):
        name = before['name']
        if before['columns'] != after['columns']:
            raise UnsupportedUpgrade('表结构变化：' + name)
        if (name not in ('catalog_contentitem', 'catalog_placement')
                and (before['data_sha256'], before['rows']) != (after['data_sha256'], after['rows'])):
            raise UnsupportedUpgrade('表内容变化：' + name)

    def current(name):
        return catalog_rows(new_root, new, name)

    items = current('catalog_contentitem')
    places = current('catalog_placement')
    originals = catalog_rows(old_root, old, 'catalog_contentitem')
    previous = catalog_rows(old_root, old, 'catalog_placement')
    if not originals.keys() <= items.keys():
        raise UnsupportedUpgrade('删除了教材内容')
    if any(places.get(pk) != row for pk, row in previous.items()):
        raise UnsupportedUpgrade('删除或修改了原有编排')
    added = items.keys() - originals.keys()
    new_places = [row for pk, row in places.items() if pk not in previous]
    if len(new_places) != len(added) or {p['item_id'] for p in new_places} != added:
        raise UnsupportedUpgrade('新增卡片和编排不是一一对应')
    changed = {pk for pk, row in originals.items() if row != items[pk]}
    if not (added or changed):
        return step

    units = current('catalog_unit')
    modules = current('catalog_module')
    books = current('catalog_textbookbook')
    for pk in sorted(added | changed):
        item = items[pk]
        locations = [p for p in places.values() if p['item_id'] == pk]
        if len(locations) != 1:
            raise UnsupportedUpgrade('教材卡片缺少唯一编排：' + pk)
        location = locations[0]
        unit = units[location['unit_id']]
        book = books[unit['textbook_book_id']]
        memo, data = checked_word(item, unit, book, modules, pk in added)
        if pk in added:
            if any(p['unit_id'] == unit['id'] and p['order'] == location['order']
                   and p['id'] != location['id'] for p in places.values()):
                raise UnsupportedUpgrade('编排位置已占用：' + pk)
            step['add'].append(pk)
        else:
            old_memo, original = take_memo(originals[pk])
            # Django save() advances auto_now even when the only edit is the hint.
            # Never copy that timestamp to an existing deployment.
            original.pop('updated_at', None)
            data.pop('updated_at', None)
            if old_memo == memo or encoded(original) != encoded(data):
                raise UnsupportedUpgrade('词卡存在提示以外的变化：' + pk)
            step['memo'][pk] = old_memo
    return step


def record_upgrade(old_root, new_root, history_path):
    from config.baseline_upgrades import validate_history

    step = compare_packages(old_root, new_root)
    if not step:
        return
    steps = json.loads(history_path.read_text(encoding='utf-8'))
    validate_history(steps)
    if steps and steps[-1]['to'] != step['from']:
        raise UnsupportedUpgrade('前一份基础包与升级记录末尾不一致')
    steps.append(step)
    try:
        validate_history(steps)
    except BaselineError as exc:
        raise UnsupportedUpgrade(str(exc)) from exc
    with TemporaryDirectory(dir=history_path.parent) as scratch:
        staged = Path(scratch) / history_path.name
        staged.write_text(json.dumps(steps, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
        staged.replace(history_path)
