"""Deterministic two-course conversion with synthetic editorial files outside the repo."""

from copy import deepcopy
import hashlib
import json

import pytest
from tools import import_sectioned_course as importer
from tools import prepare_python1_pack as generator


@pytest.fixture
def editorial_python2(tmp_path, monkeypatch):
    folder = tmp_path / 'python2'
    editorial = folder / 'editorial'
    editorial.mkdir(parents=True)
    original = importer.course_source
    monkeypatch.setattr(generator, 'course_source', lambda course='python1': folder / 'course.json' if course == 'python2' else original(course))
    for part in ('P1', 'P2', 'P3'):
        (editorial / (part + '.md')).write_text(
            '# Синтетический раздел / Synthetic section\n\n## Русский\n\n'
            '<a id="ru-fixture"></a>\n### Синтетический заголовок\n\nСинтетическое определение.\n\n'
            '## English\n\n<a id="en-fixture"></a>\n### Synthetic heading\n\nSynthetic definition.\n\n'
            '## Источники\n\nSynthetic references.\n', encoding='utf-8')
        for suffix in ('.questions.json', '.tasks.json'):
            source = json.loads((generator.PACK / 'editorial' / (part + suffix)).read_text(encoding='utf-8'))
            if suffix == '.questions.json':
                for question in source['questions']:
                    question['evidence'] = {language: [part + '.md#' + language + '-fixture'] for language in ('ru', 'en')}
            (editorial / (part + suffix)).write_text(json.dumps(source, ensure_ascii=False), encoding='utf-8')
    glossary = {'schema': 'qil-course-glossary-v1', 'terms': [
        {'position': number * 10, 'translations': {
            'ru': {'name': f'Синтетический термин {number}', 'definition': f'Определение {number} с `code`.'},
            'en': {'name': f'Synthetic term {number}', 'definition': f'Definition {number} with `code`.'}},
         'evidence': {language: ['P1.md#' + language + '-fixture'] for language in ('ru', 'en')}}
        for number in range(1, 11)]}
    for name, value in (('glossary.json', glossary), ('coverage.json', {'status': 'synthetic'}), ('verification.json', {'scope': 'synthetic'})):
        (editorial / name).write_text(json.dumps(value, ensure_ascii=False), encoding='utf-8')
    def sign():
        values = {path.name: hashlib.sha256(path.read_bytes()).hexdigest() for path in editorial.iterdir()}
        (folder / 'approved_sources.json').write_text(json.dumps(values), encoding='utf-8')
    sign()
    return folder, glossary, sign


def test_python1_default_conversion_is_byte_compatible(capsys):
    before = importer.SOURCE.read_bytes()
    assert (json.dumps(generator.build_pack(), ensure_ascii=False, indent=2) + '\n').encode('utf-8') == before
    assert generator.main(['--check']) == 0
    assert capsys.readouterr().out == 'PYTHON1_PACK=PASS sources=11 sections=3 questions=45 tasks=15\n'
    assert importer.SOURCE.read_bytes() == before


def test_python2_conversion_preserves_local_part_ids_and_reviewed_glossary(editorial_python2):
    folder, glossary, _ = editorial_python2
    result = generator.build_pack('python2')
    assert result['code'] == 'PYTHON2'
    assert result['titles'] == {'ru': 'Python 2: коллекции, функции и файлы', 'en': 'Python 2: collections, functions and files'}
    assert [row['code'] for row in result['sections']] == ['P1', 'P2', 'P3']
    assert all(len(row['questions']) == 15 and len(row['tasks']) == 5 for row in result['sections'])
    assert result['terms'] == [{key: value for key, value in term.items() if key != 'evidence'} for term in glossary['terms']]
    for section in result['sections']:
        for language in ('ru', 'en'):
            article = section['translations'][language]['article_body']
            assert '{#' + language + '-fixture}' in article
            assert '## English' not in article and '## Источники' not in article and '<a id=' not in article
    assert not (folder / 'course.json').exists()


def test_python2_cli_generates_checks_and_refuses_overwrite_without_touching_python1(editorial_python2, capsys):
    folder, _, _ = editorial_python2
    before = importer.SOURCE.read_bytes()
    assert generator.main(['--course', 'python2']) == 0
    assert capsys.readouterr().out == 'PYTHON2_PACK=PASS sources=12 sections=3 questions=45 tasks=15\n'
    content = (folder / 'course.json').read_bytes()
    assert b'\r\n' not in content
    assert importer.approved_pack(folder / 'course.json', course='python2') == generator.build_pack('python2')
    assert generator.main(['--course', 'python2', '--check']) == 0
    capsys.readouterr()
    (folder / 'course.json').write_bytes(content + b' ')
    for argv in (['--course', 'python2', '--check'], ['--course', 'python2']):
        assert generator.main(argv) == 1
        assert capsys.readouterr().out == 'PYTHON2_PACK=FAIL code=source_conversion_failed\n'
        assert (folder / 'course.json').read_bytes() == content + b' '
    assert importer.SOURCE.read_bytes() == before


@pytest.mark.parametrize('defect', ['hash_mismatch', 'omitted_hash', 'too_few_terms', 'too_many_terms', 'missing_language', 'wrong_anchor', 'foreign_language_anchor', 'wrong_part', 'unexpected_field'])
def test_python2_requires_all_source_hashes_complete_glossary_and_valid_evidence(editorial_python2, defect):
    folder, glossary, sign = editorial_python2
    source = folder / 'editorial/glossary.json'
    if defect == 'omitted_hash':
        manifest = json.loads((folder / 'approved_sources.json').read_text())
        manifest.pop('glossary.json')
        (folder / 'approved_sources.json').write_text(json.dumps(manifest), encoding='utf-8')
    else:
        changed = deepcopy(glossary)
        if defect == 'hash_mismatch': changed['terms'][0]['translations']['ru']['definition'] += ' Changed.'
        elif defect == 'too_few_terms': changed['terms'].pop()
        elif defect == 'too_many_terms':
            while len(changed['terms']) < 16:
                term = deepcopy(changed['terms'][-1]); term['position'] += 10; changed['terms'].append(term)
        elif defect == 'missing_language': del changed['terms'][0]['translations']['en']
        elif defect == 'wrong_anchor': changed['terms'][0]['evidence']['ru'] = ['P1.md#ru-missing']
        elif defect == 'foreign_language_anchor': changed['terms'][0]['evidence']['ru'] = ['P1.md#en-fixture']
        elif defect == 'wrong_part': changed['terms'][0]['evidence']['ru'] = ['P4.md#ru-fixture']
        elif defect == 'unexpected_field': changed['unexpected'] = True
        source.write_text(json.dumps(changed, ensure_ascii=False), encoding='utf-8')
        if defect != 'hash_mismatch': sign()
    with pytest.raises(importer.CourseImportError):
        generator.build_pack('python2')
    assert not (folder / 'course.json').exists()
