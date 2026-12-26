"""Forward-only release history shared by export, deployment and backup recovery."""
import hashlib
import json
from pathlib import Path
import re

from . import base_data
from .base_data import BaselineError
from .wiktionary_upgrade import CORRECTED_BASELINE, validate_correction

HISTORY = Path(__file__).resolve().parents[1] / 'deploy/baseline_upgrades.json'
TEXTBOOK_TABLES = ('catalog_contentitem', 'catalog_placement')

# These releases only appended migrations. Their published data was identical.
INITIAL_BASELINE = 'c5d6403fd728a87d3a1fb6b935f46550870e2320fb91ebf800f9608532c42233'
REWARD_CATEGORY_BASELINE = 'cfeea1c9702fe60da4f7355c4079251e38a4dc119edee460c1bdd2e9e5846573'
ENGLISH_WORD_MARKS_BASELINE = '10221986903bc3a0416910ff849062efd440de40502a9e1302c6d727826a350e'
HERITAGE_ANSWERS_BASELINE = '9080d0e11576a52831f0a9ca0fb36a3cff0497851814cd9e42bdf18583c8c1e1'
STUDY_RECORDS_BASELINE = 'ba8cb5f5401217e456e215b35301aefedc8954077bf1eecb45d7572b0c261554'
LEGACY = (INITIAL_BASELINE, REWARD_CATEGORY_BASELINE, ENGLISH_WORD_MARKS_BASELINE,
          HERITAGE_ANSWERS_BASELINE, STUDY_RECORDS_BASELINE)


def validate_history(steps):
    if not isinstance(steps, list):
        raise BaselineError('基础包升级记录必须是列表。')
    previous = LEGACY[-1]
    seen = set(LEGACY)
    added = set()
    for step in steps:
        if (not isinstance(step, dict) or set(step) - {'data', 'wiktionary'} != {'from', 'to', 'add', 'memo'}
                or step['from'] != previous or not isinstance(step['to'], str)
                or not re.fullmatch('[0-9a-f]{64}', step['to']) or step['to'] in seen):
            raise BaselineError('基础包升级记录不连续、重复或摘要无效。')
        cards, hints = step['add'], step['memo']
        if (not isinstance(cards, list) or not isinstance(hints, dict)
                or not all(isinstance(pk, str) and re.fullmatch('[0-9a-f]{32}', pk) for pk in [*cards, *hints])
                or len(set(cards)) != len(cards) or added.intersection(cards) or set(cards).intersection(hints)
                or not all(isinstance(hint, str) and hint for hint in hints.values())):
            raise BaselineError('基础包升级记录中的词卡身份重复或提示无效。')
        if 'data' in step:
            validate_data(step)
        if 'wiktionary' in step:
            validate_correction(step)
        elif step['to'] == CORRECTED_BASELINE:
            raise BaselineError('缺少 Wiktionary 内部版本切换登记。')
        added.update(cards)
        previous = step['to']
        seen.add(previous)


def validate_data(step):
    """Shape only. The key list file is read by data_changes(), never at import time."""
    data = step['data']
    if not isinstance(data, dict) or set(data) != {'file', 'sha256', 'tables'}:
        raise BaselineError('基础包升级记录中的新增数据登记无效。')
    if (data['file'] != 'baseline_data_' + step['to'][:12] + '.json'
            or not isinstance(data['sha256'], str) or not re.fullmatch('[0-9a-f]{64}', data['sha256'])
            or not isinstance(data['tables'], dict) or not data['tables']):
        raise BaselineError('基础包升级记录中的新增数据登记无效。')
    for name, count in data['tables'].items():
        if (not isinstance(name, str) or name not in base_data.TABLES or name in TEXTBOOK_TABLES
                or type(count) is not int or count < 1):
            raise BaselineError('基础包升级记录中的新增数据表或行数无效：' + str(name))


def data_keys(step, directory=None):
    """Primary keys added by one release, in package order, checked against the history entry."""
    data = step['data']
    path = Path(directory or HISTORY.parent) / data['file']
    content = path.read_bytes()
    if hashlib.sha256(content).hexdigest() != data['sha256']:
        raise BaselineError('新增数据清单摘要不符：' + data['file'])
    listing = json.loads(content)
    if (not isinstance(listing, dict) or set(listing) != {'to', 'tables'}
            or listing['to'] != step['to'] or not isinstance(listing['tables'], dict)
            or set(listing['tables']) != set(data['tables'])):
        raise BaselineError('新增数据清单与升级记录不符：' + data['file'])
    keys = {}
    for name, values in listing['tables'].items():
        if (not isinstance(values, list) or len(values) != data['tables'][name]
                or not all(type(pk) in (str, int) for pk in values)
                or len(set(values)) != len(values)):
            raise BaselineError('新增数据清单主键重复、类型或数量不符：' + name)
        keys[name] = set(values)
    return keys


def load_history():
    steps = json.loads(HISTORY.read_text(encoding='utf-8'))
    validate_history(steps)
    return steps


def upgrade_sources(steps):
    releases = [*LEGACY, *(step['to'] for step in steps)]
    return {target: tuple(reversed(releases[:i])) for i, target in enumerate(releases) if i}


def textbook_changes(source, target, steps):
    """Combine skipped releases. Only published old hints may be replaced on a retry."""
    if source not in upgrade_sources(steps).get(target, ()):
        raise BaselineError('没有可用的基础包正向升级记录。')
    added, hints = set(), {}
    active = source in LEGACY
    if target not in LEGACY:
        for step in steps:
            if step['from'] == source:
                active = True
            if active:
                added.update(step['add'])
                for pk, old in step['memo'].items():
                    hints.setdefault(pk, set()).add(old)
            if step['to'] == target:
                break
    return added, hints


def data_changes(source, target, steps, directory=None):
    """Combine rows added by skipped releases; one primary key is added by one step only."""
    if source not in upgrade_sources(steps).get(target, ()):
        raise BaselineError('没有可用的基础包正向升级记录。')
    changes = {}
    active = source in LEGACY
    if target not in LEGACY:
        for step in steps:
            if step['from'] == source:
                active = True
            if active and step.get('data'):
                for name, keys in data_keys(step, directory).items():
                    if changes.setdefault(name, set()) & keys:
                        raise BaselineError('基础包升级记录中的新增主键重复：' + name)
                    changes[name] |= keys
            if step['to'] == target:
                break
    return changes
