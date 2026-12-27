"""从原课重新取词，给拼写、复合词、词根和家谱等练习配换词题。"""
import json
import re

from django.conf import settings
from django.core.exceptions import ImproperlyConfigured

from . import morphology, pedigrees
from .compounds import get_compounds
from .families import load_spelling_root
from .tree_compound_practice import compound_question
from .tree_practice import (
    chinese, lesson, lookup, morphology_question, require, sentence_question, spell_question, text,
)
from .tree_skills import SKILLS
from .tree_transfer import family_question

SOURCE = settings.BASE_DIR / "content_sources" / "word-transfer-extra.json"
TOPICS = {
    "spelling": {"spelling"},
    "compound": {"split", "context"},
    "irregular": {"tense", "plural"},
    "root": {"root"},
    "chain": {"tense", "plural", "suffix"},
    "fill": {"y-i", "suffix", "negative"},
}
SENTENCE = {"word", "sentence", "prompt", "hint", "reason"}


def spelling_transfer(row, skill, originals, spelling):
    irregular = skill != "spelling"
    fields = {"word", "clue", "peer"}
    require(set(row) == (fields | {"from"} if irregular else fields), "换词拼写字段")
    q = spell_question(row, spelling)
    if irregular:
        base = row["from"]
        require(text(base) and re.fullmatch("[a-z]+", base) and base != q["word"], "不规则变化原词")
        change = "复数" if skill == "plural" else "过去式"
        q["prompt"] = f"写出 {base} 的{change}。{q['prompt']}"
        q["explanation"] = f"{base} 的{change}是 {q['word']}。{q['explanation']}"
    else:
        require(all(o["kind"] == "spell" and o["word"] == row["peer"] for o in originals),
                f"需要与原题同一拼写家族：{row['word']}")
    return q


def family_transfer(row, topic, originals, relatives):
    en = row.get("word")
    tree, node = lookup(relatives, en, "换词家谱")
    require(tree != en and all(o["word"] in relatives and relatives[o["word"]][0] != tree for o in originals),
            f"要从别的家谱选择变化后的词：{en}")
    if topic == "fill":
        require(set(row) == SENTENCE and any(o["kind"] == "fill" for o in originals), f"独立填空字段或原题：{en}")
        # 与选择题共用挖空和朗读校验，作答时只给词基，家谱列表供判分辨认同族词。
        q = sentence_question("transfer", row, [en], row["reason"],
                              lesson("family", branch="family-" + tree, word=en), ipa=node["ipa"])
        q.update(choices=[], base=tree, relatives=[word for word, (base, _) in relatives.items() if base == tree])
        return q
    if topic == "chain":
        require(node["parent"] != tree, f"多步构词至少有两步变化：{en}")
    return family_question(row, relatives)


def build_extra_questions(data, previous):
    require(isinstance(data, dict) and set(data) == {"schema_version", "groups"} and data["schema_version"] == 1
            and isinstance(data["groups"], list) and data["groups"], "换词扩展版本或分组")
    base = {q["id"]: q for q in previous if q["kind"] != "transfer"}
    former = [q for q in previous if q["kind"] == "transfer"]
    linked = {key for q in former for key in q["origins"]}
    groups = {q["group"] for q in former}
    titles = {q["group_title"] for q in former}
    targets = {q["word"] for q in former}
    spelling = {w["en"]: {**w, "rhyme": group["ipa"]}
                for group in load_spelling_root()["children"] for w in group["words"]}
    compounds = {w["en"]: w for w in get_compounds()}
    relatives = {w["en"]: (t["id"], w) for t in pedigrees.load_data()["trees"] for w in t["nodes"]}
    roots = {f["id"]: {w["id"]: w for w in f["words"]} for category in morphology.load_data()["categories"]
             for f in category["families"] if f["id"].startswith("root-")}
    sentences = {q["speech"].casefold() for q in previous if "___" in q["target"]}
    sentences.update(w["example"]["en"].casefold() for _, w in relatives.values())
    sentences.update(w["example"]["en"].casefold() for w in compounds.values())
    result = []
    for group in data["groups"]:
        require(isinstance(group, dict) and set(group) == {
            "id", "topic", "skill", "title", "contrast", "origins", "questions"
        }, "换词扩展分组字段")
        key, title, topic, skill = (group[k] for k in ("id", "title", "topic", "skill"))
        require(text(key) and re.fullmatch("[a-z]+(-[a-z]+)*", key) and key not in groups, f"换词组编号：{key}")
        require(chinese(title) and title not in titles and chinese(group["contrast"]), f"换词组说明：{key}")
        require(text(skill) and skill in lookup(TOPICS, topic, "换词专题"), f"换词复习重点：{key}")
        groups.add(key)
        titles.add(title)
        origins, rows = group["origins"], group["questions"]
        require(isinstance(origins, list) and origins and isinstance(rows, list) and len(rows) == 2, f"换词组题量：{key}")
        originals = []
        for qid in origins:
            source = lookup(base, qid, "换词原题")
            require(qid not in linked and source["skill"] == skill, f"原题重复关联或重点不符：{qid}")
            linked.add(qid)
            originals.append(source)
        for row in rows:
            require(isinstance(row, dict), f"换词题格式：{key}")
            if topic == "spelling" or (topic == "irregular" and "clue" in row):
                q = spelling_transfer(row, skill, originals, spelling)
                if topic == "irregular":
                    pair = rf"(?<![a-z]){row['from']} → {q['word']}(?![a-z])"
                    require(re.search(pair, group["contrast"]), f"不规则变化与对照不符：{q['word']}")
                mode = "spell"
            elif topic == "compound":
                word = lookup(compounds, row.get("word"), "换词复合词")
                fields = {"word", "cuts", "hint"} if skill == "split" else SENTENCE | {"distractors"}
                require(set(row) == fields and all(o["kind"] == skill for o in originals), f"复合词换词字段：{key}")
                q = compound_question(skill, row, word, compounds)
                mode = "split" if skill == "split" else "sentence"
            elif topic == "root":
                require(set(row) == {"entry", "hint", "distractors"} and text(row["entry"]), f"词根换词字段：{key}")
                # 同形词可能出现在不同枝干，按完整卡片链接核对，不能只看英文拼写。
                entries = lookup(roots, row["entry"].rsplit("-", 1)[0], "换词词根")
                urls = {lesson("morphology", entry=entry) for entry in entries}
                require(all(o["url"] in urls for o in originals), f"换词要沿用原题词根：{key}")
                q = morphology_question("meaning", row, entries)
                mode = "meaning"
            else:
                q = family_transfer(row, topic, originals, relatives)
                mode = "fill" if topic == "fill" else "sentence"
            en = q["word"]
            require(en not in targets and all(en != o["word"] for o in originals), f"换词目标重复：{en}")
            targets.add(en)
            if mode in ("sentence", "fill"):
                sentence = q["speech"].casefold()
                require(sentence not in sentences, f"换词练习重复语境：{en}")
                sentences.add(sentence)
            q.update(kind="transfer", id="transfer-" + en, group=key, group_title=title, skill=skill,
                     transfer_mode=mode, contrast=group["contrast"], origins=origins)
            result.append(q)
        a, b = result[-2:]
        require(a["transfer_mode"] == b["transfer_mode"], f"同组练习方式不一致：{key}")
        for current, other in ((a, b), (b, a)):
            word = re.compile(rf"(?<![a-z]){current['word']}(?![a-z])", re.I)
            before = " ".join([title, current["prompt"], current["hint"], *SKILLS[skill]])
            peer = " ".join([other["prompt"], other["target"], *other["choices"], other["hint"], other["explanation"]])
            require(word.search(group["contrast"]) and not word.search(before + " " + peer),
                    f"检查对照例词或提前给出的答案：{key}")
            if current["answer"] != current["word"]:
                require(current["answer"] not in before + " " + peer, f"提示或同组题泄露选项：{key}")
    return result


def get_extra_questions(previous):
    try:
        data = json.loads(SOURCE.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise ImproperlyConfigured(f"无法读取举一反三扩展文件 {SOURCE.name}") from exc
    return build_extra_questions(data, previous)
