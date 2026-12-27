"""复合词专项。只编排题目，拆法、词义、插图和回看链接均取自工坊。"""
import json

from django.conf import settings
from django.core.exceptions import ImproperlyConfigured
from django.templatetags.static import static

from .compounds import compound_url, get_compounds
from .tree_practice import chinese, lookup, options, question, require, sentence_question

SOURCE = settings.BASE_DIR / "content_sources" / "word-practice-compounds.json"
KINDS = ("picture", "split", "context")


def split_choices(row, word):
    en = word["en"]
    # 只编排两个错误切点，选项始终拼回同一个词，不把拼写错误当作拆词线索。
    cuts = row.get("cuts")
    boundary = len(word["left"])
    require(isinstance(cuts, list) and len(cuts) == 2
            and all(type(i) is int and 2 <= i <= len(en) - 2 for i in cuts)
            and len({boundary, *cuts}) == 3, f"拆词位置错误或重复：{en}")
    return [en[:i] + " + " + en[i:] for i in [boundary, *cuts]]


def compound_question(kind, row, word, course):
    en, left, right = word["en"], word["left"], word["right"]
    url = compound_url(en)
    explanation = (f"{left}（{word['left_zh']}） + {right}（{word['right_zh']}）"
                   f" → {en}（{word['zh']}）。{word['note']}")
    if kind == "picture":
        return question(kind, en, "看图，把两个词按顺序拼成一个单词。", [left, right],
                        row.get("hint"), explanation, url, ipa=word["ipa"])
    if kind == "split":
        choices = split_choices(row, word)
        return question(kind, en, f"表示「{word['zh']}」的这个词，应该从哪里拆开？", choices,
                        row.get("hint"), explanation, url, ipa=word["ipa"], target=en, answer=choices[0])

    distractors = options(row, "distractors", 2)
    others = [lookup(course, other, "复合词干扰项") for other in distractors]
    reason = row.get("reason")
    require(chinese(reason), f"缺少复合词选用理由：{en}")
    comparisons = "、".join(f"{w['en']}（{w['zh']}）" for w in others)
    explanation = f"{reason}{left} + {right} → {en}（{word['zh']}）。再比较一下 {comparisons}。"
    return sentence_question(kind, row, [en, *distractors], explanation, url, ipa=word["ipa"])


def build_compound_questions(data):
    require(isinstance(data, dict) and data.get("schema_version") == 1
            and set(data) == {"schema_version", *KINDS}, "复合词题型或版本")
    course = {word["en"]: word for word in get_compounds()}
    sentences = {word["example"]["en"].casefold() for word in course.values()}
    seen, questions = set(), []
    for kind in KINDS:
        rows = data[kind]
        require(isinstance(rows, list) and rows, f"缺少复合词题目：{kind}")
        for row in rows:
            require(isinstance(row, dict), f"复合词题目格式：{kind}")
            en = row.get("word")
            word = lookup(course, en, "复合词目标")
            require(en not in seen, f"复合词重复出题：{en}")
            seen.add(en)
            q = compound_question(kind, row, word, course)
            if kind == "context":
                sentence = q["speech"].casefold()
                require(sentence not in sentences, f"复合词语境重复：{en}")
                sentences.add(sentence)
            q.update(skill=kind, image=static(f"words/compounds/{en}.svg"), alt=f"{word['zh']}插图")
            questions.append(q)
    require(seen == course.keys(), f"缺少复合词专项练习：{sorted(course.keys() - seen)}")
    return questions


def get_compound_questions():
    try:
        data = json.loads(SOURCE.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise ImproperlyConfigured(f"无法读取复合词练习文件 {SOURCE.name}") from exc
    return build_compound_questions(data)
