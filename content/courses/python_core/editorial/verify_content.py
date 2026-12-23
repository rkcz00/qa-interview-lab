"""Read-only editorial checks. Run with CPython 3.14 without -O. Output is JSON."""
from collections import Counter
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parent
BASE = ROOT.parents[1]
PINS = [
    "4b03d486a3d63f553d0fdf96b2295cbeb42cb66e5a3aa28b81cd7010bc6fee97",
    "84b026a3b76a22f581d0a19f6f4acd1c6f3f073d2d1fe351f7016efb09d01107",
    "cf653493789ca851ea9e84afebf8fd3271df428b1ac397bc07ebeeeb1b261c1e",
    "6dc580402fa695b9aeb69d1b71564078d0ea1ce1f23bedb7bfbb4b40a549325c",
    "21590d4aaed7c92b4a45186dbed4102fdeb968a13d465f1737fed42f8a8c7886",
    "5ddc175db9c5ffece7418886d32a9cffcc47c80cbcf298a096fc58df46569318",
    "74544ed9789c37b3babbcbbf5a43cba72788bbfb5ba334fbc41a9b79d08b3028",
    "6668527d315f7f6c1affc6e0aac415a8216bb6e1859262b803d815f9b802bd36"
]
# Approved source bytes only. No submitted answers, downloaded examples or base code.
ALLOWED = set([
    "f784fb7a93e6276ee3a4e7c5c6592da16046237f855bc4759469897cf5e54ab6",
    "c4139dde12a9a867022eea9387e4348f52b13d9ac263d0ab1bd35f6d34b81d9e",
    "e9bceb9295a0a178eb67048b5cb24fe0fd9bf8679259a3c11e40bb74c46c13b4",
    "9b2204f556f20c47831b51ff80ff0a6142d1ed2fb566c15b005b340c8f1f6d7b",
    "cc37fe25fd9714b6bdfdd07472e1da26bce4fa8308aced680043de1e43bd0fe8",
    "6fcbbcb91006e316d1f8db7745a9127ceac7af985073819d1f647ea250cb9e03",
    "c84d251f1068d3c14faeda771edcb86cd374b5e62159c8e77ee186a1749cb2b7",
    "d5c83a6d80958c2f70dbed83ab6bf496c79b3d9bbdded759ff18f7743b995c14",
    "7c22291ffc203a59788ff1bc938714e8e360a8f6ed64165da935e597ece516e3",
    "183d3aa82512984a289f189089ada31196b2748ad7b8732ae2651a5e08abf6e2",
    "c6f5e75b1efd7636546aac2b81d3bf3e73e53873ffc37068675d6d24409d0fdb",
    "5e06ab114ec18f8d753f12a44749cc699c4de72e669dc138db389fcd188c83f2",
    "f3271e35feedd6ec0aeac3003cf224d0c07a532e50709be98c23ce66eb200732",
    "01e2f724413e61a268a5c3c10df5336fd6acfedfec50504fbf41c0d62a24507f",
    "c6a617c585914b40eeec554e69f911b2e42f1f2b9793028c46a80e670356683f",
    "65b00512174542d4842d0b67b7a7b6d009bcb78b210f5a92db5c7f5068332f51",
    "04f167a8f587dbe9c047e23c71030d63ea13de8e8d77c93e7c43e4ceacb7b88c",
    "52532b2cec3d722c3da0ea4f656c1d921f64ea13cedda604352a7f35b5bd5658",
    "77ae1f74b273ac99cb4e2c5fc4f0addfbad90529afe5066ddf246e4cac586f70",
    "6a3130c20369aab178809ae4c13fe3ec466d4b0d93200b8d99ac247bf4d9ca1b",
    "c81e2595c8c8a3f1d07977a7c572a80a46e91048adef59735315d9d69144f633"
])
KEYS = [[24, 3, 2], [13], [4], [2], [3, 1], [14, 3, 24, 2, 13]]
SEEDS = ("11", "2053")
LANGS = ("ru", "en")
FENCE = chr(96) * 3
BLOCK = re.compile(FENCE + r"python\n(.*?)\n" + FENCE + r"\s*" + FENCE + r"text\n(.*?)\n" + FENCE, re.S)
if not __debug__ or sys.version_info[:2] != (3, 14) or sys.implementation.name != "cpython":
    raise RuntimeError("CPython 3.14 without optimization required")


def digest(data):
    return hashlib.sha256(data).hexdigest()


def read(path):
    return path.read_text(encoding="utf-8")


def obj(name):
    return json.loads(read(ROOT / name))


def anchors(body):
    return re.findall(r'^<a id="([^"]+)"></a>$', body, re.M)


def check_bilingual(item):
    assert set(item["translations"]) == set(LANGS)
    for lang in LANGS:
        assert all(v.strip() for v in item["translations"][lang].values())


def shape(value):
    if isinstance(value, dict):
        return {k: shape(v) for k, v in value.items()}
    if isinstance(value, list):
        return [shape(value[0])]
    return type(value)


def run(code, expected, label):
    sha = digest(code.encode())
    if sha not in ALLOWED:
        raise ValueError(f"Unreviewed source at {label}")
    for seed in SEEDS:
        with tempfile.TemporaryDirectory() as work:
            env = {k: os.environ[k] for k in ("SYSTEMROOT", "WINDIR") if k in os.environ}
            env.update(PYTHONHASHSEED=seed, PYTHONIOENCODING="utf-8", TMP=work, TEMP=work)
            result = subprocess.run(
                [sys.executable, "-B", "-P", "-S", "-X", "utf8", "-c", code],
                cwd=work, env=env, stdin=subprocess.DEVNULL, capture_output=True,
                timeout=5, check=False,
            )
            output = result.stdout.decode("utf-8").replace("\r\n", "\n")
            assert (result.returncode, result.stderr, output) == (0, b"", expected + "\n"), label
    return {"label": label, "sha256": sha, "stdout_exact_lf": True, "stderr_empty": True}


courses = []
for ci in (1, 2):
    path = BASE / f"python{ci}" / "course.json"
    assert digest(path.read_bytes()) == PINS[5 + ci]
    courses.append(json.loads(read(path)))
originals = [s for c in courses for s in c["sections"]]
assert len(originals) == 6 and sum(len(c["terms"]) for c in courses) == 16
assert all(len(s["questions"]) == 15 and len(s["tasks"]) == 5 for s in originals)
added = obj("ADDITIONS.json")
assert added["schema"] == "qil-python-core-additions-v1"
assert set(added) == {"schema", "sections", "terms"}
assert [s["code"] for s in added["sections"]] == [f"P{i}" for i in range(1, 7)]
entries = obj("ASSESSMENT_EVIDENCE.json")["items"]
evidence = {(x["code"], x["type"], x["position"]): x for x in entries}
assert len(entries) == len(evidence)
runs = []
summary = []
for n, (old, section) in enumerate(zip(originals, added["sections"], strict=True), 1):
    ci, si = divmod(n - 1, 3)
    path = BASE / f"python{ci+1}" / f"editorial/P{si+1}.md"
    assert digest(path.read_bytes()) == PINS[n - 1]
    src = read(path)
    name = f"S0{n}.md"
    body = read(ROOT / name)
    assert src.splitlines()[0] == body.splitlines()[0]
    assert re.findall("^## (.*)$", body, re.M) == ["Русский", "English", "Источники"]
    old_ids, ids = anchors(src), anchors(body)
    assert len(ids) == len(set(ids)) and [i for i in ids if i in old_ids] == old_ids
    assert [i[3:] for i in ids if i.startswith("ru-")] == [i[3:] for i in ids if i.startswith("en-")]
    assert len(ids) == len(re.findall(r"^#{3,4} ", body, re.M))
    both = body.split("## Источники")[0].split("## English")
    prior = src.split("## Источники")[0].split("## English")
    new_counts = []
    for lang, part, before in zip(LANGS, both, prior, strict=True):
        prior_body = before.split("## Русский")[-1].strip()
        formatted = re.sub(r'<a id="([^"]+)"></a>\n(#+ [^\n]+)', r'\2 {#\1}', prior_body)
        assert old["translations"][lang]["article_body"].strip() == formatted
        pairs = BLOCK.findall(part)
        assert len(pairs) == part.count(FENCE + "python")
        if lang == "ru":
            ru_pairs = pairs
        else:
            assert pairs == ru_pairs
        previous = BLOCK.findall(before)
        assert len(previous) == before.count(FENCE + "python")
        idx = 0
        for seq, pair in enumerate(pairs, 1):
            if idx < len(previous) and pair == previous[idx]:
                idx += 1
            else:
                runs.append(run(pair[0] + "\n", pair[1], f"P{n}/{lang}/example-{seq}"))
        assert idx == len(previous)
        new_counts.append(len(pairs) - idx)
    assert set(section) == {"questions", "tasks", "code"}
    assert len(section["questions"]) == len(KEYS[n-1])
    summary.append(dict(section=section["code"], original_example_pairs=idx,
                        new_example_pairs=new_counts[0], new_questions=len(section["questions"]),
                        new_tasks=len(section["tasks"]), anchor_pairs=len(ids)//2))
    for typ, start in (("question", 160), ("task", 60)):
        items = section[typ + "s"]
        for j, item in enumerate(items):
            pos = start + j * 10
            assert item["position"] == pos and shape(item) == shape(old[typ + "s"][0])
            check_bilingual(item)
            ev = evidence.pop((section["code"], typ, pos))
            if typ == "task":
                for field in ("environment", "output_spec", "source_type", "input_data", "normalization_mode"):
                    assert item[field] == old["tasks"][0][field]
                assert item["expected_answer"] and not item["expected_answer"].endswith("\n")
                runs.append(run(item["source_text"], item["expected_answer"], f"P{n}/task-{pos}"))
            else:
                assert [v["position"] for v in item["choices"]] == [10, 20, 30, 40]
                for choice in item["choices"]:
                    check_bilingual(choice)
                for lang in LANGS:
                    assert len({c["translations"][lang]["text"] for c in item["choices"]}) == 4
                correct = [v["position"] for v in item["choices"] if v["is_correct"]]
                assert correct == ev["correct_positions"] == [10*int(x) for x in str(KEYS[n-1][j])]
                assert item["question_type"] == ("single_choice" if len(correct) == 1 else "multiple_choice")
for j, term in enumerate(added["terms"]):
    assert term["position"] == 170 + j*10 and shape(term) == shape(courses[0]["terms"][0])
    check_bilingual(term)
    hits = [k for k in evidence if k[1:] == ("term", term["position"])]
    assert len(hits) == 1
    evidence.pop(hits[0])
assert not evidence and {r["sha256"] for r in runs} == ALLOWED
for ev in entries:
    for lang in LANGS:
        assert ev["rationale"][lang].strip() and ev["evidence"][lang]
        for ref in ev["evidence"][lang]:
            name, a = ref.split("#")
            assert name == f"S0{ev['code'][1:]}.md" and a.startswith(lang + "-")
            assert a in anchors(read(ROOT / name))
    assert [r.split("#ru-")[1] for r in ev["evidence"]["ru"]] == [r.split("#en-")[1] for r in ev["evidence"]["en"]]
data = obj("readiness.json")
assert [x["id"] for x in data["checklist"]] == [f"F{i:02}" for i in range(1, 42)]
assert len(data["discussion"]) == 6
for item in data["discussion"]:
    assert all(item[l][k].endswith("?") for l in LANGS for k in ("general", "follow_up"))
for key in ("before", "after"):
    assert Counter(row[key] for row in data["checklist"]) == data["counts"][key]
review = read(ROOT / "READINESS.md")
for row in data["checklist"]:
    assert review.count("| "+row["id"]+" · ") == 1
    for key in ("before_evidence", "evidence"):
        for lang in LANGS:
            refs = row[key][lang]
            assert bool(refs) == (key == "evidence" or row["before"] != "absent")
            for ref in refs:
                lines = read(ROOT / ref["file"]).splitlines()
                start, end = ref["start"], ref["end"]
                assert ref["anchor"].startswith(lang+"-") and 0 < start < end <= len(lines)
                assert lines[start-1] == f'<a id="{ref["anchor"]}"></a>'
                assert lines[start].lstrip("# ") == ref["heading"] and lines[end-1].strip()
                assert ref["file"]+"#"+ref["anchor"] in review
                assert not any(l.startswith("<a id=") for l in lines[start:end])
                if key == "evidence":
                    assert ref["file"] == f"S0{row['section'][1:]}.md"
    assert all(url.startswith("https://docs.python.org/3.14/") and url in review for url in row["sources"])
local = 0
for path in ROOT.iterdir():
    if not path.is_file():
        continue
    assert b"\r" not in path.read_bytes(), path
    assert all(l == l.rstrip() for l in read(path).splitlines()), path
    if path.suffix == ".md":
        for href in re.findall(r"\]\(([^)]+)\)", read(path)):
            if href.startswith("https://"):
                continue
            filename, _, anchor = href.partition("#")
            if filename in {"READY.json", "verification.json"} and not (ROOT / filename).exists():
                continue
            dest = path if not filename else ROOT / filename
            assert dest.is_file(), href
            if anchor:
                assert anchor in anchors(read(dest)), href
            local += 1
if (ROOT / "READY.json").exists():
    assert obj("READY.json")["files"] == {p.name: digest(p.read_bytes()) for p in ROOT.iterdir()
                                        if p.is_file() and p.name != "READY.json"}
print(json.dumps(dict(schema="qil-python-core-verification-v1", status="PASS",
                      implementation=sys.implementation.name, version=sys.version.split()[0],
                      sections=summary, reviewed_source_pins=PINS, original_articles_matched=12,
                      original_mcq=90, original_tasks=30, original_terms=16,
                      added_mcq=sum(s["new_questions"] for s in summary),
                      added_tasks=sum(s["new_tasks"] for s in summary),
                      added_terms=len(added["terms"]), assessment_evidence=len(entries),
                      hash_seeds=SEEDS, timeout_seconds=5, processes=len(SEEDS)*len(runs),
                      stdout_policy="exact including final LF after platform CRLF conversion",
                      checks="Local Markdown links to inputs, RU/EN evidence, lines, keys, shapes, original code and outputs, UTF-8 LF",
                      manual_review="Author review of bilingual explanations, distractors and task outcomes",
                      not_run=["learner code", "package management", "integration", "human acceptance", "external URL sweep"],
                      runs=runs)))
