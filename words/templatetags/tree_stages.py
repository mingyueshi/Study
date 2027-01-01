"""词以类聚的学段标识：词卡、搜索结果和一词多学共用一枚标识。"""
from django import template

register = template.Library()


@register.inclusion_tag('words/tree_stage.html')
def tree_stage(stages, en):
    """按词头取学段标识；词组或空串不显示。"""
    return {'stage': stages.of(en) if stages is not None else None}


@register.inclusion_tag('words/tree_stage.html')
def row_stage(stage):
    """一词多学的结果行已带学段标识，直接显示。"""
    return {'stage': stage}
