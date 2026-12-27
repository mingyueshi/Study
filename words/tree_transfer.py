"""把原题、换词练习和答后的规则对照连起来。"""
import json
import re

from django.conf import settings
from django.core.exceptions import ImproperlyConfigured

from . import contrasts, pedigrees
from .tree_practice import chinese, lesson, lookup, options, question, require, sentence_question, text
from .tree_skills import SKILLS

SOURCE = settings.BASE_DIR / "content_sources" / "word-transfer.json"


def sound_question(row, skill, pairs):
    pair = lookup(pairs, row.get("pair"), "换词辨析组")
    a, b = pair["words"]
    en = row.get("word")
    words = {w["en"]: w for w in pair["words"]}
    word = lookup(words, en, "换词辨析目标")
    url = lesson("contrast", branch="contrast-" + pair["id"], word=en)
    if skill == "long-short":
        require(set(row) == {"word", "pair"} and {a["sound"], b["sound"]} in ({"ɪ", "iː"}, {"ʊ", "uː"}),
                f"长短元音需要一对不同音的词：{pair['id']}")
        # 原课提示可能举出同组下一题的答案，单题反馈只比较眼前的两个音。
        explanation = (f"{a['en']} {a['ipa']} 是「{a['zh']}」，{b['en']} {b['ipa']} 是「{b['zh']}」。"
                       f"刚听到的元音是 /{word['sound']}/。对照着读，留意元音的长短和音色。")
        return question("transfer", en, "听一听，选出你听到的单词。", list(words),
                        f"意思是「{word['zh']}」。", explanation, url, ipa=word["ipa"])
    require(set(row) == {"word", "pair", "sentence", "prompt", "hint", "reason"}
            and a["ipa"] == b["ipa"] and chinese(row["reason"]),
            f"换词同音辨析：{pair['id']}")
    explanation = (f"{a['en']} 和 {b['en']} 都读 {a['ipa']}。"
                   f"{a['en']} 表示「{a['zh']}」，{b['en']} 表示「{b['zh']}」。{row['reason']}")
    return sentence_question("transfer", row, list(words), explanation, url, ipa=word["ipa"])


def family_question(row, relatives):
    en = row.get("word")
    tree, node = lookup(relatives, en, "换词家谱节点")
    keys = {"word", "sentence", "prompt", "hint", "reason", "distractors"}
    require(set(row) in (keys, keys | {"misspelling"}) and chinese(row["reason"]), f"换词语境字段：{en}")
    # 刻意给出的错拼单列，避免把拼错的选项误当成家谱词或加入朗读。
    others = options(row, "distractors", 1 if "misspelling" in row else 2)
    for other in others:
        require(lookup(relatives, other, "换词干扰项")[0] == tree, f"换词选项须来自同一家谱：{other}")
    choices = [en, *others]
    explanation = row["reason"]
    if "misspelling" in row:
        typo = row["misspelling"]
        require(text(typo) and re.fullmatch("[a-z]+", typo) and typo not in relatives, f"错拼选项：{en}")
        choices.append(typo)
        explanation += f"这里的正确拼写是 {en}，别写成 {typo}。"
    return sentence_question("transfer", row, choices, explanation,
                             lesson("family", branch="family-" + tree, word=en), ipa=node["ipa"])


def build_transfer_questions(data, base_questions):
    require(isinstance(data, dict) and set(data) == {"schema_version", "groups"}
            and data["schema_version"] == 1 and isinstance(data["groups"], list) and data["groups"], "换词练习版本或分组")
    base = {q["id"]: q for q in base_questions if q["kind"] != "transfer"}
    pairs = {p["id"]: p for g in contrasts.load_data()["groups"] for p in g["pairs"]}
    relatives = {w["en"]: (tree["id"], w) for tree in pedigrees.load_data()["trees"] for w in tree["nodes"]}
    sentences = {q["speech"].casefold() for q in base.values() if "___" in q["target"]}
    sentences.update(w["example"]["en"].casefold() for _, w in relatives.values())
    sentences.update(w["example"]["en"].casefold() for pair in pairs.values() for w in pair["words"])
    group_ids, linked, words = set(), set(), set()
    questions = []
    for group in data["groups"]:
        require(isinstance(group, dict) and set(group) == {"id", "title", "skill", "origins", "contrast", "questions"},
                "换词分组字段")
        key, title, contrast, skill = (group[k] for k in ("id", "title", "contrast", "skill"))
        require(text(key) and re.fullmatch("[a-z]+(-[a-z]+)*", key) and key not in group_ids, f"换词组编号：{key}")
        require(chinese(title) and chinese(contrast) and text(skill) and skill in SKILLS, f"换词组说明：{key}")
        group_ids.add(key)
        origins, rows = group["origins"], group["questions"]
        require(isinstance(origins, list) and origins and isinstance(rows, list) and len(rows) == 2,
                f"每组需关联原题并提供两道换词题：{key}")
        originals = []
        for qid in origins:
            source = lookup(base, qid, "换词原题")
            require(qid not in linked and skill == source["skill"], f"原题重复关联或复习重点不符：{qid}")
            linked.add(qid)
            originals.append(source)
        for row in rows:
            require(isinstance(row, dict), f"换词题格式：{key}")
            if skill in ("long-short", "homophone"):
                q = sound_question(row, skill, pairs)
                require(all(set(q["choices"]).isdisjoint(o["choices"]) for o in originals), f"需要换一组辨析词：{key}")
            else:
                q = family_question(row, relatives)
                tree = relatives[q["word"]][0]
                require(all(o["word"] not in relatives or relatives[o["word"]][0] != tree for o in originals),
                        f"换词练习要使用另一棵家谱：{q['word']}")
            en = q["word"]
            require(en not in words and all(en != o["word"] for o in originals), f"换词目标重复：{en}")
            words.add(en)
            answer = re.compile(rf"(?<![a-z]){en}(?![a-z])", re.I)
            require(not answer.search(title + " " + q["hint"]) and answer.search(contrast),
                    f"检查组名、提示和对照例词：{en}")
            if q["target"]:
                sentence = q["speech"].casefold()
                require(sentence not in sentences, f"换词练习重复语境：{en}")
                sentences.add(sentence)
            q.update(group=key, group_title=title, origins=origins, contrast=contrast, skill=skill,
                     transfer_mode="listen" if skill == "long-short" else "sentence")
            questions.append(q)
        # 两题可以任意顺序出现，对照讲解单独保留到组末。
        a, b = questions[-2:]
        for current, other in ((a, b), (b, a)):
            visible = " ".join([*current["choices"], current["target"], current["hint"], current["explanation"]])
            require(not re.search(rf"(?<![a-z]){other['word']}(?![a-z])", visible, re.I), f"提前给出同组答案：{key}")
    return questions


def get_transfer_questions(base_questions):
    try:
        data = json.loads(SOURCE.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise ImproperlyConfigured(f"无法读取举一反三课程文件 {SOURCE.name}") from exc
    return build_transfer_questions(data, base_questions)
