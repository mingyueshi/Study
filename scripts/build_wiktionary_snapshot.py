"""构建 Wiktionary 第一批来源快照与范围文件。

按词头清单逐词读取 kaikki.org 的单词条目文件：缓存里已有就复用，缺少才下载进缓存。
快照只收英语词条（lang_code 为 en），每个词条一行，只留适配器和日后维护会用到的字段；
完整原文留在本机缓存，不进仓库。产出两个随 Git 保存的文件：
- data/lexicon/wiktionary-en-scope-v1-20261001.jsonl.gz：gzip（mtime=0），行按
  （词头小写、词头、原始行号）排序；同一份缓存重复构建字节一致（同一 zlib 版本），与用哪个 Python 运行无关。
- lexicon/sources/wiktionary-scope-v1.json：词头清单、每个原始文件的 SHA256、未取到清单、
  dump 与提取信息，供 import_lexicon --adapter wiktionary --selection 校验。

取数地址：https://kaikki.org/dictionary/English/meaning/<首字母>/<前两字母>/<URL 编码词头>.jsonl，
空格编码为 %20，目录段大小写随词头；kaikki.org 对个别词头只提供全小写路径，取数时先按原拼写、404 再试全小写。
实际取到文件的路径记在缓存的 paths.json 里并写进范围文件；早期下载的缓存用 --verify-paths 联网补记。
缓存文件名在不区分大小写的文件系统上也能区分 May 与 may。
脚本按名单逐个打开文件、不列目录，macOS 在 FAT 磁盘上生成的 ._* 伴生文件不会被读到。

用法：.venv/bin/python -I scripts/build_wiktionary_snapshot.py --selection <export_wiktionary_scope.cjs 的输出>
      [--cache-dir 目录] [--output 快照] [--scope-file 范围文件] [--workers 1-6] [--offline] [--verify-paths] [--check]
缓存是下载得到的不可信数据：本脚本只用标准库解析，不执行其中任何内容，请加 -I 运行。
--offline 只读缓存、不联网，缓存里没有的词头记入未取到清单；--check 用现有缓存重新计算并比对已生成的两个文件，不写任何文件。
"""
import argparse
import gzip
import hashlib
import io
import json
import os
import sys
import tempfile
import time
import urllib.error
import urllib.parse
import urllib.request
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
DEFAULT_OUTPUT = BASE / 'data/lexicon/wiktionary-en-scope-v1-20261001.jsonl.gz'
DEFAULT_SCOPE = BASE / 'lexicon/sources/wiktionary-scope-v1.json'
DEFAULT_CACHE = BASE / 'data/lexicon/wiktionary-cache'
DUMP_DATE, EXTRACTED_ON = '2026-10-01', '2026-10-30'
# kaikki.org 词典页写明的提取工具版本：19f9a30 是 wiktextract 的提交，6f96ddf 是 wikitextprocessor 的提交。
WIKTEXTRACT = {'commit': '19f9a30', 'wikitextprocessor_commit': '6f96ddf'}
MEANING_URL = 'https://kaikki.org/dictionary/English/meaning'
ENDPOINT = MEANING_URL + '/<first>/<first-two>/<url-encoded-headword>.jsonl'
USER_AGENT = 'Study-lexicon/1.0 (+https://github.com/mingyueshi/Study; Wiktionary snapshot build)'
MAX_FILE_BYTES = 64 * 1024 * 1024
ATTEMPTS, TIMEOUT, PAUSE = 3, 60, 0.15
RELATIONS = ('synonyms', 'antonyms', 'hypernyms', 'hyponyms', 'related', 'derived', 'coordinate_terms')


class BuildProblem(Exception):
    pass


def file_name(word):
    """缓存文件名：空格换成下划线，含大写字母时加 __caps，不区分大小写的文件系统上也能区分 May 与 may。"""
    return word.replace(' ', '_') + ('__caps' if any(ch.isupper() for ch in word) else '') + '.jsonl'


def url_for(word):
    encoded = urllib.parse.quote(word, safe='')
    return f'{MEANING_URL}/{urllib.parse.quote(word[0], safe="")}/{urllib.parse.quote(word[:2], safe="")}/{encoded}.jsonl'


def source_path(word):
    """原文定位：<首字母>/<前两字母>/<词头>.jsonl。词头原样，访问时逐段做 URL 编码。"""
    return f'{word[0]}/{word[:2]}/{word}.jsonl'


def source_file(word, paths):
    """快照里记录的原文定位；只在小写路径下取到的词头按 paths.json 记录的实际路径。"""
    return paths.get(word, source_path(word))


def load_paths(cache_dir):
    """缓存里实际取到文件的路径，只记与原拼写不同的词头。"""
    path = cache_dir / 'paths.json'
    if not path.is_file():
        return {}
    try:
        paths = json.loads(path.read_text(encoding='utf-8'))
    except (OSError, ValueError) as exc:
        raise BuildProblem(f'无法读取 {path}：{exc}') from exc
    if not isinstance(paths, dict) or not all(isinstance(k, str) and isinstance(v, str) for k, v in paths.items()):
        raise BuildProblem(f'{path} 需要是词头到路径的字符串映射。')
    return paths


def save_paths(cache_dir, paths):
    if paths:
        write_if_changed(cache_dir / 'paths.json', (json.dumps(paths, ensure_ascii=False, indent=2, sort_keys=True) + '\n').encode('utf-8'))


def dump(value):
    return json.dumps(value, ensure_ascii=False, separators=(',', ':'))


def gzip_bytes(payload):
    """由 Python 写 gzip 头，操作系统字节固定。Python 3.11 起 gzip.compress 在 mtime 为 0 时把头部交给 zlib，
    不同构建的 zlib 写出的字节不同，同一个快照换个 Python 运行摘要就不一样。"""
    buffer = io.BytesIO()
    with gzip.GzipFile(filename='', fileobj=buffer, mode='wb', compresslevel=9, mtime=0) as stream:
        stream.write(payload)
    return buffer.getvalue()


def load_selection(path):
    """读取 export_wiktionary_scope.cjs 的输出：{"description": ..., "headwords": [...]}。"""
    try:
        selection = json.loads(Path(path).read_text(encoding='utf-8'))
    except (OSError, ValueError) as exc:
        raise BuildProblem(f'无法读取词头清单 {path}：{exc}') from exc
    words = selection.get('headwords') if isinstance(selection, dict) else None
    if not isinstance(words, list) or not words or not all(isinstance(word, str) and word.strip() for word in words):
        raise BuildProblem('词头清单需要非空 headwords 字符串数组。')
    unusable = sorted({word for word in words if any(ch in word for ch in '/\\\r\n\x00')})
    if unusable:
        raise BuildProblem(f'词头含有不能进文件路径的字符：{unusable[:5]}')
    description = selection.get('description', '')
    if not isinstance(description, str):
        raise BuildProblem('词头清单的 description 需要是字符串。')
    # 排序不依赖清单文件的顺序，也不依赖系统区域设置。
    return description, sorted(set(words), key=lambda word: (word.lower(), word))


def parse_entries(data, label, *, word, lowercase_path=False):
    """逐行解析单词文件，返回 (行号, 对象)，只留英语词条；行号按文件里的物理行计。"""
    try:
        text = data.decode('utf-8')
    except UnicodeDecodeError as exc:
        raise BuildProblem(f'{label} 不是 UTF-8 文本：{exc}') from exc
    entries = []
    for number, line in enumerate(text.split('\n'), 1):
        if not line.strip():
            continue
        try:
            obj = json.loads(line)
        except ValueError as exc:
            raise BuildProblem(f'{label} 第 {number} 行不是合法 JSON：{exc}') from exc
        if not isinstance(obj, dict):
            raise BuildProblem(f'{label} 第 {number} 行不是 JSON 对象。')
        if obj.get('lang_code') == 'en':
            # 仅在实际访问了小写路径时接受小写变体，避免 May 与 may 的缓存串档。
            if obj.get('word') != word and not (lowercase_path and obj.get('word') == word.lower()):
                raise BuildProblem(f'{label} 第 {number} 行的英语词头与清单中的 {word} 不一致。')
            entries.append((number, obj))
    return entries


def item_list(obj, key, where):
    """可选的对象列表：缺省视为空；结构不符时中止，不静默丢弃上游数据。"""
    value = obj.get(key)
    if value is None:
        return []
    if not isinstance(value, list) or not all(isinstance(item, dict) for item in value):
        raise BuildProblem(f'{where} 的 {key} 不是对象数组。')
    return value


def tag_list(item):
    tags = item.get('tags')
    return [tag for tag in tags if isinstance(tag, str)] if isinstance(tags, list) else []


def text_of(value):
    return value if isinstance(value, str) and value else None


def with_tags(item):
    """条目里的 tags 为空时省略。"""
    tags = tag_list(item)
    return {'tags': tags} if tags else {}


def reduce_entry(obj, where):
    """单个词条的精简结果，空键省略。senses 与原文一一对应，没有可用字段的义项留空对象，行内序号不变。"""
    entry = {}
    for key in ('word', 'pos'):
        if text_of(obj.get(key)):
            entry[key] = obj[key]
    sounds = []
    for sound in item_list(obj, 'sounds', where):
        if text_of(sound.get('ipa')):
            sounds.append({'ipa': sound['ipa'], **with_tags(sound)})
    if sounds:
        entry['sounds'] = sounds
    forms = []
    for form in item_list(obj, 'forms', where):
        # 保留首版快照格式与原始标签以复现固定摘要。模板名称、空位等由适配器在导入时过滤。
        if text_of(form.get('form')) and 'table-tags' not in tag_list(form) and form['form'] != 'no-table-tags':
            forms.append({'form': form['form'], **with_tags(form)})
    if forms:
        entry['forms'] = forms
    senses = []
    for sense in item_list(obj, 'senses', where):
        lean = {}
        glosses = sense.get('glosses')
        if glosses is not None and not isinstance(glosses, list):
            raise BuildProblem(f'{where} 的 glosses 不是数组。')
        glosses = [gloss for gloss in glosses or [] if isinstance(gloss, str)]
        if glosses:
            lean['glosses'] = glosses
        tags = tag_list(sense)
        if tags:
            lean['tags'] = tags
        form_of = [item['word'] for item in item_list(sense, 'form_of', where) if text_of(item.get('word'))]
        if form_of:
            lean['form_of'] = form_of
        # 引用当代作品的例句在 Wiktionary 之外另有版权，只留自编例句的纯 ASCII 文本，每个义项最多两条。
        examples = [example['text'] for example in item_list(sense, 'examples', where)
                    if text_of(example.get('text')) and example['text'].isascii()
                    and example.get('type') != 'quotation' and not example.get('ref')][:2]
        if examples:
            lean['examples'] = examples
        senses.append(lean)
    if senses:
        entry['senses'] = senses
    # Mandarin 翻译按原顺序去重（同一写法只留第一次出现的义项提示）。
    seen, translations = set(), []
    for item in item_list(obj, 'translations', where):
        word = text_of(item.get('word'))
        if item.get('code') == 'cmn' and word and word not in seen:
            seen.add(word)
            translations.append({'word': word, **({'sense': item['sense']} if text_of(item.get('sense')) else {})})
    if translations:
        entry['translations_zh'] = translations
    relations = {}
    for key in RELATIONS:
        related = []
        for item in item_list(obj, key, where):
            word = text_of(item.get('word'))
            if not word:
                continue
            lean = {'word': word}
            if text_of(item.get('sense')):
                lean['sense'] = item['sense']
            lean.update(with_tags(item))
            related.append(lean)
        if related:
            relations[key] = related
    if relations:
        entry['relations'] = relations
    return entry


def fetch(url, label):
    """返回文件字节；404 返回 None；其余失败重试后仍不通则中止。"""
    failure = None
    for attempt in range(ATTEMPTS):
        try:
            request = urllib.request.Request(url, headers={'User-Agent': USER_AGENT})
            with urllib.request.urlopen(request, timeout=TIMEOUT) as response:
                data = response.read(MAX_FILE_BYTES + 1)
                final_url = response.geturl()
            # 地址只来自本脚本的白名单模式；重定向后仍须停在 kaikki.org 的 https 上。
            final = urllib.parse.urlparse(final_url)
            if final.scheme != 'https' or final.hostname != 'kaikki.org':
                raise BuildProblem(f'{label} 被重定向到非 kaikki.org 的地址：{final_url}')
            if len(data) > MAX_FILE_BYTES:
                raise BuildProblem(f'{label} 的文件超过 {MAX_FILE_BYTES} 字节。')
            # 截断或不是 JSONL 的内容不入缓存。
            parse_entries(data, f'{label} 的下载内容', word=label, lowercase_path=url != url_for(label))
            time.sleep(PAUSE)
            return data
        except urllib.error.HTTPError as error:
            if error.code == 404:
                return None
            failure = error
        except (urllib.error.URLError, OSError, ValueError) as error:
            failure = error
        time.sleep(2 * (attempt + 1))
    raise BuildProblem(f'{label} 下载失败（已试 {ATTEMPTS} 次）：{failure}')


def download(word):
    """先按词头原拼写取，404 时再试全小写路径；两处都没有记为未收录。返回 (词头, 字节或 None, 实际路径或 None)。"""
    for variant in dict.fromkeys([word, word.lower()]):
        data = fetch(url_for(variant), word)
        if data is not None:
            return word, data, source_path(variant) if variant != word else None
    return word, None, None


def probe(url):
    """HEAD 探测：200 返回 True，404 返回 False，其余结果重试后仍不明返回 None。"""
    for _ in range(ATTEMPTS):
        try:
            request = urllib.request.Request(url, headers={'User-Agent': USER_AGENT}, method='HEAD')
            with urllib.request.urlopen(request, timeout=TIMEOUT) as response:
                return response.status == 200
        except urllib.error.HTTPError as error:
            if error.code == 404:
                return False
        except (urllib.error.URLError, OSError):
            pass
        time.sleep(2)
    return None


def verify_paths(cache_dir, words, workers):
    """联网核对含大写字母的词头在 kaikki.org 的实际路径，把只在小写路径下存在的词头补记进 paths.json。"""
    paths = load_paths(cache_dir)
    pending = [word for word in words if any(ch.isupper() for ch in word) and word not in paths]

    def check(word):
        written = probe(url_for(word))
        return word, written, probe(url_for(word.lower())) if word.lower() != word else None

    unknown = 0
    with ThreadPoolExecutor(max_workers=workers) as pool:
        for word, written, lower in pool.map(check, pending):
            if written:
                continue
            if written is False and lower:
                paths[word] = source_path(word.lower())
            elif written is None or lower is None:
                unknown += 1
    save_paths(cache_dir, paths)
    if unknown:
        raise BuildProblem(f'{unknown} 个词头的路径因网络原因未能确认，请稍后重跑 --verify-paths。')
    return len(pending)


def fill_cache(cache_dir, words, workers):
    """把清单里缓存还没有的词头下载进缓存；写临时文件再改名，不留半截文件。实际取到文件的路径随时补记进 paths.json。"""
    cache_dir.mkdir(parents=True, exist_ok=True)
    stats, done, paths = Counter(), 0, load_paths(cache_dir)
    pool = ThreadPoolExecutor(max_workers=workers)
    try:
        for word, data, path in pool.map(download, words):
            stats['downloaded' if data else 'not_found'] += 1
            done += 1
            if data:
                replace_file(cache_dir / file_name(word), data)
            if path:
                # 下载中断后缓存里只剩文件，路径必须随时可查，所以发现即写。
                paths[word] = path
                save_paths(cache_dir, paths)
            if done % 200 == 0 or done == len(words):
                print(f'取数 {done}/{len(words)}', file=sys.stderr, flush=True)
    except BaseException:
        # 一个词头彻底失败就中止整次构建，不再排队后续请求。
        pool.shutdown(wait=False, cancel_futures=True)
        raise
    pool.shutdown(wait=True)
    return stats


def build(selection_path, cache_dir, snapshot_name, *, offline, workers):
    """返回 (快照 gzip 字节, 范围文件对象, 统计)。只读缓存；除补下载外不写缓存目录。"""
    description, headwords = load_selection(selection_path)
    absent = [word for word in headwords if not (cache_dir / file_name(word)).is_file()]
    downloads = Counter() if offline or not absent else fill_cache(cache_dir, absent, workers)
    paths = load_paths(cache_dir)
    lines, files, missing, stats = [], {}, [], Counter()
    origins = set()
    for word in headwords:
        path = cache_dir / file_name(word)
        if not path.is_file():
            missing.append(word)
            continue
        with path.open('rb') as handle:
            data = handle.read(MAX_FILE_BYTES + 1)
        if len(data) > MAX_FILE_BYTES:
            raise BuildProblem(f'{path} 超过 {MAX_FILE_BYTES} 字节。')
        checksum = hashlib.sha256(data).hexdigest()
        stats['cached_bytes'] += len(data)
        origin = source_file(word, paths)
        if origin not in (source_path(word), source_path(word.lower())):
            raise BuildProblem(f'{word} 的缓存路径与词头不一致。')
        if origin in origins:
            raise BuildProblem(f'{origin} 对应多个词头，请核对缓存和路径。')
        origins.add(origin)
        for number, obj in parse_entries(data, file_name(word), word=word, lowercase_path=origin != source_path(word)):
            line = {'source': {'file': origin, 'sha256': checksum}, 'line': number,
                    'entry': reduce_entry(obj, f'{file_name(word)} 第 {number} 行')}
            lines.append((word.lower(), word, number, line))
            stats['entries'] += 1
            stats['senses'] += len(obj.get('senses') or [])
        files[word] = checksum
    # 同一词头的行必须连续：小写相同但大小写不同的词头（May 与 may）用原拼写分先后。
    lines.sort(key=lambda item: item[:3])
    payload = ''.join(dump(line[3]) + '\n' for line in lines).encode('utf-8')
    compressed = gzip_bytes(payload)
    stats.update(files=len(files), missing=len(missing), snapshot_bytes=len(payload), snapshot_gzip_bytes=len(compressed))
    stats.update(downloads)
    scope = {'description': description, 'dump_date': DUMP_DATE, 'extracted_on': EXTRACTED_ON, 'wiktextract': WIKTEXTRACT,
             'endpoint': ENDPOINT, 'headwords': headwords, 'files': files, 'missing': missing,
             'paths': {word: paths[word] for word in headwords if word in paths},
             'snapshot': {'file': snapshot_name, 'sha256': hashlib.sha256(compressed).hexdigest()}}
    return compressed, scope, stats


def replace_file(path, data):
    """先写同目录的临时文件再改名，不留半截文件；权限按常规可读写的 0644，不沿用临时文件的 0600。"""
    temporary = None
    try:
        with tempfile.NamedTemporaryFile(dir=path.parent, prefix='.' + path.name + '.', delete=False) as handle:
            temporary = Path(handle.name)
            handle.write(data)
        os.chmod(temporary, 0o644)
        os.replace(temporary, path)
    finally:
        if temporary:
            temporary.unlink(missing_ok=True)


def write_if_changed(path, data):
    """内容相同就不写，保留已有文件的时间戳。"""
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.is_file() and path.read_bytes() == data:
        return False
    replace_file(path, data)
    return True


def main():
    parser = argparse.ArgumentParser(description='构建 Wiktionary 第一批来源快照与范围文件。')
    parser.add_argument('--selection', required=True, type=Path, help='export_wiktionary_scope.cjs 输出的词头清单')
    parser.add_argument('--cache-dir', type=Path, default=DEFAULT_CACHE, help='单词条目文件的本地缓存目录')
    parser.add_argument('--output', type=Path, default=DEFAULT_OUTPUT, help='快照输出路径')
    parser.add_argument('--scope-file', type=Path, default=DEFAULT_SCOPE, help='范围文件输出路径')
    parser.add_argument('--workers', type=int, default=6, help='下载并发数，1–6')
    parser.add_argument('--offline', action='store_true', help='只读缓存、不联网；缓存里没有的词头记入未取到清单')
    parser.add_argument('--verify-paths', action='store_true', help='联网核对含大写字母词头的实际路径，补记缓存里的 paths.json')
    parser.add_argument('--check', action='store_true', help='只校验已有的快照和范围文件，不写任何文件')
    args = parser.parse_args()
    if not 1 <= args.workers <= 6:
        parser.error('--workers 应在 1–6 之间。')
    if args.verify_paths and (args.check or args.offline):
        parser.error('--verify-paths 需要联网并可能写入缓存，不能与 --check 或 --offline 同用。')
    checking = args.check
    try:
        verified = 0
        if args.verify_paths:
            verified = verify_paths(args.cache_dir, load_selection(args.selection)[1], args.workers)
        compressed, scope, stats = build(args.selection, args.cache_dir, Path(args.output).name,
                                         offline=args.offline or checking, workers=args.workers)
        if stats.get('downloaded'):
            print(f'提示：本次新下载了 {stats["downloaded"]} 个文件，其余沿用缓存。范围文件只记一个 dump 日期；'
                  'kaikki.org 换了 dump 时请清空缓存后整体重建，避免新旧 dump 混用。', file=sys.stderr)
        scope_bytes = (json.dumps(scope, ensure_ascii=False, indent=2) + '\n').encode('utf-8')
        if checking:
            for path, data in ((args.output, compressed), (args.scope_file, scope_bytes)):
                if not path.is_file():
                    raise BuildProblem(f'尚未生成：{path}')
                if path.read_bytes() != data:
                    raise BuildProblem(f'与当前缓存和词头清单不一致：{path}')
        else:
            changed = [path.name for path, data in ((args.output, compressed), (args.scope_file, scope_bytes)) if write_if_changed(path, data)]
        report = {'check': checking, 'changed': [] if checking else changed, 'headwords': len(scope['headwords']),
                  'missing': scope['missing'], 'paths_verified': verified, **dict(sorted(stats.items())), 'snapshot': scope['snapshot'],
                  'scope_file': Path(args.scope_file).name}
        print(json.dumps(report, ensure_ascii=False, indent=1))
    except BuildProblem as exc:
        print(f'构建失败：{exc}', file=sys.stderr)
        sys.exit(1)


if __name__ == '__main__':
    main()
