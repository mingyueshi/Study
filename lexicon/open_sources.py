"""Pinned public-source adapters. Selection never grants publication permission."""
import gzip
import hashlib
import json
import re
import xml.etree.ElementTree as ET
from pathlib import Path
from zipfile import ZipFile
from .importing import ImportProblem, digest

ROOT = Path(__file__).resolve().parent


def registry():
    return json.loads((ROOT / 'sources/registry.json').read_text(encoding='utf-8'))


def release_notices(release):
    """Resolve archived notices by data digest, independently of the latest registry."""
    archive = json.loads((ROOT / 'notices/index.json').read_text(encoding='utf-8'))
    documents = {}
    for asset in release.source_files.values():
        if not isinstance(asset, dict):
            continue
        for notice in archive.get(release.source.code, {}).get(asset.get('sha256'), []):
            path = ROOT / 'notices' / notice['file']
            data = path.read_bytes()
            if hashlib.sha256(data).hexdigest() != notice['sha256']:
                raise ImportProblem('归档许可文本摘要不符。')
            documents[notice['file']] = data.decode('utf-8')
    return list(documents.items())


def verified_file(adapter, filename):
    spec = registry()[adapter]
    data = Path(filename).read_bytes()
    if hashlib.sha256(data).hexdigest() != spec['sha256']:
        raise ImportProblem('文件与已固定的官方版本摘要不符；请核对新版本并更新来源登记。')
    for asset in spec.get('auxiliary', []):
        if hashlib.sha256(Path(filename).with_name(asset['file']).read_bytes()).hexdigest() != asset['sha256']:
            raise ImportProblem('配套属性文件摘要不符。')
    return spec


def make_manifest(spec, records, scope):
    files = {s['file']: {'sha256': s['sha256'], 'url': s['url'], 'version': spec['version']} for s in [spec, *spec.get('auxiliary', [])]}
    return {'schema_version': 1, 'source': spec['source'],
            'version': spec['version'] + '-' + scope, 'adapter': spec['source']['code'] + '-v1',
            'source_files': files,
            'records': records}


def unihan_manifest(filename):
    spec = verified_file('unihan', filename)
    radicals = {}
    for line in Path(filename).with_name(spec['auxiliary'][0]['file']).read_text().splitlines():
        if line.strip() and not line.startswith('#'):
            number, glyph, unified = [v.strip() for v in line.split(';')]
            radicals[number] = {'character': chr(int(unified, 16)), 'source_line': line}
    return make_manifest(spec, parse_unihan(filename, version=spec['version'], radicals=radicals), 'iicore-v1')


def parse_unihan(filename, *, version, radicals=None):
    wanted = {'kIICore', 'kMandarin', 'kDefinition', 'kTotalStrokes', 'kRSUnicode', 'kTraditionalVariant', 'kSimplifiedVariant'}
    chars = {}
    with ZipFile(filename) as archive:
        if sum(f.file_size for f in archive.infolist()) > 100_000_000:
            raise ImportProblem('Unihan 解压大小超限。')
        for name in archive.namelist():
            if not re.fullmatch(r'Unihan_[A-Za-z]+\.txt', name):
                continue
            text = archive.read(name).decode('utf-8')
            if f'# Unicode Version {version}' not in text[:2000]:
                raise ImportProblem('Unihan 内部版本声明不符。')
            for number, line in enumerate(text.splitlines(), 1):
                if not line or line.startswith('#'):
                    continue
                code, field, value = line.split('\t', 2)
                if field not in wanted:
                    continue
                if not re.fullmatch(r'U\+[0-9A-F]{4,6}', code):
                    raise ImportProblem('Unihan 码位格式错误。')
                raw = chars.setdefault(code, {'codepoint': code, 'fields': {}, 'source_lines': {}})
                if field in raw['fields']:
                    raise ImportProblem('Unihan 字段重复。')
                raw['fields'][field] = value
                raw['source_lines'][field] = {'file': name, 'line': number, 'text': line}
    rows = []
    for code, raw in sorted(chars.items()):
        fields = raw['fields']
        if 'kIICore' not in fields:
            continue
        raw['character'] = chr(int(code[2:], 16))
        readings = fields.get('kMandarin', '').split()
        raw['readings'] = [{'value': value, 'region': ('CN' if i == 0 else 'TW') if len(readings) == 2 else ''} for i, value in enumerate(readings)]
        # Explicit adapter projections; the exact input lines remain alongside them.
        raw['definition'] = fields.get('kDefinition', '')
        raw['variants'] = {}
        for field in ('kTraditionalVariant', 'kSimplifiedVariant'):
            raw['variants'][field] = [chr(int(token[2:], 16)) for token in fields.get(field, '').split() if re.fullmatch(r'U\+[0-9A-F]{4,6}', token)]
        raw['transform'] = '码位转字形；kMandarin 按官方 CN/TW 顺序拆分；简繁码位转字符；缺失定义留空。'
        raw['radicals'], raw['radical_evidence'] = [], []
        for component in fields.get('kRSUnicode', '').split():
            number, strokes = component.split('.', 1)
            mapped = (radicals or {}).get(number)
            if mapped:
                raw['radicals'].append(f'{mapped["character"]} · 部外{strokes}画')
                raw['radical_evidence'].append({'index': component, **mapped})
        properties = {'codepoint': code, 'readings': raw['readings'], 'traditional': raw['variants']['kTraditionalVariant'],
                      'simplified': raw['variants']['kSimplifiedVariant'], 'radicals': raw['radicals']}
        paths = {'headword': '/character', 'definition': '/definition', 'properties.codepoint': '/codepoint',
                 'properties.readings': '/readings', 'properties.radicals': '/radicals', 'properties.traditional': '/variants/kTraditionalVariant', 'properties.simplified': '/variants/kSimplifiedVariant'}
        for field, prop in [('kTotalStrokes', 'strokes'), ('kRSUnicode', 'radical_strokes')]:
            if field in fields:
                properties[prop] = fields[field]
                paths['properties.' + prop] = '/fields/' + field
        pron = {'value': '', 'system': 'pinyin', 'region': 'CN'}
        if readings:
            pron['value'] = readings[0]
            paths['pronunciation'] = '/readings/0/value'
        forms = [{'text': value, 'role': 'variant', 'source_path': f'/variants/{field}/{i}'}
                 for field, values in raw['variants'].items() for i, value in enumerate(values)]
        rows.append({'key': code, 'entry_key': code, 'language': 'zh', 'kind': 'character', 'headword': raw['character'],
                     'gloss_language': 'en', 'definition': raw['definition'], 'pronunciation': pron,
                     'properties': properties, 'forms': forms, 'raw': raw, 'field_paths': paths})
    if not rows:
        raise ImportProblem('未找到 IICore 汉字。')
    return rows


def oewn_manifest(filename, selection_file):
    spec = verified_file('oewn', filename)
    selection = json.loads(Path(selection_file).read_text(encoding='utf-8'))
    words = selection.get('headwords')
    if not isinstance(words, list) or not words or not all(isinstance(w, str) and w.strip() for w in words):
        raise ImportProblem('词形范围清单需要非空 headwords 数组。')
    rows = parse_oewn(filename, version=spec['version'], headwords=set(words))
    result = make_manifest(spec, rows, 'scope-' + digest(selection)[:16])
    result['source_files']['selection'] = {'sha256': digest(selection), 'headwords': sorted(set(words)), 'description': selection.get('description', '')}
    matched = {r['headword'] for r in rows} | {f['text'] for r in rows for f in r['forms']}
    result['selection_report'] = {'requested': len(set(words)), 'matched': len(set(words) & matched), 'missing': sorted(set(words) - matched)}
    return result


def element_data(element):
    return {'tag': element.tag, 'attributes': dict(element.attrib), 'text': element.text or '',
            'children': [element_data(child) for child in element]}


def parse_oewn(filename, *, version, headwords):
    with gzip.open(filename, 'rb') as stream:
        data = stream.read(140_000_001)
    # 实体扩展攻击需要字面的 <!ENTITY 声明；连同 <!DOCTYPE 一起在字节层拒绝，
    # expat 因此只在无 DTD 的纯标签流上解析，网络来源另经 SHA256 固定。
    if len(data) > 140_000_000 or b'<!DOCTYPE' in data or b'<!ENTITY' in data:
        raise ImportProblem('Wordnet XML 大小超限或含 DTD／实体声明。')
    lexicon = ET.fromstring(data).find('Lexicon')
    if lexicon is None or lexicon.get('version') != version or lexicon.get('language') != 'en':
        raise ImportProblem('Wordnet 内部版本或语言不符。')
    synsets = {s.get('id'): s for s in lexicon.findall('Synset')}
    rows = []
    for entry in lexicon.findall('LexicalEntry'):
        lemma = entry.find('Lemma')
        forms = [f.get('writtenForm') for f in entry.findall('Form')]
        if lemma is None or not ({lemma.get('writtenForm'), *forms} & headwords):
            continue
        word, pos = lemma.get('writtenForm'), lemma.get('partOfSpeech')
        pronunciations = [{'value': p.text or '', 'region': p.get('variety', ''), 'notation': p.get('notation', '')} for p in lemma.findall('Pronunciation')]
        for sense in entry.findall('Sense'):
            synset = synsets.get(sense.get('synset'))
            if synset is None:
                raise ImportProblem('Wordnet 义项引用的 synset 不存在。')
            definitions = synset.findall('Definition')
            if not definitions:
                raise ImportProblem('Wordnet synset 缺少定义。')
            raw = {'entry_id': entry.get('id'), 'sense_id': sense.get('id'), 'synset_id': synset.get('id'),
                   'headword': word, 'pos': pos, 'definition': '\n\n'.join(d.text or '' for d in definitions),
                   'examples': [x.text or '' for x in synset.findall('Example')], 'forms': forms,
                   'pronunciations': pronunciations, 'lexicon': dict(lexicon.attrib),
                   'source_entry': element_data(entry), 'source_synset': element_data(synset),
                   'transform': '按 LexicalEntry/Sense/Synset ID 连接原文；同义集多条定义按原顺序分段保留；保留词性、例句与词形，未翻译。'}
            paths = {'headword': '/headword', 'definition': '/definition', 'pos': '/pos', 'properties.examples': '/examples',
                     'properties.synset': '/synset_id', 'properties.source_entry': '/entry_id'}
            # Do not guess the notation or combine different dialects into one slot.
            pron = {'value': '', 'system': 'ipa', 'region': ''}
            if len(pronunciations) == 1 and pronunciations[0]['notation'] in ('', 'ipa'):
                pron['value'], pron['region'] = pronunciations[0]['value'], pronunciations[0]['region']
                paths['pronunciation'] = '/pronunciations/0/value'
            rows.append({'key': sense.get('id'), 'entry_key': entry.get('id'), 'language': 'en',
                         'kind': 'phrase' if ' ' in word else 'word', 'headword': word, 'gloss_language': 'en',
                         'definition': raw['definition'], 'pos': pos, 'pronunciation': pron,
                         'properties': {'examples': raw['examples'], 'synset': raw['synset_id'], 'source_entry': raw['entry_id']},
                         'forms': [{'text': value, 'role': 'inflection', 'source_path': f'/forms/{i}'} for i, value in enumerate(forms)],
                         'raw': raw, 'field_paths': paths})
    if not rows:
        raise ImportProblem('当前词形范围未匹配任何 Wordnet 义项。')
    return rows


# Senses unsuitable for children or outside modern standard usage are not imported.
# `dated` and `nonstandard` are relative to a region (fortnight is dated only in US English, apologise is
# the non-Oxford spelling), so those senses stay and keep their tags for review.
WIKTIONARY_NOISE = {'archaic', 'obsolete', 'rare', 'dialectal', 'slang', 'vulgar', 'offensive', 'obscene', 'proscribed',
                    'misspelling', 'in-compounds', 'historical', 'derogatory', 'slur', 'disparaging'}
# Affixes and symbols are not imported as entries. The combining form is written both with a space and with
# an underscore in extracted data, so both spellings are listed.
WIKTIONARY_SKIP_POS = {'prefix', 'suffix', 'affix', 'character', 'symbol', 'punct', 'abbrev', 'circumfix', 'infix',
                       'interfix', 'combining form', 'combining_form', 'romanization', 'letter', 'number'}
# Only an explicit dialect tag makes a pronunciation region; untagged IPA is never assigned one.
WIKTIONARY_UK_TAGS, WIKTIONARY_US_TAGS = {'Received-Pronunciation', 'UK', 'British', 'England'}, {'General-American', 'US'}
WIKTIONARY_LIMIT = 200_000_000


def wiktionary_manifest(filename, selection_file):
    spec = verified_file('wiktionary', filename)
    selection = json.loads(Path(selection_file).read_text(encoding='utf-8'))
    words = selection.get('headwords') if isinstance(selection, dict) else None
    if not isinstance(words, list) or not words or not all(isinstance(w, str) and w.strip() for w in words):
        raise ImportProblem('词头范围清单需要非空 headwords 数组。')
    if not isinstance(selection.get('snapshot'), dict) or selection['snapshot'].get('sha256') != spec['sha256']:
        raise ImportProblem('词头范围清单记录的快照摘要与当前快照不符；请用同一份缓存重新生成。')
    rows = parse_wiktionary(filename, selection=selection)
    result = make_manifest(spec, rows, 'scope-' + digest(selection)[:16] + '-v2')
    result['adapter'] = 'english-wiktionary-v2'
    result['source_files']['selection'] = {'sha256': digest(selection), 'headwords': sorted(set(words)), 'description': selection.get('description', '')}
    matched = {r['headword'] for r in rows}
    result['selection_report'] = {'requested': len(set(words)), 'matched': len(set(words) & matched), 'missing': sorted(set(words) - matched)}
    return result


def wiktionary_regions(tags):
    tag_set = set(tags)
    regions = []
    if tag_set & WIKTIONARY_UK_TAGS:
        regions.append('en-GB')
    if tag_set & WIKTIONARY_US_TAGS:
        regions.append('en-US')
    return regions


def wiktionary_list(value, kind, where):
    """A list field of the snapshot: absent means empty, a wrong shape raises instead of leaving a half import."""
    if value is None:
        return []
    if not isinstance(value, list) or not all(isinstance(item, kind) for item in value):
        raise ImportProblem(f'Wiktionary 快照的 {where} 不是{"对象" if kind is dict else "字符串"}数组。')
    return value


def wiktionary_dedupe(items):
    seen, out = set(), []
    for item in items:
        mark = digest(item)
        if mark not in seen:
            seen.add(mark)
            out.append(item)
    return out


def wiktionary_records(word, entries):
    """One record per sense. The full source stays in the snapshot; a record keeps only used fields and its line.

    Entries of one headword and part of speech may have different pronunciations.
    Only forms and Chinese translation candidates are shared by the group.
    """
    rows = []
    groups = {}
    for number, entry, path in entries:
        pos = entry.get('pos', '')
        if not isinstance(pos, str):
            raise ImportProblem(f'{word} 的词性不是字符串。')
        groups.setdefault(pos, []).append((number, entry, path))
    for pos, members in groups.items():
        readings, forms, translations = [], [], []
        for _, entry, _ in members:
            ipa, untagged = {}, set()
            for sound in wiktionary_list(entry.get('sounds'), dict, f'{word} sounds'):
                value = sound.get('ipa')
                if not value:
                    continue
                if not isinstance(value, str):
                    raise ImportProblem(f'{word} 的音标不是字符串。')
                regions = wiktionary_regions(wiktionary_list(sound.get('tags'), str, f'{word} 音标标签'))
                if not regions:
                    untagged.add(value)
                for region in regions:
                    ipa.setdefault(region, value)
            readings.append((ipa, sorted(untagged)))
            for form in wiktionary_list(entry.get('forms'), dict, f'{word} forms'):
                tags = wiktionary_list(form.get('tags'), str, f'{word} 词形标签')
                # Inflection-table plumbing is not a word form.
                text = form.get('form')
                if (isinstance(text, str) and text.strip() not in {'', '-', '–', '—', 'no-table-tags'}
                        and not {'table-tags', 'inflection-template'}.intersection(tags)):
                    forms.append({'form': text, 'tags': tags})
            for item in wiktionary_list(entry.get('translations_zh'), dict, f'{word} translations_zh'):
                if not isinstance(item.get('word'), str) or not item['word']:
                    raise ImportProblem(f'{word} 的中文翻译缺少词。')
                if item.get('sense') is not None and not isinstance(item['sense'], str):
                    raise ImportProblem(f'{word} 的中文翻译义项提示不是字符串。')
                translations.append({'word': item['word'], 'sense': item.get('sense') or ''})
        forms, translations = wiktionary_dedupe(forms), wiktionary_dedupe(translations)
        # v1 chose a single region for the entire group. Its binding is immutable:
        # only the senses whose region changes need a new pronunciation slot.
        previous_region = next((r for r in ('en-GB', 'en-US') if any(r in ipa for ipa, _ in readings)), '')
        first = len(rows)
        for ordinal, (number, entry, path) in enumerate(members):
            ipa, untagged = readings[ordinal]
            region = next((r for r in ('en-GB', 'en-US') if r in ipa), '')
            first_in_entry = len(rows)
            for index, sense in enumerate(wiktionary_list(entry.get('senses'), dict, f'{word} senses')):
                tags = wiktionary_list(sense.get('tags'), str, f'{word} 义项标签')
                if WIKTIONARY_NOISE & set(tags):
                    continue
                glosses = wiktionary_list(sense.get('glosses'), str, f'{word} glosses')
                if not glosses:
                    continue
                raw = {'word': word, 'pos': pos, 'sense': {'glosses': glosses, 'tags': tags},
                       'source': {'file': path, 'line': number}}
                paths = {'headword': '/word', 'definition': '/sense/glosses/0'}
                definition = '\n\n'.join(glosses)
                if len(glosses) > 1:
                    raw['definition'] = definition
                    raw['transform'] = '按原顺序分段保留 sense.glosses 中的各层释义。'
                    paths['definition'] = '/definition'
                properties = {}
                if pos:
                    paths['pos'] = '/pos'
                if tags:
                    paths['properties.tags'] = '/sense/tags'
                    properties['tags'] = tags
                # British IPA fills the pronunciation slot, American only when British is absent; untagged IPA stays in raw.ipa_untagged.
                pron = {'value': ipa.get(region, ''), 'system': 'ipa', 'region': region}
                if region:
                    raw['ipa'] = ipa
                    paths['pronunciation'] = f'/ipa/{region}'
                if untagged and len(rows) == first_in_entry:
                    raw['ipa_untagged'] = untagged
                key = f'{word}|{pos}|e{ordinal}|{index}'
                if region != previous_region:
                    key += f'|ipa:{region or "none"}'
                rows.append({'key': key, 'entry_key': f'{word}|{pos}', 'language': 'en',
                             'kind': 'phrase' if ' ' in word else 'word', 'headword': word, 'gloss_language': 'en',
                             'definition': definition, 'pos': pos, 'pronunciation': pron, 'properties': properties,
                             'forms': [], 'raw': raw, 'field_paths': paths})
        # Forms and Chinese translations hang on the first record of the group only.
        if len(rows) > first:
            if forms:
                rows[first]['raw']['forms'] = forms
                rows[first]['forms'] = [{'text': form['form'], 'role': 'inflection', 'source_path': f'/forms/{i}/form'}
                                        for i, form in enumerate(forms)]
            if translations:
                rows[first]['raw']['translations_zh'] = translations
    return rows


def parse_wiktionary(snapshot_path, *, selection):
    words = selection.get('headwords') if isinstance(selection, dict) else None
    if not isinstance(words, list) or not words or not all(isinstance(w, str) and w.strip() for w in words):
        raise ImportProblem('词头范围清单需要非空 headwords 数组。')
    files = selection.get('files')
    if not isinstance(files, dict) or not all(isinstance(k, str) and k.strip() and isinstance(v, str) and re.fullmatch(r'[0-9a-f]{64}', v) for k, v in files.items()):
        raise ImportProblem('词头范围清单缺少每个原始文件摘要的 files。')
    paths = selection.get('paths', {})
    if not isinstance(paths, dict) or not all(word in files and isinstance(path, str) for word, path in paths.items()):
        raise ImportProblem('词头范围清单的 paths 需要是词头到实际取数路径的映射。')
    # kaikki.org serves a few headwords only under an all-lowercase path. The selection records where each
    # headword was fetched from, so a snapshot line finds its headword by that actual path.
    owners = {paths.get(word) or f'{word[0]}/{word[:2]}/{word}.jsonl': word for word in files}
    if len(owners) != len(files):
        raise ImportProblem('Wiktionary 快照的原文路径不能对应多个词头。')
    wanted = set(words)
    try:
        with gzip.open(snapshot_path, 'rb') as stream:
            data = stream.read(WIKTIONARY_LIMIT + 1)
            text = data.decode('utf-8')
    except (OSError, EOFError, ValueError) as exc:
        raise ImportProblem(f'无法读取 Wiktionary 快照：{exc}') from exc
    if len(data) > WIKTIONARY_LIMIT:
        raise ImportProblem('Wiktionary 快照解压大小超限。')
    # The snapshot is sorted by headword with each headword's lines adjacent. The headword comes from the
    # source path <first>/<first two>/<headword>.jsonl, not entry.word (kaikki.org lowercases some pages).
    headwords, current = {}, None
    for number, line in enumerate(text.split('\n'), 1):
        if not line.strip():
            continue
        try:
            item = json.loads(line)
        except ValueError as exc:
            raise ImportProblem(f'Wiktionary 快照第 {number} 行不是合法 JSON。') from exc
        if not isinstance(item, dict) or not isinstance(item.get('source'), dict) or not isinstance(item.get('entry'), dict):
            raise ImportProblem(f'Wiktionary 快照第 {number} 行格式不正确。')
        source, entry = item['source'], item['entry']
        match = re.fullmatch(r'(.{1,2})/(.{1,2})/(.+)\.jsonl', source.get('file') if isinstance(source.get('file'), str) else '')
        if not match or match[1] != match[3][:1] or match[2] != match[3][:2] or type(item.get('line')) is not int or item['line'] < 1 \
                or not isinstance(source.get('sha256'), str):
            raise ImportProblem(f'Wiktionary 快照第 {number} 行的原文定位格式不正确。')
        word = owners.get(source['file'])
        if word is None or word not in wanted:
            raise ImportProblem(f'Wiktionary 快照含词头范围外的词条：{match[3]}。')
        if match[3] not in (word, word.lower()) or entry.get('word') not in (word, match[3]):
            raise ImportProblem(f'Wiktionary 快照第 {number} 行的词头与原文路径不一致。')
        if files.get(word) != source['sha256']:
            raise ImportProblem(f'{word} 的原始文件摘要与范围文件不符。')
        if word in headwords and current != word:
            raise ImportProblem(f'Wiktionary 快照中 {word} 的行必须连续。')
        headwords.setdefault(word, []).append((item['line'], entry, source['file']))
        current = word
    rows = []
    for word, entries in headwords.items():
        used = [item for item in entries if (item[1].get('pos') or '') not in WIKTIONARY_SKIP_POS]
        rows.extend(wiktionary_records(word, used))
    if not rows:
        raise ImportProblem('当前词头范围未匹配任何 Wiktionary 义项。')
    return rows
