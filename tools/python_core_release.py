"""Deterministic Python Core release projection. No database access or code execution."""
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import re

from tools.import_sectioned_course import (
    CourseImportError, _object, keys, ordered, text, translations, validate_activities,
)

ROOT = Path(__file__).resolve().parents[1] / "content/courses/python_core"
REVISION = "core-fundamentals-2026-12-23-v1"
ARTICLES = tuple(f"S{i:02}.md" for i in range(1, 7))


def require(condition, code="invalid_core_release"):
    if not condition:
        raise CourseImportError(code)


def digest(value):
    raw = json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode()
    return hashlib.sha256(raw).hexdigest()


def read_manifest():
    result = json.loads((ROOT / "manifest.json").read_bytes(), object_pairs_hook=_object)
    keys(result, {"schema", "base_sha256", "release", "titles", "sources"})
    return result


def sizes(pack):
    return {"terms": len(pack["terms"]), **{
        field: [len(section[field]) for section in pack["sections"]] for field in ("questions", "tasks")
    }}


def article(raw, original, filename):
    raw = raw.decode("utf-8").replace("\r\n", "\n")
    title = " / ".join(original[lang]["title"] for lang in ("ru", "en"))
    require(raw.splitlines()[0] == "# " + title, "section_title_changed")
    headings = re.findall(r"^## (.+)$", raw, re.M)
    require(headings == ["Русский", "English", "Источники"], "invalid_language_boundaries")
    _, ru, en, sources = re.split(r"^## .+$", raw, flags=re.M)
    require(sources.strip())
    for lang, body in (("ru", ru), ("en", en)):
        body = body.strip()
        anchors = re.findall(r'<a id="([a-z0-9-]+)"></a>', body)
        old = set(re.findall(r"\{#([a-z0-9-]+)\}", original[lang]["article_body"]))
        require(old and old.issubset(anchors) and len(anchors) == len(set(anchors))
                and all(a.startswith(lang + "-") for a in anchors), "invalid_section_anchors")
        body, mapped = re.subn(r'^<a id="([a-z0-9-]+)"></a>\s*\n(#{1,6} [^\n]+)', r'\2 {#\1}', body, flags=re.M)
        body = body.replace(f"]({filename}#", "](#")
        require(mapped == len(anchors) and set(re.findall(r"\]\(#([^)]+)\)", body)).issubset(anchors)
                and len(re.findall(r"\{#[a-z0-9-]+\}", body)) == mapped, "unmapped_section_anchor")
        text(body)
        original[lang]["article_body"] = body


def extend(existing, additions, minimum):
    require(isinstance(additions, list))
    if additions:
        require(ordered(additions)[0]["position"] >= minimum, "not_append_only")
        existing.extend(additions)
        ordered(existing)


def project(base, files):
    pack = deepcopy(base)
    additions = json.loads(files["ADDITIONS.json"], object_pairs_hook=_object)
    keys(additions, {"schema", "sections", "terms"})
    require(additions["schema"] == "qil-python-core-additions-v1" and isinstance(additions["sections"], list)
            and len(additions["sections"]) == 6)
    extend(pack["terms"], additions["terms"], 170)
    for term in additions["terms"]:
        keys(term, {"position", "translations"})
        translations(term["translations"], {"name", "definition"})
    for filename, section, extra in zip(ARTICLES, pack["sections"], additions["sections"], strict=True):
        keys(extra, {"code", "questions", "tasks"})
        require(section["code"] == extra["code"], "incorrect_section")
        article(files[filename], section["translations"], filename)
        extend(section["questions"], extra["questions"], 160)
        extend(section["tasks"], extra["tasks"], 60)
        validate_activities(section)
    return pack


def check_evidence(pack, files):
    evidence = json.loads(files["ASSESSMENT_EVIDENCE.json"], object_pairs_hook=_object)
    keys(evidence, {"schema", "items"})
    require(evidence["schema"] == "qil-python-core-assessment-evidence-v1")
    remaining = {("term", None, item["position"]): item for item in pack["terms"][16:]}
    anchors = {}
    for filename, section in zip(ARTICLES, pack["sections"], strict=True):
        code = section["code"]
        for kind, rows in (("question", section["questions"][15:]), ("task", section["tasks"][5:])):
            for item in rows:
                remaining[kind, code, item["position"]] = item
        for language, row in section["translations"].items():
            anchors[code, language] = {filename + "#" + anchor for anchor in
                                       re.findall(r"\{#([a-z0-9-]+)\}", row["article_body"])}
    for row in evidence["items"]:
        kind, code = row["type"], row["code"]
        key = (kind, None if kind == "term" else code, row["position"])
        require(key in remaining and (code, "ru") in anchors, "unmatched_evidence")
        item = remaining.pop(key)
        if kind == "question":
            require(row["correct_positions"] == [c["position"] for c in item["choices"] if c["is_correct"]],
                    "evidence_key_mismatch")
        for field in ("evidence", "rationale"):
            keys(row[field], {"ru", "en"})
        for language, links in row["evidence"].items():
            text(row["rationale"][language])
            require(isinstance(links, list) and links and set(links) <= anchors[code, language],
                    "invalid_evidence_anchor")
    require(not remaining, "missing_evidence")


def checked_files(release):
    folder = ROOT / "editorial"
    require(not folder.is_symlink())
    ready_path = folder / "READY.json"
    require(ready_path.is_file() and not ready_path.is_symlink())
    raw = ready_path.read_bytes()
    require(hashlib.sha256(raw).hexdigest() == release["ready_sha256"], "ready_hash_mismatch")
    ready = json.loads(raw, object_pairs_hook=_object)
    require(ready["schema"] == "qil-python-core-ready-v1" and ready["status"] == "READY_FOR_INTEGRATION"
            and ready["revision"] == release["revision"] == REVISION)
    require({*ARTICLES, "ADDITIONS.json", "ASSESSMENT_EVIDENCE.json", "READINESS.md",
             "readiness.json", "verification.json", "verify_content.py"}.issubset(ready["files"]))
    files = {}
    for name, checksum in ready["files"].items():
        require(re.fullmatch(r"[A-Za-z0-9_-]+\.(md|json|py)", name) and name != "READY.json")
        path = folder / name
        require(not path.is_symlink() and path.is_file() and path.stat().st_size <= 5_000_000)
        files[name] = path.read_bytes()
        require(hashlib.sha256(files[name]).hexdigest() == checksum, "editorial_hash_mismatch")
    report = json.loads(files["verification.json"], object_pairs_hook=_object)
    readiness = json.loads(files["readiness.json"], object_pairs_hook=_object)
    require(report["schema"] == "qil-python-core-verification-v1" and report["status"] == "PASS"
            and readiness["schema"] == "qil-python-core-readiness-v1" and readiness["revision"] == REVISION,
            "incomplete_editorial_verification")
    require([row["section"] for row in report["sections"]] == [f"P{i}" for i in range(1, 7)])
    require(release["sizes"] == {
        "terms": 16 + report["added_terms"],
        "questions": [15 + row["new_questions"] for row in report["sections"]],
        "tasks": [5 + row["new_tasks"] for row in report["sections"]],
    }, "core_release_mismatch")
    return files


def current_pack(base):
    manifest = read_manifest()
    require(digest(base) == manifest["base_sha256"], "core_base_mismatch")
    release = manifest["release"]
    keys(release, {"revision", "ready_sha256", "runtime_sha256", "sizes"})
    files = checked_files(release)
    target = project(base, files)
    check_evidence(target, files)
    require(sizes(target) == release["sizes"] and digest(target) == release["runtime_sha256"],
            "core_release_mismatch")
    return target
