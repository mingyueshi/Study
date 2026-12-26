import gzip
import hashlib
import io
import json
import tempfile
from copy import deepcopy
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
from zipfile import ZipFile
from django.core.exceptions import ValidationError
from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import TestCase
from lexicon.importing import ImportProblem, digest, raw_value, stage_manifest
from lexicon.models import EntryForm, LexicalEntry, LexiconAudit, Pronunciation, Sense
from lexicon.open_sources import (parse_oewn, parse_unihan, parse_wiktionary, registry, release_notices, verified_file,
                                  wiktionary_manifest, wiktionary_records)
from lexicon.services import activate_release, review_objects, revise
from scripts import build_wiktionary_snapshot as builder
from .helpers import allow_public, manifest, row


def wiktionary_entries():
    """A hand-made bank headword: two noun entries of different etymology, a verb entry and an affix."""
    def sense(*glosses, **extra):
        return {'glosses': list(glosses), **extra}
    return [
        (1, {'word': 'bank', 'pos': 'noun',
             'sounds': [{'ipa': '/bæŋk/', 'tags': ['Received-Pronunciation']}, {'ipa': '/bæŋk/', 'tags': ['General-American']}, {'ipa': '/bæŋŋk/'}],
             'forms': [{'form': 'banks', 'tags': ['plural']}],
             'senses': [sense('A financial institution.', tags=['countable'], examples=['I keep money here.', 'Quoted copyrighted sentence.']),
                        sense('An old sense.', tags=['obsolete']), sense('A rude sense.', tags=['vulgar'])],
             'translations_zh': [{'word': '银行', 'sense': '金融机构'}]}),
        (2, {'word': 'bank', 'pos': 'verb', 'sounds': [{'ipa': '/bæŋk/', 'tags': ['US']}], 'senses': [sense('To tilt sideways.')]}),
        (3, {'word': 'bank', 'pos': 'noun', 'sounds': [{'ipa': '/bɑːŋk/'}], 'senses': [sense('The edge of a river.', tags=['countable'])],
             'translations_zh': [{'word': '河岸'}]}),
        (4, {'word': 'bank', 'pos': 'prefix', 'senses': [sense('Related to banks.')]}),
    ]


def wiktionary_fixture(folder, entries, checksum=None, recorded=None, file='b/ba/bank.jsonl'):
    """Write entries as a small gzip (mtime=0) snapshot; return (snapshot path, matching selection). recorded is the original-file digest noted in the selection."""
    checksum = checksum or hashlib.sha256(b'original per-word file').hexdigest()
    lines = [{'source': {'file': file, 'sha256': checksum}, 'line': number, 'entry': entry} for number, entry in entries]
    payload = ''.join(json.dumps(line, ensure_ascii=False, separators=(',', ':')) + '\n' for line in lines).encode('utf-8')
    snapshot = Path(folder) / 'snapshot.jsonl.gz'
    snapshot.write_bytes(gzip.compress(payload, compresslevel=9, mtime=0))
    selection = {'description': '测试词头范围', 'headwords': ['bank'], 'files': {'bank': recorded or checksum},
                 'snapshot': {'file': snapshot.name, 'sha256': hashlib.sha256(snapshot.read_bytes()).hexdigest()}}
    return snapshot, selection


def wiktionary_rows(entries, **options):
    with tempfile.TemporaryDirectory() as folder:
        snapshot, selection = wiktionary_fixture(folder, entries, **options)
        return parse_wiktionary(snapshot, selection=selection), selection


class OpenAdapterTests(TestCase):
    def test_unihan_fields_radicals_variants_and_missing_data_keep_evidence(self):
        data = '# Unicode Version 18.0.0\nU+5B66\tkIICore\tAGJ\nU+5B66\tkMandarin\txué\nU+5B66\tkDefinition\tlearning\nU+5B66\tkRSUnicode\t39.5\nU+5B66\tkTotalStrokes\t8\nU+5B66\tkTraditionalVariant\tU+5B78\nU+20000\tkIICore\tAG\n'
        with tempfile.TemporaryDirectory() as folder:
            file = Path(folder) / 'Unihan.zip'
            with ZipFile(file, 'w') as z:
                z.writestr('Unihan_Readings.txt', data)
            rows = parse_unihan(file, version='18.0.0', radicals={'39': {'character': '子', 'source_line': '39; 2F26; 5B50'}})
        release, _ = stage_manifest(manifest(rows))
        record = release.records.get(headword='学')
        self.assertEqual(record.properties['radicals'], ['子 · 部外5画'])
        self.assertEqual(record.properties['traditional'], ['學'])
        self.assertEqual(record.raw['source_lines']['kDefinition']['text'], 'U+5B66\tkDefinition\tlearning')
        self.assertEqual(record.pronunciation_key, 'xue')
        self.assertEqual(release.records.get(headword='\U00020000').definition, '')

    def test_oewn_source_entry_groups_senses_and_preserves_form_definition_and_example(self):
        xml = b'''<LexicalResource><Lexicon version="2025" language="en"><LexicalEntry id="foot-n"><Lemma writtenForm="foot" partOfSpeech="n"/><Form writtenForm="feet"/><Sense id="foot-1" synset="s1"/><Sense id="foot-2" synset="s2"/></LexicalEntry><Synset id="s1"><Definition>A body part.</Definition><Definition>Another source wording.</Definition><Example>My foot.</Example></Synset><Synset id="s2"><Definition>A unit.</Definition></Synset></Lexicon></LexicalResource>'''
        with tempfile.TemporaryDirectory() as folder:
            file = Path(folder) / 'data.xml.gz'; file.write_bytes(gzip.compress(xml))
            rows = parse_oewn(file, version='2025', headwords={'feet'})
        release, _ = stage_manifest(manifest(rows), batch_size=1)
        self.assertEqual(LexicalEntry.objects.count(), 1)
        self.assertEqual(Sense.objects.count(), 2)
        self.assertEqual(release.records.get(binding__external_key='foot-1').definition, 'A body part.\n\nAnother source wording.')
        self.assertEqual(EntryForm.objects.filter(text='feet').count(), 2)
        from lexicon.queries import record_order
        records = list(release.records.select_related('release__source', 'binding'))
        # Source order, rather than alphabetical key or UUID, determines previews.
        for record in records:
            record.raw['source_entry']['children'] = [
                {'tag': 'Sense', 'attributes': {'id': 'foot-2'}}, {'tag': 'Sense', 'attributes': {'id': 'foot-1'}}]
        self.assertEqual(sorted(records, key=record_order)[0].binding.external_key, 'foot-2')
        new, _ = stage_manifest(manifest(rows, version='v2'))
        self.assertEqual(set(release.records.values_list('binding__sense_id', flat=True)), set(new.records.values_list('binding__sense_id', flat=True)))
        self.assertEqual(LexicalEntry.objects.count(), 1)

    def test_pinned_download_rejects_changed_file_without_overwrite(self):
        with tempfile.TemporaryDirectory() as folder:
            file = Path(folder) / registry()['unihan']['file']; file.write_bytes(b'changed')
            with self.assertRaises(ImportProblem): verified_file('unihan', file)
            with self.assertRaises(CommandError): call_command('fetch_lexicon', 'unihan', output_dir=Path(folder), stdout=io.StringIO())
            self.assertEqual(file.read_bytes(), b'changed')

    def test_xml_entity_declarations_are_not_processed(self):
        with tempfile.TemporaryDirectory() as folder:
            file = Path(folder) / 'data.gz'; file.write_bytes(gzip.compress(b'<!DOCTYPE x [<!ENTITY bad SYSTEM "file:///etc/passwd">]><x/>'))
            with self.assertRaises(ImportProblem): parse_oewn(file, version='2025', headwords={'x'})

    def test_archived_notices_survive_registry_upgrade_and_detect_file_changes(self):
        spec = registry()['oewn']
        release = SimpleNamespace(source=SimpleNamespace(code=spec['source']['code']),
                                  source_files={spec['file']: {'sha256': spec['sha256']}})
        with patch('lexicon.open_sources.registry', return_value={}):
            self.assertEqual({name for name, _ in release_notices(release)}, set(spec['notices']))
        with patch.object(Path, 'read_bytes', return_value=b'changed license'):
            with self.assertRaises(ImportProblem): release_notices(release)

    def test_wiktionary_groups_same_pos_entries_and_keeps_every_evidence_pointer_exact(self):
        rows, _ = wiktionary_rows(wiktionary_entries())
        # Two noun entries of different etymology share one entry_key; entry and sense ordinals keep keys distinct.
        self.assertEqual([row['key'] for row in rows], ['bank|noun|e0|0', 'bank|noun|e1|0|ipa:none', 'bank|verb|e0|0'])
        self.assertEqual([row['entry_key'] for row in rows], ['bank|noun', 'bank|noun', 'bank|verb'])
        for current in rows:
            for field, pointer in current['field_paths'].items():
                supplied = (current['pronunciation']['value'] if field == 'pronunciation' else
                            current['properties'][field.split('.')[1]] if field.startswith('properties.') else current[field])
                self.assertEqual(raw_value(current['raw'], pointer), supplied, f'{current["key"]} {field}')
            for form in current['forms']:
                self.assertEqual(raw_value(current['raw'], form['source_path']), form['text'])
        release, report = stage_manifest(manifest(rows))
        self.assertEqual((report['records'], report['missing_definition'], report['missing_pronunciation']), (3, 0, 1))
        self.assertEqual((LexicalEntry.objects.count(), Sense.objects.count(), release.records.count()), (2, 3, 3))
        self.assertEqual(set(Pronunciation.objects.values_list('region', flat=True)), {'en-GB', 'en-US', ''})
        self.assertEqual(EntryForm.objects.filter(text='banks').count(), 1)

    def test_wiktionary_drops_tagged_senses_and_excluded_pos(self):
        rows, _ = wiktionary_rows(wiktionary_entries())
        # obsolete and vulgar senses are dropped and untagged ones kept; an affix POS is skipped as a whole.
        self.assertEqual([current['definition'] for current in rows], ['A financial institution.', 'The edge of a river.', 'To tilt sideways.'])
        self.assertEqual({current['pos'] for current in rows}, {'noun', 'verb'})
        # Regional labels (dated in US English, non-Oxford spelling) keep the sense, with its tags, for review.
        kept = wiktionary_records('fortnight', [(1, {'word': 'fortnight', 'pos': 'noun', 'senses': [{'glosses': ['Two weeks.'], 'tags': ['UK', 'dated']}]}, 'f/fo/fortnight.jsonl')])
        self.assertEqual([(item['definition'], item['properties']['tags']) for item in kept], [('Two weeks.', ['UK', 'dated'])])
        with self.assertRaises(ImportProblem):
            wiktionary_rows([(1, {'word': 'bank', 'pos': 'adj', 'senses': [{'glosses': ['Old.'], 'tags': ['obsolete', 'vulgar']}]})])

    def test_wiktionary_uses_british_ipa_keeps_american_and_never_guesses_untagged(self):
        rows, _ = wiktionary_rows(wiktionary_entries())
        noun, other_noun, verb = rows
        # British IPA fills the pronunciation slot while American stays in raw; American is used only when British is absent.
        self.assertEqual((noun['pronunciation']['value'], noun['pronunciation']['region']), ('/bæŋk/', 'en-GB'))
        self.assertEqual(noun['raw']['ipa'], {'en-GB': '/bæŋk/', 'en-US': '/bæŋk/'})
        self.assertEqual((verb['pronunciation']['value'], verb['pronunciation']['region']), ('/bæŋk/', 'en-US'))
        self.assertEqual(noun['raw']['ipa_untagged'], ['/bæŋŋk/'])
        self.assertEqual(other_noun['raw']['ipa_untagged'], ['/bɑːŋk/'])
        self.assertNotIn('ipa', other_noun['raw'])
        self.assertEqual(other_noun['pronunciation']['value'], '')
        rows, _ = wiktionary_rows([(1, {'word': 'bank', 'pos': 'adj', 'sounds': [{'ipa': '/bæŋŋk/'}, {'ipa': '/x/', 'tags': ['Australia']}],
                                          'senses': [{'glosses': ['Rich.']}]})])
        self.assertEqual((rows[0]['pronunciation'], rows[0]['raw']['ipa_untagged'], 'ipa' in rows[0]['raw']),
                         ({'value': '', 'system': 'ipa', 'region': ''}, ['/bæŋŋk/', '/x/'], False))
        self.assertNotIn('pronunciation', rows[0]['field_paths'])

    def test_wiktionary_v2_uses_the_same_sense_for_a_corrected_ipa_region(self):
        rows, _ = wiktionary_rows(wiktionary_entries())
        v2 = manifest(rows, source='english-wiktionary', version='test-v2')
        v2.update(adapter='english-wiktionary-v2', source_files={'test': {'sha256': 'a' * 64}})
        original = deepcopy(v2)
        original.update(adapter='english-wiktionary-v1', version='test')
        # v1 assigned the first noun's British reading to the unrelated second noun.
        first, other, _ = original['records']
        other['key'] = 'bank|noun|e1|0'
        other['pronunciation'] = first['pronunciation']
        other['raw']['ipa'] = first['raw']['ipa']
        other['field_paths']['pronunciation'] = first['field_paths']['pronunciation']
        before, _ = stage_manifest(original)
        old = before.records.get(binding__external_key=other['key']).binding
        self.assertEqual(stage_manifest(v2, dry_run=True)[1]['new_source_keys'], 1)
        for bad in ('file', 'line', 'gloss'):
            changed = deepcopy(v2)
            raw = changed['records'][1]['raw']
            if bad == 'file':
                changed['source_files'] = {}
            elif bad == 'line':
                raw['source']['line'] = 1
            else:
                raw['sense']['glosses'].append('A different meaning.')
            with self.assertRaisesRegex(ImportProblem, '无法沿用旧义项'):
                stage_manifest(changed)
        after, report = stage_manifest(v2, batch_size=1)
        new = after.records.get(binding__external_key=rows[1]['key']).binding
        self.assertEqual((report['bindings_created'], report['explicitly_aligned']), (1, 1))
        self.assertEqual(old.sense_id, new.sense_id)
        self.assertNotEqual(old.pronunciation_id, new.pronunciation_id)
        self.assertEqual((old.pronunciation.region, new.pronunciation.region), ('en-GB', ''))
        self.assertEqual((after.checksum, Sense.objects.count()), (digest(v2), 3))
        self.assertTrue(stage_manifest(v2)[1]['already_staged'])

    def test_wiktionary_v2_stages_and_repeats_without_v1(self):
        rows, _ = wiktionary_rows(wiktionary_entries())
        current = manifest(rows, source='english-wiktionary', version='test-v2')
        current.update(adapter='english-wiktionary-v2')
        staged, _ = stage_manifest(current, batch_size=1)
        again, report = stage_manifest(current)
        self.assertEqual((staged.pk, staged.checksum), (again.pk, digest(current)))
        self.assertTrue(report['already_staged'])
        self.assertEqual((Sense.objects.count(), Pronunciation.objects.count()), (3, 3))

    def test_wiktionary_pinned_snapshot_preserves_subsenses_and_per_entry_ipa_and_skips_template_fields(self):
        root = Path(__file__).resolve().parents[2]
        spec = registry()['wiktionary']
        result = wiktionary_manifest(root / 'data/lexicon' / spec['file'], root / 'lexicon/sources/wiktionary-scope-v1.json')
        records = {item['key']: item for item in result['records']}
        self.assertEqual(records['read|verb|e1|0']['pronunciation']['value'], '/ɹɛd/')
        self.assertEqual(records['wind|verb|e1|1']['pronunciation']['value'], '/wɑjnd/')
        for prefix, parent, count in [('absorb|verb|', 'To take in energy and convert it.', 3),
                                      ('cut|noun|', 'The result of cutting.', 31)]:
            children = [item for key, item in records.items() if key.startswith(prefix)
                        and item['definition'].startswith(parent + '\n\n')]
            self.assertEqual(len({item['definition'] for item in children}), count)
            for item in children:
                self.assertEqual(item['definition'].split('\n\n'), item['raw']['sense']['glosses'])
                self.assertEqual(raw_value(item['raw'], item['field_paths']['definition']), item['definition'])
        for word in ('ask', 'cook'):
            self.assertIn(word + 'ed', {f['text'] for f in records[f'{word}|verb|e0|0']['forms']})
        self.assertFalse({'glossary', '-'} & {f['text'] for item in records.values() for f in item['forms']})

    def test_wiktionary_attaches_forms_and_translations_to_first_record_and_never_examples(self):
        rows, _ = wiktionary_rows(wiktionary_entries())
        first, second, verb = rows
        self.assertEqual([current['forms'] for current in rows],
                         [[{'text': 'banks', 'role': 'inflection', 'source_path': '/forms/0/form'}], [], []])
        self.assertEqual(first['raw']['translations_zh'], [{'word': '银行', 'sense': '金融机构'}, {'word': '河岸', 'sense': ''}])
        self.assertEqual((first['raw']['source'], second['raw']['source'], verb['raw']['source']),
                         ({'file': 'b/ba/bank.jsonl', 'line': 1}, {'file': 'b/ba/bank.jsonl', 'line': 3}, {'file': 'b/ba/bank.jsonl', 'line': 2}))
        # Examples never reach records, not even the text of a quoted one.
        for current in rows:
            self.assertNotIn('examples', current['raw'])
            self.assertNotIn('examples', current['properties'])
        self.assertNotIn('Quoted copyrighted sentence.', json.dumps(rows, ensure_ascii=False))
        self.assertNotIn('forms', second['raw'])
        self.assertNotIn('translations_zh', second['raw'])

    def test_wiktionary_rejects_snapshot_lines_whose_digest_disagrees_with_scope(self):
        with self.assertRaises(ImportProblem): wiktionary_rows(wiktionary_entries(), recorded='0' * 64)
        with self.assertRaises(ImportProblem):
            wiktionary_rows([(1, {'word': 'may', 'pos': 'verb', 'senses': [{'glosses': ['To be allowed.']}]})], file='m/ma/may.jsonl')
        with self.assertRaisesRegex(ImportProblem, '词头与原文路径不一致'):
            wiktionary_rows([(1, {'word': 'may', 'pos': 'verb', 'senses': [{'glosses': ['To be allowed.']}]})])
        with tempfile.TemporaryDirectory() as folder:
            snapshot, selection = wiktionary_fixture(folder, wiktionary_entries())
            with self.assertRaises(ImportProblem): parse_wiktionary(snapshot, selection={**selection, 'files': {}})

    def test_wiktionary_headword_served_only_in_lowercase_resolves_through_the_scope_paths(self):
        # kaikki.org serves "National Day" only under n/na/national day.jsonl; the selection records that path.
        entry = (1, {'word': 'national day', 'pos': 'noun', 'senses': [{'glosses': ['A holiday in China.']}]})
        with tempfile.TemporaryDirectory() as folder:
            snapshot, selection = wiktionary_fixture(folder, [entry], file='n/na/national day.jsonl')
            selection.update(headwords=['National Day'], files={'National Day': selection['files']['bank']})
            with self.assertRaisesRegex(ImportProblem, '范围外'):
                parse_wiktionary(snapshot, selection=selection)
            selection['paths'] = {'National Day': 'n/na/national day.jsonl'}
            rows = parse_wiktionary(snapshot, selection=selection)
            self.assertEqual([(row['headword'], row['key'], row['raw']['source']['file']) for row in rows],
                             [('National Day', 'National Day|noun|e0|0', 'n/na/national day.jsonl')])
            # A recorded path must belong to a headword of the scope.
            with self.assertRaises(ImportProblem):
                parse_wiktionary(snapshot, selection={**selection, 'paths': {'bank': 'n/na/national day.jsonl'}})

    def test_wiktionary_manifest_reports_scope_and_command_requires_selection(self):
        spec = registry()['wiktionary']
        with tempfile.TemporaryDirectory() as folder:
            snapshot, selection = wiktionary_fixture(folder, wiktionary_entries())
            selection['headwords'].append('go to school')
            scope = Path(folder) / 'scope.json'; scope.write_text(json.dumps(selection, ensure_ascii=False), encoding='utf-8')
            pinned = {'wiktionary': {**spec, 'file': snapshot.name, 'sha256': selection['snapshot']['sha256']}}
            with patch('lexicon.open_sources.registry', return_value=pinned):
                result = wiktionary_manifest(snapshot, scope)
                output = io.StringIO()
                call_command('import_lexicon', '--adapter', 'wiktionary', '--input', str(snapshot), '--selection', str(scope), '--dry-run', stdout=output)
                with self.assertRaises(CommandError):
                    call_command('import_lexicon', '--adapter', 'wiktionary', '--input', str(snapshot), '--dry-run', stdout=io.StringIO())
        report = {'requested': 2, 'matched': 1, 'missing': ['go to school']}
        self.assertEqual((result['selection_report'], result['source_files']['selection']['headwords']), (report, ['bank', 'go to school']))
        self.assertEqual(result['version'], spec['version'] + '-scope-' + digest(selection)[:16] + '-v2')
        self.assertEqual(result['adapter'], 'english-wiktionary-v2')
        self.assertEqual(result['source_files'][snapshot.name]['sha256'], selection['snapshot']['sha256'])
        imported = json.loads(output.getvalue())['imports'][0]
        self.assertEqual((imported['records'], imported['new_source_keys'], imported['selection']), (3, 3, report))

    def test_wiktionary_changed_snapshot_is_rejected_without_overwrite(self):
        with tempfile.TemporaryDirectory() as folder:
            file = Path(folder) / registry()['wiktionary']['file']; file.write_bytes(b'changed')
            with self.assertRaises(ImportProblem): verified_file('wiktionary', file)
            with self.assertRaises(CommandError):
                call_command('import_lexicon', '--adapter', 'wiktionary', '--input', str(file), '--selection', str(file), stdout=io.StringIO())
            self.assertEqual(file.read_bytes(), b'changed')

    def test_wiktionary_archived_notices_follow_the_registry_digest(self):
        spec = registry()['wiktionary']
        release = SimpleNamespace(source=SimpleNamespace(code=spec['source']['code']),
                                  source_files={spec['file']: {'sha256': spec['sha256']}})
        with patch('lexicon.open_sources.registry', return_value={}):
            notices = dict(release_notices(release))
        self.assertEqual(set(notices), set(spec['notices']))
        self.assertIn('Attribution-ShareAlike 4.0 International', notices['cc-by-sa-4.0.txt'])
        with patch.object(Path, 'read_bytes', return_value=b'changed license'):
            with self.assertRaises(ImportProblem): release_notices(release)

    def test_wiktionary_builder_rejects_misfiled_words_and_network_in_read_only_modes(self):
        with tempfile.TemporaryDirectory() as folder:
            cache = Path(folder)
            selection = cache / 'selection.json'
            selection.write_text(json.dumps({'headwords': ['May']}), encoding='utf-8')
            (cache / builder.file_name('May')).write_text(json.dumps({'word': 'may', 'lang_code': 'en'}), encoding='utf-8')
            with self.assertRaisesRegex(builder.BuildProblem, '英语词头与清单'):
                builder.build(selection, cache, 'snapshot.jsonl.gz', offline=True, workers=1)
            for mode in ('--check', '--offline'):
                args = ['builder', '--selection', str(selection), '--cache-dir', str(cache), mode, '--verify-paths']
                with patch('sys.argv', args), patch('sys.stderr', io.StringIO()), patch.object(builder, 'verify_paths') as check:
                    with self.assertRaises(SystemExit) as raised:
                        builder.main()
                    self.assertEqual(raised.exception.code, 2)
                    check.assert_not_called()

    def test_wiktionary_build_reduces_raw_entries_and_quotations_never_reach_records(self):
        raw = [
            {'lang_code': 'fr', 'word': 'bank', 'pos': 'noun', 'senses': [{'glosses': ['banque']}]},
            {'lang_code': 'en', 'word': 'bank', 'pos': 'noun',
             'sounds': [{'ipa': '/bæŋk/', 'tags': ['Received-Pronunciation']}, {'ogg_url': 'x'}],
             'forms': [{'form': 'banks', 'tags': ['plural']}, {'form': 'no-table-tags', 'tags': ['table-tags']}],
             'senses': [{'glosses': ['A financial institution.'], 'tags': ['countable'],
                         'examples': [{'type': 'quotation', 'text': 'Quoted copyrighted sentence.'}, {'text': 'Has a reference.', 'ref': {'name': 'Book'}},
                                      {'text': 'I keep money here.'}, {'text': '非 ASCII 例句'}, {'text': 'Second example.'}, {'text': 'Third example.'}]},
                        {'glosses': ['An old sense.'], 'tags': ['obsolete']}],
             'translations': [{'code': 'cmn', 'word': '银行', 'sense': '金融机构'}, {'code': 'cmn', 'word': '银行'}, {'code': 'fr', 'word': 'banque'},
                              {'code': 'cmn', 'word': '河岸'}],
             'synonyms': [{'word': 'depository', 'sense': 'financial institution', 'tags': ['US']}], 'derived': [{'word': 'banker'}]},
        ]
        with tempfile.TemporaryDirectory() as folder:
            cache = Path(folder) / 'cache'; cache.mkdir()
            (cache / 'bank.jsonl').write_text(''.join(json.dumps(item) + '\n' for item in raw), encoding='utf-8')
            selection = Path(folder) / 'selection.json'
            selection.write_text(json.dumps({'description': '测试', 'headwords': ['bank', 'go to school']}), encoding='utf-8')
            compressed, scope, _ = builder.build(selection, cache, 'snapshot.jsonl.gz', offline=True, workers=1)
            self.assertEqual(builder.build(selection, cache, 'snapshot.jsonl.gz', offline=True, workers=1)[0], compressed)
            self.assertEqual(list(cache.iterdir()), [cache / 'bank.jsonl'])
            snapshot = Path(folder) / 'snapshot.jsonl.gz'; snapshot.write_bytes(compressed)
            rows = parse_wiktionary(snapshot, selection=scope)
        text = gzip.decompress(compressed).decode('utf-8')
        # The gzip header carries no timestamp or file name and names no operating system (byte 255), so the
        # same cache rebuilds byte-identically whichever Python build runs the script.
        self.assertEqual((compressed[4:8], compressed[3] & 8, compressed[9]), (b'\0\0\0\0', 0, 255))
        self.assertEqual((scope['missing'], scope['headwords'], len(text.strip().split('\n'))), (['go to school'], ['bank', 'go to school'], 1))
        entry = json.loads(text)['entry']
        self.assertEqual(list(entry), ['word', 'pos', 'sounds', 'forms', 'senses', 'translations_zh', 'relations'])
        self.assertEqual(entry['sounds'], [{'ipa': '/bæŋk/', 'tags': ['Received-Pronunciation']}])
        self.assertEqual(entry['forms'], [{'form': 'banks', 'tags': ['plural']}])
        self.assertEqual(entry['senses'][0]['examples'], ['I keep money here.', 'Second example.'])
        self.assertEqual(entry['translations_zh'], [{'word': '银行', 'sense': '金融机构'}, {'word': '河岸'}])
        self.assertEqual(entry['relations']['synonyms'], [{'word': 'depository', 'sense': 'financial institution', 'tags': ['US']}])
        self.assertEqual([current['key'] for current in rows], ['bank|noun|e0|0'])
        self.assertEqual(rows[0]['raw']['translations_zh'], [{'word': '银行', 'sense': '金融机构'}, {'word': '河岸', 'sense': ''}])
        self.assertNotIn('Quoted copyrighted sentence.', text)
        self.assertNotIn('Has a reference.', text)
        self.assertNotIn('examples', rows[0]['raw'])

    def test_group_identity_conflict_fails_before_any_version_is_created(self):
        first = row(entry_key='group-1')
        release, _ = stage_manifest(manifest([first]))
        wrong = row(key='new', word='wrong', entry_key='group-1')
        with self.assertRaises(ImportProblem): stage_manifest(manifest([first, wrong], version='v2'))
        with self.assertRaises(ImportProblem): stage_manifest(manifest([wrong], version='v2'))
        self.assertEqual(release.source.releases.count(), 1)

    def test_public_source_cannot_switch_to_unreviewed_different_license(self):
        first = manifest(); first['source']['data_license'] = 'Synthetic test data'
        release, _ = stage_manifest(first); allow_public(release.source)
        activate_release(release.pk, expected_current='', reason='初始审查')
        second = manifest(version='v2'); second['source']['data_license'] = 'Changed terms'
        replacement, _ = stage_manifest(second)
        with self.assertRaises(ValidationError): activate_release(replacement.pk, expected_current=release.pk, reason='旧依据')

    def test_release_publication_checks_digest_and_keeps_manual_revisions_pending(self):
        data = manifest([row(), row('tree', 'tree', '树')])
        data['source'].update({'url': 'https://example.org/', 'attribution': 'Synthetic', 'data_license': 'Synthetic',
                              'license_url': 'https://example.org/license', 'changes': '测试', 'rights_evidence': '测试'})
        data['source'].pop('public_allowed')
        data['source_files'] = {'test.json': {'sha256': 'a' * 64}}
        release, _ = stage_manifest(data)
        sense = release.records.get(headword='bank').binding.sense
        revise(sense, value='保留人工值', note='独立修订', expected_revision=0)
        spec = {'source': data['source'], 'file': 'test.json', 'sha256': 'a' * 64}
        with patch('lexicon.management.commands.publish_lexicon.registry', return_value={'test': spec}):
            with self.assertRaises(CommandError):
                call_command('publish_lexicon', str(release.pk), expected_checksum='bad', expected_current='none', reason='测试', stdout=io.StringIO())
            call_command('publish_lexicon', str(release.pk), expected_checksum=release.checksum, expected_current='none', reason='测试版本审查', stdout=io.StringIO())
        sense.refresh_from_db(); release.source.refresh_from_db()
        self.assertEqual(sense.status, 'draft')
        self.assertEqual(sense.editorial_definition, '保留人工值')
        self.assertTrue(release.source.public_allowed)
        self.assertEqual(self.client.get('/api/v1/lexicon/').json()['total'], 1)
        self.assertTrue(LexiconAudit.objects.filter(action='review_release').exists())


class DictionaryPageTests(TestCase):
    def setUp(self):
        rows = [row(entry_key='bank-n'), row('river-bank', meaning='The river bank.', entry_key='bank-n')]
        self.release, _ = stage_manifest(manifest(rows))
        self.source = self.release.source
        allow_public(self.source)
        activate_release(self.release.pk, expected_current='', reason='测试公开')
        review_objects(LexicalEntry.objects.all(), publish=True)
        review_objects(Sense.objects.all(), publish=True)
        review_objects(Pronunciation.objects.all(), publish=True)
        self.entry = LexicalEntry.objects.get()

    def test_search_detail_and_sources_render_without_login(self):
        response = self.client.get('/dictionary/?q=bank&scope=english')
        self.assertContains(response, 'bank')
        self.assertContains(response, f'/dictionary/{self.entry.pk}/')
        detail = self.client.get(f'/dictionary/{self.entry.pk}/')
        self.assertContains(detail, 'The river bank.')
        self.assertContains(detail, '银行')
        self.assertContains(self.client.get('/dictionary/sources/'), self.source.attribution)
        self.assertIn('no-store', detail.headers['Cache-Control'])

    def test_idiom_source_fields_render_and_placeholders_stay_hidden(self):
        raw = {'word': '阿鼻地狱', 'explanation': '即痛苦无有间断之意。', 'pinyin': 'ā bí dì yù',
               'derivation': '语出《法华经》。', 'example': '无', 'abbreviation': 'abdy'}
        data = row('abdy', word='阿鼻地狱', meaning=raw['explanation'], reading=raw['pinyin'], language='zh', kind='idiom',
                   pronunciation={'value': raw['pinyin'], 'system': 'pinyin', 'region': ''}, raw=raw,
                   properties={'derivation': raw['derivation'], 'example': '无', 'abbreviation': 'abdy'},
                   field_paths={'headword': '/word', 'definition': '/explanation', 'pronunciation': '/pinyin',
                                'properties.derivation': '/derivation', 'properties.example': '/example',
                                'properties.abbreviation': '/abbreviation'})
        release, _ = stage_manifest(manifest([data], source='xinhua-page-test'))
        allow_public(release.source)
        activate_release(release.pk, expected_current='', reason='测试成语来源')
        review_objects(LexicalEntry.objects.all(), publish=True)
        review_objects(Sense.objects.all(), publish=True)
        review_objects(Pronunciation.objects.all(), publish=True)
        entry = LexicalEntry.objects.get(headword='阿鼻地狱')
        detail = self.client.get(f'/dictionary/{entry.pk}/')
        self.assertContains(detail, '出处')
        self.assertContains(detail, '语出《法华经》。')
        self.assertContains(detail, '拼音缩写：abdy')
        self.assertContains(detail, 'ā bí dì yù')
        self.assertNotContains(detail, '例句')
        payload = self.client.get(f'/api/v1/lexicon/{entry.pk}/').json()['definitions'][0]
        self.assertEqual(payload['properties']['derivation'], '语出《法华经》。')
        self.assertEqual(payload['properties']['abbreviation'], 'abdy')
        self.assertNotIn('example', payload['properties'])

    def test_private_data_never_appears_in_pages_and_withdrawal_is_immediate(self):
        stage_manifest(manifest([row('secret', 'bank-secret', '<script>private-secret</script>')], source='private'))
        self.assertNotContains(self.client.get('/dictionary/?q=bank'), 'private-secret')
        self.source.enabled = False; self.source.save(update_fields=['enabled'])
        self.assertEqual(self.client.get(f'/dictionary/{self.entry.pk}/').status_code, 404)
        self.assertNotContains(self.client.get('/dictionary/?q=bank'), f'/dictionary/{self.entry.pk}/')
        self.assertNotContains(self.client.get('/dictionary/sources/'), self.source.attribution)

    def test_source_page_and_api_keep_the_active_release_metadata(self):
        data = manifest(source='snapshot-source')
        data['source'].update(attribution='Original contributor', data_license='Original license',
                              url='https://example.org/old', changes='Original scope')
        release, _ = stage_manifest(data)
        allow_public(release.source)
        release.source.attribution = 'Later contributor'
        release.source.data_license = 'Original license'
        release.source.changes = 'Later scope'
        release.source.save()
        activate_release(release.pk, expected_current='', reason='测试快照')
        review_objects(LexicalEntry.objects.all(), publish=True)
        review_objects(Sense.objects.all(), publish=True)
        response = self.client.get('/dictionary/sources/')
        self.assertContains(response, 'Original contributor')
        self.assertContains(response, 'Original scope')
        self.assertNotContains(response, 'Later contributor')
        entry = release.records.first().binding.sense.entry
        payload = self.client.get(f'/api/v1/lexicon/{entry.pk}/').json()
        self.assertEqual(payload['definitions'][0]['source']['attribution'], 'Original contributor')

    def test_invalid_input_and_empty_results(self):
        self.assertEqual(self.client.get('/dictionary/', {'q': 'a' * 201}).status_code, 400)
        self.assertEqual(self.client.get('/dictionary/?scope=private').status_code, 400)
        self.assertEqual(self.client.get('/api/v1/lexicon/', {'q': '\x00'}).status_code, 400)
        self.assertEqual(self.client.get('/dictionary/?q=U%2B0000').status_code, 200)
        self.assertContains(self.client.get('/dictionary/?q=never-match'), '暂时没有找到')
        self.assertNotContains(self.client.get('/dictionary/', {'q': '<script>alert(1)</script>'}), '<script>alert(1)</script>')

    def test_character_attribute_only_pinyin_and_codepoint_lookup(self):
        character = row('U+5B66', '学', '', 'xué', language='zh', kind='character', pronunciation={'value': 'xué', 'system': 'pinyin', 'region': 'CN'})
        char_release, _ = stage_manifest(manifest([character], source='characters'))
        allow_public(char_release.source); activate_release(char_release.pk, expected_current='', reason='字形资料')
        review_objects(LexicalEntry.objects.all(), publish=True); review_objects(Sense.objects.all(), publish=True)
        review_objects(Pronunciation.objects.all(), publish=True)
        for query in ['学', 'xue', 'xué', 'U+5B66']:
            response = self.client.get('/dictionary/', {'q': query, 'scope': 'character'})
            self.assertContains(response, '学')
            self.assertEqual(response.context['page'].paginator.count, 1)
        from lexicon.models import pinyin_key
        self.assertEqual(pinyin_key('lǜ'), pinyin_key('lü'))
        self.assertEqual(pinyin_key('lǜ'), 'lv')

    def test_reading_properties_obey_the_same_review_gate(self):
        record = self.release.records.first()
        # Simulates structured auxiliary readings; no public bypass through properties.
        type(record).objects.filter(pk=record.pk).update(properties={'readings': [{'value': 'secret-reading'}]})
        record.binding.pronunciation.is_reviewed = False
        record.binding.pronunciation.save()
        self.assertNotContains(self.client.get(f'/dictionary/{self.entry.pk}/'), 'secret-reading')

    def test_page_and_api_rank_exact_match_before_prefix(self):
        second, _ = stage_manifest(manifest([row('banker', 'banker', 'person')], source='second'))
        allow_public(second.source); activate_release(second.pk, expected_current='', reason='测试')
        review_objects(LexicalEntry.objects.all(), publish=True); review_objects(Sense.objects.all(), publish=True)
        self.assertEqual(self.client.get('/api/v1/lexicon/?q=bank').json()['results'][0]['headword'], 'bank')
        self.assertEqual(self.client.get('/dictionary/?q=bank').context['cards'][0]['entry'].headword, 'bank')
