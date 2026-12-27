"""把各类专项练习的选题、提示和干扰项与课程源对齐。"""
import json
import re
from functools import lru_cache

from django.conf import settings
from django.core.exceptions import ImproperlyConfigured
from django.urls import reverse

from . import contrasts, morphology, pedigrees
from .families import load_spelling_root
from .pronunciation import valid_word_ipa
from .tree_skills import SKILLS, skill_for

SOURCE = settings.BASE_DIR / "content_sources" / "word-practice.json"
BASE_KINDS = ("odd", "listen", "build", "meaning", "spell", "form", "homophone", "apply")


def require(condition, message):
    if not condition:
        raise ImproperlyConfigured(f"词以类聚专项练习异常：{message}")


def text(value):
    return isinstance(value, str) and value.strip() == value and value and not re.search(r'[<>"\r\n]', value)


def chinese(value):
    return text(value) and re.search("[一-鿿]", value)


def lookup(table, key, label):
    require(text(key) and key in table, f"{label}引用无效：{key}")
    return table[key]


def options(row, field, size):
    values = row.get(field)
    require(isinstance(values, list) and len(values) == size and all(map(text, values))
            and len(set(values)) == size, f"选项缺失或重复：{row}")
    return values


def lesson(root, **params):
    return reverse("words-tree", query={"root": root, **params}, fragment="tree-panel")


def question(kind, word, prompt, choices, hint, explanation, url, *, ipa, target="", answer=None, speech=None):
    # 题型和目标词固定身份，换题序或打乱选项不会错配浏览器里的错题。
    key = f"{kind}-{word}"
    require(valid_word_ipa(ipa), f"答后整词音标：{key}")
    require(chinese(hint) and chinese(explanation), f"缺少提示或解析：{key}")
    require(not re.search(rf"\b{word}\b", hint, re.I), f"提示直接给出答案：{key}")
    require(len(set(choices)) == len(choices), f"重复选项：{key}")
    return {"kind": kind, "id": key, "word": word, "ipa": ipa, "prompt": prompt, "target": target, "choices": choices,
            "answer": answer or word, "speech": speech or word, "hint": hint,
            "explanation": explanation, "url": url}


def rhyme(ipa):
    # 单音节词从第一个元音比较，避免把 pine 中 /aɪn/ 误当作 pin 中的 /ɪn/。
    vowels = list(re.finditer("[aeiouæɑɒɔəɜʊɪʌ]+", ipa))
    require(len(vowels) == 1, f"押韵题只选单音节词：{ipa}")
    return "/" + ipa[vowels[0].start():]


def odd_question(row, spelling, pronunciations):
    group = options(row, "group", 3)
    words = [lookup(spelling, en, "拼写家族") for en in group]
    ending = words[0]["ending"]
    require(all(w["ending"] == ending for w in words), f"词尾不一致：{group}")
    answer = row.get("word")
    if text(answer) and answer in spelling:
        ipa = spelling[answer]["ipa"]
        url = lesson("spelling", word=answer)
    else:
        ipa, branch = lookup(pronunciations, answer, "不同类单词")
        url = lesson("contrast", branch=branch, word=answer)
    names = "、".join(group)
    rule = row.get("rule")
    if rule == "letters":
        size = len(ending)
        require(len(answer) >= size and not answer.endswith(ending), f"拼写无差别：{answer}")
        prompt = f"哪个词的最后 {size} 个字母与另外三个不同？"
        hint = f"从右往左数 {size} 个字母。即使发音相同，也要比较字母的写法。"
        explanation = f"{names} 都以 -{ending} 结尾，{answer} 的最后 {size} 个字母是 {answer[-size:]}。"
    else:
        require(rule == "rhyme", f"找不同的规则：{rule}")
        sound = words[0]["rhyme"]
        require(all(rhyme(w["ipa"]) == sound for w in words), f"韵脚不一致：{group}")
        other = rhyme(ipa)
        require(other != sound, f"韵脚无差别：{answer}")
        prompt = "哪一个词和另外三个不押韵？"
        hint = f"从元音开始往后听，三个词都以 {sound} 收尾。"
        explanation = f"{names} 的韵脚都是 {sound}。{answer} 读 {ipa}，韵脚是 {other}。"
    return question("odd", answer, prompt, [*group, answer], hint, explanation, url, ipa=ipa)


def listen_question(row, pairs):
    pair = lookup(pairs, row.get("pair"), "辨析组")
    choices = {w["en"]: w for w in pair["words"]}
    en = row.get("word")
    word = lookup(choices, en, "听音目标")
    a, b = choices.values()
    require(a["ipa"] != b["ipa"], f"同音词不能单独听辨：{pair['id']}")
    explanation = f"{en} {word['ipa']} 表示「{word['zh']}」。{pair['hint']}"
    return question("listen", en, "听一听，选出你听到的单词。", list(choices), f"意思是「{word['zh']}」。",
                    explanation, lesson("contrast", branch="contrast-" + pair["id"], word=en), ipa=word["ipa"])


def sentence_question(kind, row, choices, explanation, url, *, ipa):
    """挖空与朗读共用完整原句。只有同音题适合在作答前听整句。"""
    en = row["word"]
    sentence = row.get("sentence")
    require(text(sentence) and re.fullmatch(r"[A-Z][A-Za-z ,'’\-]+[.?!]", sentence), f"英文语境：{en}")
    for choice in choices:
        hits = re.findall(rf"\b{choice}\b", sentence, re.I)
        require(hits == ([en] if choice == en else []), f"原句应只含一次目标词，不含干扰项：{en}")
    prompt = row.get("prompt")
    require(chinese(prompt) and not re.search("[a-zA-Z]", prompt), f"中文情境：{en}")
    target = re.sub(rf"\b{en}\b", "___", sentence)
    return question(kind, en, prompt, choices, row.get("hint"), explanation, url,
                    ipa=ipa, target=target, speech=sentence)


def homophone_question(row, pairs):
    pair = lookup(pairs, row.get("pair"), "同音组")
    words = {w["en"]: w for w in pair["words"]}
    word = lookup(words, row.get("word"), "同音目标")
    a, b = words.values()
    require(a["ipa"] == b["ipa"], f"语境辨析需要同音词：{pair['id']}")
    explanation = (f"{a['en']} 和 {b['en']} 都读 {a['ipa']}。"
                   f"{a['en']} 表示「{a['zh']}」，{b['en']} 表示「{b['zh']}」。{row.get('hint', '')}")
    url = lesson("contrast", branch="contrast-" + pair["id"], word=word["en"])
    return sentence_question("homophone", row, list(words), explanation, url, ipa=word["ipa"])


def morphology_question(kind, row, entries):
    w = lookup(entries, row.get("entry"), "构词卡")
    en, zh = w["en"], w["zh"]
    url = lesson("morphology", entry=w["id"])
    if kind == "build":
        parts = [part["text"] for part in w["parts"]]
        require("".join(parts) == en, f"片段无法拼回原词：{en}")
        explanation = f"{w['build']}。{w['note']}"
        return question(kind, en, f"用全部片段拼出表示「{zh}」的单词。", parts, row.get("hint"),
                        explanation, url, ipa=w["ipa"])
    distractors = options(row, "distractors", 2)
    require(all(map(chinese, distractors)), f"释义干扰项：{en}")
    parts = " + ".join(f"{p['text']}（{p['meaning']}）" for p in w["parts"])
    explanation = f"{parts}。{w['note']} {w['example']['en']} {w['example']['zh']}"
    return question(kind, en, "根据构词线索，猜猜这个词的意思。", [zh, *distractors], row.get("hint"),
                    explanation, url, ipa=w["ipa"], target=en, answer=zh)


def spell_question(row, spelling):
    en = row.get("word")
    w = lookup(spelling, en, "拼写词")
    clue = row.get("clue")
    require(chinese(clue) and not re.search("[a-zA-Z]", clue), f"拼写语境：{en}")
    prompt = f"{clue}请拼出「{w['zh']}」，首字母是 {en[0]}，共 {len(en)} 个字母。"
    peer = lookup(spelling, row.get("peer"), "同家族提示词")
    require(peer["ending"] == w["ending"] and peer != w, f"提示词不合适：{en}")
    hint = f"和 {peer['en']} 押韵，最后 {len(w['ending'])} 个字母也一样。"
    explanation = f"{w['stem']} + {w['ending']} → {en} {w['ipa']}。词尾 -{w['ending']} 读 {w['rhyme']}。"
    return question("spell", en, prompt, [], hint, explanation, lesson("spelling", word=en), ipa=w["ipa"])


def form_question(row, relatives):
    en = row.get("word")
    family, w = lookup(relatives, en, "家谱节点")
    distractors = options(row, "distractors", 2)
    sentence = w["example"]["en"]
    for other in distractors:
        tree, _ = lookup(relatives, other, "干扰词")
        require(tree == family and not re.search(rf"\b{other}\b", sentence, re.I), f"家谱选项：{other}")
    target = re.sub(rf"\b{en}\b", "___", sentence, flags=re.I)
    require(target.count("___") == 1, f"词形填空：{en}")
    prompt = f"按句意选出合适的词形。{w['example']['zh']}"
    explanation = f"这里用{w['pos']} {en}，表示「{w['zh']}」。{w['note']}"
    return question("form", en, prompt, [en, *distractors], row.get("hint"), explanation,
                    lesson("family", branch="family-" + family, word=en), ipa=w["ipa"], target=target, speech=sentence)


def application_question(row, relatives):
    en = row.get("word")
    family, word = lookup(relatives, en, "综合题目标")
    distractors = options(row, "distractors", 3)
    for other in distractors:
        tree, _ = lookup(relatives, other, "综合题干扰词")
        require(tree == family, f"综合题选项应来自同一家谱：{other}")
    reason = row.get("reason")
    require(chinese(reason), f"综合题缺少语境解释：{en}")
    explanation = f"{reason}{word['note']}"
    url = lesson("family", branch="family-" + family, word=en)
    return sentence_question("apply", row, [en, *distractors], explanation, url, ipa=word["ipa"])


def build_questions(data):
    require(isinstance(data, dict) and data.get("schema_version") == 1, "版本")
    require(set(data) == {"schema_version", *BASE_KINDS}, "题型")
    spelling = {w["en"]: {**w, "rhyme": group["ipa"]}
                for group in load_spelling_root()["children"] for w in group["words"]}
    pairs = {p["id"]: p for group in contrasts.load_data()["groups"] for p in group["pairs"]}
    pair_kinds = {p["id"]: g["id"] for g in contrasts.load_data()["groups"] for p in g["pairs"]}
    pronunciations = {w["en"]: (w["ipa"], "contrast-" + p["id"])
                      for p in pairs.values() for w in p["words"]}
    entries = {w["id"]: w for group in morphology.load_data()["categories"]
               for family in group["families"] for w in family["words"]}
    relatives = {w["en"]: (t["id"], w) for t in pedigrees.load_data()["trees"] for w in t["nodes"]}
    questions = []
    seen = set()
    for kind in BASE_KINDS:
        rows = data[kind]
        require(isinstance(rows, list) and rows, f"题目列表：{kind}")
        for row in rows:
            require(isinstance(row, dict), f"题目格式：{kind}")
            if kind == "odd":
                q = odd_question(row, spelling, pronunciations)
            elif kind == "listen":
                q = listen_question(row, pairs)
            elif kind in ("build", "meaning"):
                q = morphology_question(kind, row, entries)
            elif kind == "spell":
                q = spell_question(row, spelling)
            elif kind == "form":
                q = form_question(row, relatives)
            elif kind == "homophone":
                q = homophone_question(row, pairs)
            else:
                q = application_question(row, relatives)
            require(q["id"] not in seen, f"题目重复：{q['id']}")
            q["skill"] = skill_for(q, row, pair_kinds, relatives)
            require(q["skill"] in SKILLS, f"缺少复习重点：{q['id']}")
            seen.add(q["id"])
            questions.append(q)
    applications = [q for q in questions if q["kind"] == "apply"]
    families = [relatives[q["word"]][0] for q in applications]
    require(len(families) == len(set(families)) == len(pedigrees.load_data()["trees"]),
            "每棵家谱应有且仅有一道综合应用题")
    examples = {w["example"]["en"].casefold() for _, w in relatives.values()}
    for q in applications:
        sentence = q["speech"].casefold()
        require(sentence not in examples, f"综合应用题应使用新语境：{q['id']}")
        examples.add(sentence)
    return questions


def answer_mode(q):
    """判分和成长报告按实际作答方式归类。听写有语音示范，只证明拼写。"""
    if q['kind'] == 'usage':
        return 'fill'
    if q['kind'] == 'recall':
        return 'fill' if q['recall_mode'] == 'family' else 'spell'
    return q.get('transfer_mode', q['kind'])


@lru_cache(maxsize=1)
def get_questions():
    from .tree_compound_practice import get_compound_questions
    from .tree_correct import get_correct_questions
    from .tree_fill import get_fill_questions
    from .tree_reading import get_reading_questions
    from .tree_recall import get_recall_questions
    from .tree_transfer import get_transfer_questions
    from .tree_transfer_extra import get_extra_questions
    from .tree_usage import get_usage_questions

    try:
        data = json.loads(SOURCE.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise ImproperlyConfigured(f"无法读取专项练习课程文件 {SOURCE.name}") from exc
    base = build_questions(data)
    questions = [*base, *get_compound_questions(), *get_transfer_questions(base),
                 *get_fill_questions(), *get_correct_questions(), *get_reading_questions()]
    questions.extend(get_extra_questions(questions))
    questions.extend(get_recall_questions(questions))
    questions.extend(get_usage_questions(questions))
    require(len({q["id"] for q in questions}) == len(questions), "跨题库题号重复")
    for q in questions:
        require(q.get("skill") in SKILLS, f"缺少复习重点：{q['id']}")
    return questions
