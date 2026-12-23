"""Verify only original editorial snippets; never execute learner or internet code."""
import argparse
import ast
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parent
LANGS = ("ru", "en")
SEEDS = ("0", "1", "13579")
MODULES = {"io", "decimal", "fractions", "random", "string", "functools", "operator", "copy"}
FORBIDDEN = {"input", "eval", "exec", "compile", "__import__", "breakpoint", "globals", "locals",
             "getattr", "setattr", "delattr", "vars", "dir", "help", "exit", "quit", "hash", "id"}
BLOCKS = re.compile(r"^```([\w-]*)[ \t]*\n(.*?)^```[ \t]*$", re.M | re.S)
ANCHORS = re.compile(r'<a id="(ru|en)-([a-z0-9-]+)"></a>')

def check(value, label):
    if not value:
        raise ValueError(label)

def read(name):
    data = (ROOT / name).read_bytes()
    check(not data.startswith(b"\xef\xbb\xbf") and b"\r" not in data, name + ": require UTF-8 without BOM and LF")
    return data.decode("utf-8")

def unique(pairs):
    result = {}
    for key, value in pairs:
        check(key not in result, "duplicate JSON key: " + key)
        result[key] = value
    return result

def load(name):
    return json.loads(read(name), object_pairs_hook=unique)

def env(seed):
    result = {k: v for k, v in os.environ.items() if k in {"SYSTEMROOT", "WINDIR", "TEMP", "TMP"}}
    result["PYTHONHASHSEED"] = seed
    return result

def command(code):
    # -I would ignore PYTHONHASHSEED. -P/-s plus the minimal environment keep
    # CWD/user site/PYTHONPATH out while allowing the requested hash seed.
    return [sys.executable, "-P", "-s", "-B", "-X", "utf8", "-c", code]

def safe(code, label, tasks=False):
    tree = ast.parse(code, filename=label)
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            check(all(a.name in MODULES for a in node.names), label + ": import outside stdlib allowlist")
        elif isinstance(node, ast.ImportFrom):
            check(node.level == 0 and node.module in MODULES, label + ": import outside allowlist")
        elif isinstance(node, (ast.ClassDef, ast.AsyncFunctionDef, ast.AsyncFor, ast.AsyncWith)):
            raise ValueError(label + ": construct outside course")
        elif isinstance(node, ast.Name):
            check(not node.id.startswith("__"), label + ": private name")
        elif isinstance(node, ast.Attribute):
            check(not node.attr.startswith("__") or node.attr == "__name__", label + ": private attribute")
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
            check(node.func.id not in FORBIDDEN, label + ": forbidden call")
            if node.func.id == "open":
                check(not tasks and node.args and isinstance(node.args[0], ast.Constant)
                      and node.args[0].value == "qa_report.txt", label + ": file path outside owned TempDir example")
                keywords = {kw.arg: kw.value for kw in node.keywords}
                check("encoding" in keywords and isinstance(keywords["encoding"], ast.Constant)
                      and keywords["encoding"].value == "utf-8", label + ": explicit UTF-8 required")
        elif isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and node.func.attr == "open":
            raise ValueError(label + ": only the approved literal open path is allowed")
    if tasks:
        for node in ast.walk(tree):
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and node.func.attr == "StringIO":
                check(any(k.arg == "newline" and isinstance(k.value, ast.Constant)
                          for k in node.keywords), label + ": StringIO requires explicit newline")

def execute(code, expected, label, tasks=False):
    safe(code, label, tasks)
    for seed in SEEDS:
        with tempfile.TemporaryDirectory(prefix="qil-python2-") as work:
            result = subprocess.run(command(code), input=b"", capture_output=True,
                                    cwd=work, env=env(seed), timeout=4)
        check(result.returncode == 0 and result.stderr == b"", label + ": execution failed, seed=" + seed
              + " stderr=" + result.stderr.decode("utf-8", errors="replace")[:400])
        actual = result.stdout.decode("utf-8").replace("\r\n", "\n")
        check(actual == expected, label + ": stdout differs, seed=" + seed
              + "\nexpected=" + repr(expected) + "\nactual=" + repr(actual))
    return len(SEEDS)

def paired(article, pid):
    ru = article.split("## Русский", 1)[1].split("## English", 1)[0]
    en = article.split("## English", 1)[1].split("## Источники", 1)[0]
    language_blocks = {}
    examples = []
    prose = {}
    for lang, body in (("ru", ru), ("en", en)):
        blocks = list(BLOCKS.finditer(body))
        language_blocks[lang] = [(b.group(1), b.group(2)) for b in blocks]
        prose[lang] = len(re.findall(r"\b\w+\b", BLOCKS.sub("", body), re.U))
        for index, block in enumerate(blocks):
            if block.group(1) == "python":
                check(index + 1 < len(blocks) and blocks[index + 1].group(1) == "text",
                      pid + ": missing following stdout block")
                examples.append((lang, block.group(2).rstrip("\n"), blocks[index + 1].group(2)))
    check(language_blocks["ru"] == language_blocks["en"], pid + ": code/output translation mismatch")
    check(prose["ru"] >= 2000, pid + ": insufficient prose depth")
    return examples, prose

def translations(value, label):
    check(isinstance(value, dict) and all(isinstance(value.get(l), str) and value[l].strip() for l in LANGS),
          label + ": incomplete translations")

def refs(value, anchor_map, label, part=None):
    for lang in LANGS:
        check(isinstance(value.get(lang), list) and value[lang], label + ": missing evidence")
        for link in value[lang]:
            name, fragment = link.split("#", 1)
            check((part is None or name == part + ".md") and fragment.startswith(lang + "-")
                  and fragment in anchor_map.get(name, set()), label + ": invalid evidence " + link)

def validate_part(pid, examples_only=False):
    article = read(pid + ".md")
    check(article.startswith("# ") and all(h in article for h in ("## Русский", "## English", "## Источники")), pid + ": headings")
    check("оракул" not in article.lower(), pid + ": terminology")
    found = ANCHORS.findall(article)
    ar = [key for lang, key in found if lang == "ru"]
    ae = [key for lang, key in found if lang == "en"]
    check(ar and ar == ae and len(ar) == len(set(ar)), pid + ": paired unique anchors")
    amap = {pid + ".md": {lang + "-" + key for lang, key in found}}
    examples, prose = paired(article, pid)
    runs = 0
    for i, (lang, code, stdout) in enumerate(examples, 1):
        runs += execute(code, stdout, f"{pid}-{lang}-example-{i}")
    report = {"part_id": pid, "status": "PASS", "article_sections_per_language": len(ar),
              "prose_words": prose, "article_examples_both_languages": len(examples),
              "runtime_processes": runs, "bank_status": "NOT_RUN" if examples_only else "PASS"}
    if examples_only:
        return report, amap
    qb, tb = load(pid + ".questions.json"), load(pid + ".tasks.json")
    check(qb["schema"] == tb["schema"] == "qil-python1-review-v1", pid + ": bank schema")
    check(qb["part_id"] == tb["part_id"] == pid and tb["python_version"] == "3.14", pid + ": bank metadata")
    questions, tasks = qb["questions"], tb["tasks"]
    check([q["id"] for q in questions] == [f"{pid}-Q{i:02}" for i in range(1, 16)], pid + ": 15 stable question IDs")
    check([t["id"] for t in tasks] == [f"{pid}-T{i:02}" for i in range(1, 6)], pid + ": 5 stable task IDs")
    covered = set()
    for item in questions + tasks:
        check(isinstance(item["coverage_ids"], list) and item["coverage_ids"], item["id"] + ": coverage")
        covered.update(item["coverage_ids"])
        translations(item["rationale"], item["id"])
        refs(item["evidence"], amap, item["id"], pid)
    stems = set()
    for q in questions:
        translations(q["stem"], q["id"])
        check([o["id"] for o in q["options"]] == list("ABCD"), q["id"] + ": four option IDs")
        for o in q["options"]:
            translations(o, q["id"])
        key = q["correct_option_ids"]
        check(len(key) == len(set(key)) and set(key) <= set("ABCD"), q["id"] + ": key")
        check((q["kind"] == "single_choice" and len(key) == 1) or
              (q["kind"] == "multiple_choice" and 2 <= len(key) <= 4), q["id"] + ": question kind/key")
        for lang in LANGS:
            check((lang, q["stem"][lang]) not in stems, q["id"] + ": repeated stem")
            stems.add((lang, q["stem"][lang]))
    for t in tasks:
        translations(t["prompt"], t["id"])
        check(t["answer_mode"] == "lf_exact_v1" and t["expected_stdout"].endswith("\n")
              and "\r" not in t["expected_stdout"] and t["expected_answer"] == t["expected_stdout"][:-1],
              t["id"] + ": exact answer contract")
        runs += execute(t["code"], t["expected_stdout"], t["id"], tasks=True)
    report.update(questions=15, tasks=5, assessment_coverage_ids=sorted(covered), runtime_processes=runs)
    return report, amap

def verify_package(reports, anchors):
    manifest = load("coverage.json")
    check(manifest["code"] == "PYTHON2" and [p["id"] for p in manifest["parts"]] == ["P1", "P2", "P3"], "course identity")
    for p in manifest["parts"]:
        ids = {x["id"] for x in p["topics"]}
        report = next(x for x in reports if x["part_id"] == p["id"])
        check(set(report["assessment_coverage_ids"]) <= ids, "unknown coverage IDs")
        for topic in p["topics"]:
            check(all(lang + "-" + a in anchors[p["id"] + ".md"] for lang in LANGS for a in topic["article_anchors"]), "coverage anchors")
    glossary = load("glossary.json")
    check(glossary["schema"] == "qil-course-glossary-v1", "glossary schema")
    terms = glossary["terms"]
    check(10 <= len(terms) <= 15 and [t["position"] for t in terms] == list(range(10, (len(terms)+1)*10, 10)), "glossary positions")
    for t in terms:
        for lang in LANGS:
            check(t["translations"][lang]["name"].strip() and t["translations"][lang]["definition"].strip(), "glossary translation")
        refs(t["evidence"], anchors, "glossary")
    matrix = load("interview_question_matrix.json")
    check(matrix["schema"] == "qil-interview-topic-map-v1" and matrix["course_code"] == "PYTHON2", "matrix identity")
    check(len({s["id"] for s in matrix["sources"]}) == len(matrix["sources"]), "duplicate matrix source IDs")
    source_ids = {s["id"] for s in matrix["sources"] if s["included"]}
    source_map = {s["id"]: s for s in matrix["sources"] if s["included"]}
    check(len(source_ids) == 6 and all(s["language"] in LANGS and s["url"].startswith("https://")
                                      for s in source_map.values()), "matrix corpus")
    check(len({g["id"] for g in matrix["groups"]}) == len(matrix["groups"]), "duplicate matrix group IDs")
    bank_ids = {item["id"] + "@" + p for p in ("P1", "P2", "P3")
                for name, field in ((p+".questions.json", "questions"), (p+".tasks.json", "tasks"))
                for item in load(name)[field]}
    for row in matrix["groups"]:
        check(row["source_ids"] and set(row["source_ids"]) <= source_ids
              and len(set(row["source_ids"])) == len(row["source_ids"]), "matrix sources")
        check(row["official_urls"] and all(u.startswith("https://docs.python.org/3.14/")
                                         for u in row["official_urls"]), "matrix official evidence")
        for field in ("question", "normative_summary", "article_explanation", "assessment_scope"):
            translations(row[field], row["id"] + ": " + field)
        refs(row["article_evidence"], anchors, row["id"], row["part_id"])
        check([c["source_id"] for c in row["confirmations"]] == row["source_ids"], "matrix confirmation IDs")
        for c in row["confirmations"]:
            check(c["url"] == source_map[c["source_id"]]["url"] and c["locator"].strip()
                  and c["confirmed_aspect"].strip() and c["observation_kind"] in
                  {"question_body", "teaching_section", "worked_usage"}, "matrix confirmation evidence")
        freq = row["frequency"]
        n = len(row["source_ids"])
        bilingual = len({source_map[s]["language"] for s in row["source_ids"]}) == 2
        check(freq["minimum_confirmations"] == n and freq["corpus_denominator"] == len(source_ids)
              and freq["repeated_in_read_sections"] == (n >= 2)
              and freq["ru_and_en_observed"] == bilingual, "matrix frequency")
        topic_ids = {x["id"] for p in manifest["parts"] if p["id"] == row["part_id"] for x in p["topics"]}
        check(row["coverage_ids"] and set(row["coverage_ids"]) <= topic_ids, "matrix coverage IDs")
        check(all(x + "@" + row["part_id"] in bank_ids for x in row["assessment_ids"]), "matrix assessment IDs")
    summary = matrix["summary"]
    expected_summary = {
        "included_corpora": len(source_ids),
        "ru_corpora": sum(s["language"] == "ru" for s in source_map.values()),
        "en_corpora": sum(s["language"] == "en" for s in source_map.values()),
        "groups": len(matrix["groups"]),
        "by_part": {p: sum(g["part_id"] == p for g in matrix["groups"]) for p in ("P1", "P2", "P3")},
        "repeated_groups": sum(g["frequency"]["repeated_in_read_sections"] for g in matrix["groups"]),
        "ru_and_en_groups": sum(g["frequency"]["ru_and_en_observed"] for g in matrix["groups"]),
        "single_observation_groups": sum(not g["frequency"]["repeated_in_read_sections"] for g in matrix["groups"]),
    }
    check(summary == expected_summary, "matrix summary calculation")
    all_topics = {(p["id"], t["id"]) for p in manifest["parts"] for t in p["topics"]}
    counted_topics = {(g["part_id"], c) for g in matrix["groups"] for c in g["coverage_ids"]}
    course_only = {(g["part_id"], g["coverage_id"]) for g in matrix["course_only_topics"]}
    check(course_only == all_topics - counted_topics and len(course_only) == len(matrix["course_only_topics"]),
          "matrix course-only coverage accounting")
    for row in matrix["course_only_topics"]:
        refs(row["article_evidence"], anchors, "course-only", row["part_id"])
    links = 0
    # Assemble the header pattern so this source file does not match itself.
    secret_pattern = re.compile(r"(?:ghp_|github_pat_|sk-proj-|AKIA)[A-Za-z0-9_-]{16,}|"
                                + "-" * 5 + r"BEGIN .*PRIVATE KEY" + "-" * 5)
    for path in ROOT.glob("*"):
        if path.is_file() and path.suffix in {".md", ".json", ".py"}:
            body = read(path.name)
            check(not secret_pattern.search(body), path.name + ": possible secret pattern")
            check(all(line == line.rstrip() for line in body.splitlines()), path.name + ": trailing whitespace")
            if path.suffix == ".md":
                check(len(re.findall(r"^```", body, re.M)) % 2 == 0, path.name + ": fence")
                for target in re.findall(r"\[[^\]]+\]\(([^)]+)\)", body):
                    if target.startswith(("https://", "http://")):
                        continue
                    file, _, fragment = target.partition("#")
                    check((ROOT / file).is_file() and (not fragment or fragment in anchors.get(file, set())), path.name + ": local link")
                    links += 1
    return {"glossary_terms": len(terms), "matrix_summary": summary,
            "course_only_topics": len(course_only), "local_markdown_links": links}

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--part", choices=("P1", "P2", "P3"))
    parser.add_argument("--examples-only", action="store_true")
    parser.add_argument("--write-report", action="store_true")
    args = parser.parse_args()
    check(sys.version_info[:2] == (3, 14), "Python 3.14 required")
    parts = [args.part] if args.part else ["P1", "P2", "P3"]
    report = {"status": "PASS", "course_code": "PYTHON2", "python_version": ".".join(map(str, sys.version_info[:3])),
              "implementation": sys.implementation.name, "hash_seeds": list(SEEDS), "parts": []}
    probes = []
    for seed in SEEDS:
        with tempfile.TemporaryDirectory(prefix="qil-python2-probe-") as work:
            probe = subprocess.run(command("import sys; print(sys.flags.ignore_environment, hash('qil-python2-probe'))"),
                                   capture_output=True, cwd=work, env=env(seed), timeout=4)
        check(probe.returncode == 0 and probe.stderr == b"", "hash-seed probe")
        flag, value = probe.stdout.decode("ascii").split()
        check(flag == "0", "environment hash seed ignored")
        probes.append(value)
    check(len(set(probes)) == len(SEEDS), "hash seeds not effective")
    report["hash_seed_probe"] = "PASS: environment respected and probe hashes differ"
    report["hash_seed_probe_processes"] = len(SEEDS)
    amap = {}
    for pid in parts:
        part, anchors = validate_part(pid, args.examples_only)
        report["parts"].append(part)
        amap.update(anchors)
    complete = not args.part and not args.examples_only
    report["complete_package_check"] = complete
    if complete:
        report["package"] = verify_package(report["parts"], amap)
    report["content_runtime_processes"] = sum(p["runtime_processes"] for p in report["parts"])
    report["semantic_review_reference"] = "REVIEW.md"
    report["scope"] = "Automated structure, links, metadata and original snippet execution. Semantic review is recorded separately in REVIEW.md; human acceptance and application import NOT_RUN."
    if args.write_report:
        check(complete, "Only a complete package check may write verification.json")
        hashes = {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(ROOT.iterdir())
                  if p.is_file() and p.suffix in {".md", ".json", ".py"} and p.name != "verification.json"}
        report["source_sha256"] = hashes
        report["source_manifest_sha256"] = hashlib.sha256(
            json.dumps(hashes, sort_keys=True, separators=(",", ":")).encode("utf-8")).hexdigest()
        (ROOT / "verification.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    print(json.dumps(report, ensure_ascii=False))
    return 0

if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (ValueError, KeyError, TypeError, OSError, subprocess.TimeoutExpired) as error:
        print("CONTENT_CHECK=FAIL " + str(error))
        raise SystemExit(1)

