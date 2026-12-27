"""单词家谱。按出现顺序连接父词和子词，节点的英文拼写同时用于深链接。"""
import json
import re
from collections import Counter
from functools import lru_cache

from django.conf import settings
from django.core.exceptions import ImproperlyConfigured

from .pronunciation import valid_word_ipa

SOURCE = settings.BASE_DIR / "content_sources" / "word-pedigrees.json"


def require(condition, message):
    if not condition:
        raise ImproperlyConfigured(f"单词家谱数据异常：{message}")


def text(value):
    return isinstance(value, str) and bool(value.strip()) and not re.search(r'[<>"\r\n]', value)


def chinese(value):
    return text(value) and re.search(r"[一-鿿]", value)


def spelling_segments(node):
    """完整保留父词时标出两端新增的字母，变形时按课文标出的边界拆分。"""
    word, parent = node["en"], node["parent"]
    if not parent:
        require("changes" not in node, f"根词没有拼写变化：{word}")
        return [(word, False)]
    if "changes" in node:
        marked = node["changes"]
        require(text(marked) and re.fullmatch(r"[a-z]*(?:\[[a-z]+\][a-z]*)+", marked)
                and marked.replace("[", "").replace("]", "") == word, f"变化标记与拼写不符：{word}")
        parts = [(s.strip("[]"), s.startswith("[")) for s in re.findall(r"\[[a-z]+\]|[a-z]+", marked)]
        original = iter(parent)
        require(all(c in original for part, changed in parts if not changed for c in part),
                f"未标记的字母无法从父词中找到：{word}")
        return parts
    require(word.count(parent) == 1, f"需标明拼写变化：{word}")
    before, _, after = word.partition(parent)
    return [(s, changed) for s, changed in ((before, True), (parent, False), (after, True)) if s]


def validate(data):
    require(isinstance(data, dict) and data.get("schema_version") == 1, "版本")
    trees = data.get("trees")
    require(isinstance(trees, list) and trees, "缺少家谱")
    spellings = set()
    for tree in trees:
        require(isinstance(tree, dict), "家谱格式")
        key = tree.get("id")
        require(text(key) and re.fullmatch(r"[a-z]+", key), f"根词 ID：{key}")
        require(chinese(tree.get("topic")) and chinese(tree.get("hint")), f"分组或提示：{key}")
        nodes = tree.get("nodes")
        require(isinstance(nodes, list) and len(nodes) >= 4, f"每棵家谱至少四个词：{key}")
        depths, children = {}, Counter()
        for index, node in enumerate(nodes):
            require(isinstance(node, dict), f"节点格式：{key}")
            word, parent = node.get("en"), node.get("parent")
            require(text(word) and re.fullmatch(r"[a-z]+", word) and word not in spellings,
                    f"拼写有误或重复：{word}")
            spellings.add(word)
            if index == 0:
                require(word == key and parent == "", f"首个节点应为根词：{key}")
                depths[word] = 0
            else:
                require(text(parent) and parent in depths, f"父词应先出现在本家谱：{word}")
                depths[word] = depths[parent] + 1
                require(depths[word] <= 2, f"超过三层：{word}")
                children[parent] += 1
                require(children[parent] <= (4 if parent == key else 3), f"分支过多：{parent}")
            spelling_segments(node)
            require(valid_word_ipa(node.get("ipa")), f"{word} 的英式音标")
            for field in ("zh", "pos", "note"):
                require(chinese(node.get(field)), f"{word} 的 {field}")
            if "speech" in node:
                speech = node["speech"]
                require(text(speech) and re.fullmatch(r"[a-z]+(?:[ -][a-z]+)*", speech),
                        f"朗读拼写：{word}")
            example = node.get("example")
            require(isinstance(example, dict) and text(example.get("en")) and not chinese(example["en"])
                    and chinese(example.get("zh")),
                    f"双语例句：{word}")
            require(len(re.findall(r"\b" + word + r"\b", example["en"], re.I)) == 1,
                    f"英文例句应完整使用一次目标词：{word}")
        require(children[key] >= 2, f"根词至少应有两个分支：{key}")


@lru_cache(maxsize=1)
def load_data():
    try:
        data = json.loads(SOURCE.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise ImproperlyConfigured(f"无法读取单词家谱课程文件 {SOURCE.name}") from exc
    validate(data)
    return data
