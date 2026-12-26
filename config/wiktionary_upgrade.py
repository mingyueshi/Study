"""The one permitted change to an existing source: the internal Wiktionary correction.

The original release, its evidence and its source policy remain immutable. Only the
active pointer can move, after the old content has been checked in the write transaction.
"""
from .base_data import BaselineError

ORIGINAL_BASELINE = '5524e2d9e44db3276a8d506be7bdcdba48e5f79a5b752cb5d2a11f6e6c1b0004'
CORRECTED_BASELINE = 'f03a2a83a2acad0f94a8249a444c5bd4b9c860dde38d390b4d0d066f1eccf4a4'
SOURCE = 'lexicon_lexiconsource'
SOURCE_ID = 7
PREVIOUS = '3d35eeacd6f04b71b7560b904a4c42f3'
CORRECTED = '1aaa0d56201b4b0daf8769061c8a6849'
SWITCH = {'from': PREVIOUS, 'to': CORRECTED}
CONFLICT = 'Wiktionary 原版身份或内容与发布包不符，请核对本地修订，已保留原数据。'


def corrected_source(columns, row):
    """Return an expected source row with the single approved field changed, or None."""
    fields = dict(zip(columns, row, strict=True))
    if (fields['id'] != SOURCE_ID or fields['code'] != 'english-wiktionary'
            or fields['active_release_id'] != PREVIOUS or fields['public_allowed'] or not fields['enabled']):
        return None
    values = list(row)
    values[columns.index('active_release_id')] = CORRECTED
    return values


def validate_correction(step):
    if (step['from'] != ORIGINAL_BASELINE or step['to'] != CORRECTED_BASELINE
            or step['wiktionary'] != SWITCH
            or step.get('data', {}).get('tables', {}).get('lexicon_sourcerelease') != 1):
        raise BaselineError('Wiktionary 内部版本切换登记无效。')


def previous_keys(target, steps):
    """Check the original version's exact primary keys against the new package.

    Match decisions and historical audit events are independent of the source contents.
    They must never be replaced by the upgrade.
    """
    from .baseline_upgrades import data_keys
    if target not in {step['to'] for step in steps}:
        return {}
    for i, step in enumerate(steps):
        if 'wiktionary' in step:
            original = data_keys(steps[i - 1])
            if (original.get(SOURCE) != {SOURCE_ID} or original.get('lexicon_sourcerelease') != {PREVIOUS}
                    or data_keys(step).get('lexicon_sourcerelease') != {CORRECTED}):
                raise BaselineError('Wiktionary 版本与升级清单不符。')
            return {name: keys for name, keys in original.items()
                    if name not in ('lexicon_entrymatch', 'lexicon_lexiconaudit')}
        if step['to'] == target:
            break
    return {}


def sqlite_previous_keys(database, target):
    from .baseline_upgrades import load_history
    if not database.execute(
        "SELECT 1 FROM lexicon_lexiconsource WHERE id=? AND active_release_id=?", (SOURCE_ID, PREVIOUS)
    ).fetchone():
        return {}
    return previous_keys(target, load_history())
