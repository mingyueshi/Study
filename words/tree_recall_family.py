"""收起选择题选项，在不同的句子里独立写出同一个家谱词。"""
import json

from django.conf import settings
from django.core.exceptions import ImproperlyConfigured

from .tree_fill import build_family_fills
from .tree_practice import require

SOURCE = settings.BASE_DIR / "content_sources" / "word-recall-family.json"


def build_family_questions(data):
    questions = build_family_fills(data, "recall")
    require(questions, "独立写词缺少家谱题")
    for question in questions:
        question["recall_mode"] = "family"
    return questions


def get_family_questions():
    try:
        data = json.loads(SOURCE.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise ImproperlyConfigured(f"无法读取独立写词家谱文件 {SOURCE.name}") from exc
    return build_family_questions(data)
