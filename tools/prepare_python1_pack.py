"""Deterministic conversion of the pinned, reviewed editorial files; no DB or execution."""

import argparse
import hashlib
import json
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
PACK = ROOT / "content/courses/python1"
sys.path[:0] = [str(ROOT), str(ROOT / "backend")]
from tools.import_sectioned_course import COURSE_CODES, CourseImportError, course_code, course_source, keys, ordered, translations, validate_pack

COURSE_METADATA = {
    "python1": {
        "titles": {"ru": "Python 1: основы языка", "en": "Python 1: language foundations"},
        "term_names": {"ru": "Переменная", "en": "Variable"},
    },
    "python2": {
        "titles": {"ru": "Python 2: коллекции, функции и файлы", "en": "Python 2: collections, functions and files"},
    },
}


def build_pack(course="python1"):
    pack_dir = course_source(course).parent
    metadata = COURSE_METADATA[course]
    if metadata is None:
        raise CourseImportError("course_metadata_not_reviewed")
    approved = json.loads((pack_dir / "approved_sources.json").read_text(encoding="utf-8"))
    required = {f"{part}{suffix}" for part in ("P1", "P2", "P3") for suffix in (".md", ".questions.json", ".tasks.json")} | {"coverage.json", "verification.json"}
    if course == "python2":
        required.add("glossary.json")
    if not isinstance(approved, dict) or set(approved) != required:
        raise CourseImportError("incomplete_editorial_hashes")
    for name, digest in approved.items():
        path = pack_dir / "editorial" / name
        if path.is_symlink() or path.parent != pack_dir / "editorial" or hashlib.sha256(path.read_bytes()).hexdigest() != digest:
            raise CourseImportError("editorial_hash_mismatch")
    sections = []
    article_anchors = {}
    for index, code in enumerate(("P1", "P2", "P3")):
        raw = (pack_dir / "editorial" / f"{code}.md").read_text(encoding="utf-8-sig")
        ru_title, en_title = raw.splitlines()[0].removeprefix("# ").split(" / ", 1)
        parts = {"ru": raw.split("## Русский", 1)[1].split("## English", 1)[0].strip(),
            "en": raw.split("## English", 1)[1].split("## Источники", 1)[0].strip()}
        article = {}
        anchors = {}
        for language, body in parts.items():
            anchors[language] = set(re.findall(r'<a id="([a-z0-9-]+)"></a>', body))
            if not anchors[language] or not all(anchor.startswith(language + "-") for anchor in anchors[language]):
                raise CourseImportError("invalid_editorial_anchors")
            body, count = re.subn(r'^<a id="([a-z0-9-]+)"></a>\s*\n(#{1,6} [^\n]+)', r'\2 {#\1}', body, flags=re.M)
            if count != len(anchors[language]):
                raise CourseImportError("unmapped_editorial_anchor")
            body = body.replace(f"]({code}.md#", "](#")
            article[language] = {"title": ru_title if language == "ru" else en_title, "article_body": body}
        article_anchors[code] = anchors
        bank = json.loads((pack_dir / "editorial" / f"{code}.questions.json").read_text(encoding="utf-8-sig"))
        tasks = json.loads((pack_dir / "editorial" / f"{code}.tasks.json").read_text(encoding="utf-8-sig"))
        if bank["part_id"] != code or tasks["part_id"] != code or str(tasks["python_version"]) != "3.14":
            raise CourseImportError("editorial_part_mismatch")
        questions = []
        for number, item in enumerate(bank["questions"], 1):
            if item["id"] != f"{code}-Q{number:02d}":
                raise CourseImportError("editorial_question_order")
            for language in ("ru", "en"):
                for evidence in item["evidence"][language]:
                    anchor = evidence.rsplit("#", 1)[-1]
                    if anchor not in anchors[language]:
                        raise CourseImportError("editorial_evidence_missing")
            questions.append({"position": number * 10, "question_type": item["kind"],
                "translations": {language: {"text": item["stem"][language]} for language in ("ru", "en")},
                "choices": [{"position": (choice_index + 1) * 10, "is_correct": choice["id"] in item["correct_option_ids"],
                    "translations": {language: {"text": choice[language]} for language in ("ru", "en")}}
                    for choice_index, choice in enumerate(item["options"])]})
        practice = []
        for number, item in enumerate(tasks["tasks"], 1):
            if item["id"] != f"{code}-T{number:02d}" or item["expected_stdout"].replace("\r\n", "\n") != item["expected_answer"] + "\n":
                raise CourseImportError("editorial_task_output_mismatch")
            practice.append({"position": number * 10, "source_type": "python", "source_text": item["code"], "input_data": "",
                "environment": "CPython 3.14; stdin is empty. The application never executes the submitted answer.",
                "output_spec": "stdout: omit only the final LF; preserve internal spaces, line endings and order. stderr is empty.",
                "expected_answer": item["expected_answer"], "normalization_mode": item["answer_mode"],
                "translations": {language: {"title": ("Задача " if language == "ru" else "Task ") + str(number) + ". " + article[language]["title"],
                    "prompt": item["prompt"][language]} for language in ("ru", "en")}})
        sections.append({"code": code, "position": (index + 1) * 10, "translations": article, "questions": questions, "tasks": practice})
    if course == "python1":
        # Preserve Python 1's exact reviewed projection, including its original glossary.
        definitions = {language: sections[0]["translations"][language]["article_body"].split("\n\n")[1] for language in ("ru", "en")}
        terms = [{"position": 10, "translations": {language: {"name": metadata["term_names"][language], "definition": definition} for language, definition in definitions.items()}}]
    else:
        glossary = json.loads((pack_dir / "editorial/glossary.json").read_text(encoding="utf-8-sig"))
        keys(glossary, {"schema", "terms"})
        if glossary["schema"] != "qil-course-glossary-v1" or not isinstance(glossary["terms"], list) or not 10 <= len(glossary["terms"]) <= 15:
            raise CourseImportError("incomplete_course_glossary")
        terms = []
        for term in ordered(glossary["terms"]):
            keys(term, {"position", "translations", "evidence"})
            translations(term["translations"], {"name", "definition"})
            keys(term["evidence"], {"ru", "en"})
            for language, references in term["evidence"].items():
                if not isinstance(references, list) or not references:
                    raise CourseImportError("invalid_glossary_evidence")
                for reference in references:
                    match = re.fullmatch(r"(P[123])\.md#([a-z0-9-]+)", reference) if isinstance(reference, str) else None
                    if not match or match[2] not in article_anchors[match[1]][language]:
                        raise CourseImportError("invalid_glossary_evidence")
            terms.append({"position": term["position"], "translations": term["translations"]})
    return validate_pack({"schema": "qil-sectioned-course-v1", "code": course_code(course), "review_status": "approved",
        "titles": dict(metadata["titles"]),
        "terms": terms,
        "sections": sections}, course=course)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--course", choices=tuple(COURSE_CODES), default="python1")
    parser.add_argument("--check", action="store_true", help="Verify exact reproducibility without writing")
    args = parser.parse_args(argv)
    try:
        content = (json.dumps(build_pack(args.course), ensure_ascii=False, indent=2) + "\n").encode("utf-8")
        target = course_source(args.course)
        if args.check:
            if not target.is_file() or target.read_bytes() != content:
                raise CourseImportError("generated_pack_mismatch")
        else:
            if target.exists() and target.read_bytes() != content:
                raise CourseImportError("refuse_pack_overwrite")
            target.write_bytes(content)
    except Exception:
        print(course_code(args.course) + "_PACK=FAIL code=source_conversion_failed")
        return 1
    print(course_code(args.course) + f"_PACK=PASS sources={12 if args.course == 'python2' else 11} sections=3 questions=45 tasks=15")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
