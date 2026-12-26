"""为原先仅有拼块或纠错的词补独写题，按需逐级给出线索。"""
import json

from django.conf import settings
from django.core.exceptions import ImproperlyConfigured

from .tree_practice import require
from .tree_recall_clues import build_clue_questions
from .tree_recall_family import build_family_questions

SOURCE = settings.BASE_DIR / "content_sources" / "word-recall-extra.json"


def build_extra_recall_questions(data):
    require(isinstance(data, dict) and set(data) == {"schema_version", "image", "definition", "family"},
            "独立写词补充题源字段")
    clues = {key: data[key] for key in ("schema_version", "image", "definition")}
    questions = build_clue_questions(clues, second_hint=True)
    questions.extend(build_family_questions({"schema_version": data["schema_version"], "questions": data["family"]}))
    require(len({q["word"] for q in questions}) == len(questions), "独立写词补充目标重复")
    return questions


def get_extra_recall_questions():
    try:
        data = json.loads(SOURCE.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise ImproperlyConfigured(f"无法读取独立写词补充文件 {SOURCE.name}") from exc
    return build_extra_recall_questions(data)
