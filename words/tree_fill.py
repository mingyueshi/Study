"""独立词形填空。只编写新语境和提示，变化路径与答后讲解取自家谱。"""
import json
import re

from django.conf import settings
from django.core.exceptions import ImproperlyConfigured

from . import pedigrees
from .tree_practice import chinese, lesson, lookup, question, require, text
from .tree_skills import SKILLS

SOURCE = settings.BASE_DIR / "content_sources" / "word-fill.json"


def build_family_fills(data, kind):
    """两类填词共用原课和变化路径。每个题型用英文目标词固定题号。"""
    require(isinstance(data, dict) and set(data) == {"schema_version", "questions"}
            and data["schema_version"] == 1 and isinstance(data["questions"], list), "独立填空版本或题目列表")
    families = {tree["id"]: {w["en"]: w for w in tree["nodes"]} for tree in pedigrees.load_data()["trees"]}
    bases = {word: base for base, nodes in families.items() for word in nodes}
    sentences = {node["example"]["en"].casefold() for nodes in families.values() for node in nodes.values()}
    seen, questions = set(), []
    for row in data["questions"]:
        require(isinstance(row, dict) and set(row) == {"word", "sentence", "prompt", "hint", "hint2", "skill"},
                "独立填空字段")
        word = row["word"]
        base = lookup(bases, word, "独立填空目标")
        require(base != word and word not in seen, f"填空目标无变化或重复：{word}")
        seen.add(word)
        nodes = families[base]
        sentence = row["sentence"]
        require(text(sentence) and re.fullmatch(r"[A-Z][A-Za-z ,’'\-]+[.?!]", sentence)
                and re.findall(rf"\b{word}\b", sentence, re.I) == [word]
                and sentence.casefold() not in sentences, f"独立填空需新句且只含一次目标词：{word}")
        sentences.add(sentence.casefold())
        # 同一个词基可能有不止一种合适的变化。独立写词可在中文语境里指定一个字母。
        prompt = row["prompt"]
        require(chinese(prompt) and len(re.findall("[a-zA-Z]", prompt)) <= (1 if kind == "recall" else 0),
                f"填空中文语境：{word}")
        require(all(chinese(row[key]) and word not in re.sub("[^a-z]", "", row[key].casefold())
                    for key in ("hint", "hint2")) and row["hint"] != row["hint2"], f"独立填空两级提示：{word}")
        lookup(SKILLS, row["skill"], "独立填空复习重点")

        path = [word]
        while path[-1] != base:
            path.append(nodes[path[-1]]["parent"])
        path.reverse()
        node = nodes[word]
        explanation = f"{word}（{node['pos']}，{node['zh']}）。" + "".join(nodes[w]["note"] for w in path[1:])
        q = question(kind, word, prompt, [], row["hint"], explanation,
                     lesson("family", branch="family-" + base, word=word), ipa=node["ipa"],
                     target=re.sub(rf"\b{word}\b", "___", sentence), speech=sentence)
        q.update(base=base, relatives=list(nodes), hint2=row["hint2"], formation=" → ".join(path), skill=row["skill"])
        questions.append(q)
    return questions


def build_fill_questions(data):
    questions = build_family_fills(data, "fill")
    families = {tree["id"] for tree in pedigrees.load_data()["trees"]}
    require(len(questions) == len(families) and {q["base"] for q in questions} == families,
            "每棵家谱应有且仅有一道独立填空")
    return questions


def get_fill_questions():
    try:
        data = json.loads(SOURCE.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise ImproperlyConfigured(f"无法读取独立填空课程文件 {SOURCE.name}") from exc
    return build_fill_questions(data)
