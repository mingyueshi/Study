"""从复合词插图或中文释义回忆并写出整词。题源只补场景、提示和原课定位。"""
import json
import re

from django.conf import settings
from django.core.exceptions import ImproperlyConfigured
from django.templatetags.static import static

from . import morphology
from .compounds import compound_url, get_compounds
from .tree_practice import chinese, lesson, lookup, question, require
from .tree_skills import WORD_SKILLS

SOURCE = settings.BASE_DIR / "content_sources" / "word-recall-clues.json"


def build_clue_questions(data, *, second_hint=False):
    require(isinstance(data, dict) and set(data) == {"schema_version", "image", "definition"}
            and type(data["schema_version"]) is int and data["schema_version"] == 1, "看图和释义写词版本")
    compounds = {w["en"]: w for w in get_compounds()}
    entries = {w["id"]: w for category in morphology.load_data()["categories"]
               for family in category["families"] for w in family["words"]}
    seen, clues, questions = set(), set(), []
    for mode, source, field in (("image", compounds, "word"), ("definition", entries, "entry")):
        fields = {field, "clue", "hint"}
        if second_hint:
            fields.add("hint2")
        rows = data[mode]
        require(isinstance(rows, list) and rows, f"独立写词缺少题目：{mode}")
        for row in rows:
            require(isinstance(row, dict) and set(row) == fields, f"独立写词题目字段：{mode}")
            w = lookup(source, row[field], "独立写词原课")
            en, zh = w["en"], w["zh"]
            require(en not in seen, f"独立写词目标重复：{en}")
            seen.add(en)
            clue, hint = row["clue"], row["hint"]
            require(chinese(clue) and clue not in clues and chinese(hint) and clue != hint,
                    f"独立写词情境与提示：{en}")
            if second_hint:
                require(chinese(row["hint2"]) and row["hint2"] not in (clue, hint), f"独立写词第二级提示：{en}")
            clues.add(clue)
            if mode == "image":
                action = "看图写出"
                build = f"{w['left']}（{w['left_zh']}） + {w['right']}（{w['right_zh']}） → {en}"
                url = compound_url(en)
                skill = "picture"
            else:
                action = "请拼出"
                build = w["build"]
                url = lesson("morphology", entry=w["id"])
                skill = next((key for key, words in WORD_SKILLS.items() if en in words), w["id"].split("-")[0])
            prompt = f"{clue}{action}「{zh}」，以 {en[0]} 开头，共 {len(en)} 个字母。"
            # 题面已经给了首字母，连同两级提示也不能拼出整词。
            visible = prompt + hint + row.get("hint2", "")
            require(en not in re.sub("[^a-z]", "", visible.casefold()), f"独立写词提前给出答案：{en}")
            q = question("recall", en, prompt, [], hint, f"{build}（{zh}）。{w['note']}", url, ipa=w["ipa"])
            q.update(recall_mode=mode, skill=skill)
            if second_hint:
                q["hint2"] = row["hint2"]
            if mode == "image":
                q.update(image=static(f"words/compounds/{en}.svg"), alt=f"{zh}插图")
            questions.append(q)
    return questions


def get_clue_questions():
    try:
        data = json.loads(SOURCE.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise ImproperlyConfigured(f"无法读取独立写词文件 {SOURCE.name}") from exc
    return build_clue_questions(data)
