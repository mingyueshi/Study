"""课内词的学段。分级词表直接读场景单词的课程文件，教材词卡查已发布的编排，两者取较低的学段。"""
import json
from functools import lru_cache

TIERS = {'primary': '小学', 'junior': '初中', 'senior': '高中', 'college': '高中以上'}
TEXTBOOK = 'textbook'
# 学段由低到高，教材之外都算拓展。
ORDER = ('primary', 'junior', 'senior', 'college', TEXTBOOK, 'other')
CODES = {TEXTBOOK: '教材', **TIERS, 'other': '拓展'}


def plain_head(text):
    """单个英文单词的词头，不分大小写；词组、带连字符、撇号或数字的都不算。"""
    head = str(text or '').strip().casefold()
    return head if head.isascii() and head.isalpha() else ''


@lru_cache(maxsize=1)
def tier_index():
    """英文词头到最低的分级学段。小学的词即使也出现在初中分级里，仍算小学。"""
    # 场景单词的目录模块会导入本专题的链接模块，这里延后导入避免循环。
    from .scene_materials import SCENES, SOURCE

    tiers = {}
    for code in sorted(SCENES):
        material = json.loads((SOURCE / f'{code}.json').read_text(encoding='utf-8'))
        for en in material['primary'] or {}:
            if head := plain_head(en):
                tiers.setdefault(head, 'primary')
        for stage in ('junior', 'senior', 'college'):
            for row in material[stage] or []:
                if head := plain_head(row[0]):
                    tiers.setdefault(head, stage)
    return tiers


def textbook_index():
    """教材词头到已发布的册次和单元。每次请求查一次，只取需要的列，先出现的册次单元排在前面。"""
    from catalog.models import Placement, Textbook, published_units

    terms = dict(Textbook.Term.choices)
    rows = Placement.objects.filter(
        item__kind='word', item__status='published', item__module__is_active=True, unit__in=published_units(),
    ).values_list('item__source_key', 'unit__code', 'unit__title', 'unit__textbook_book__textbook__grade__name',
                  'unit__textbook_book__textbook__term', 'unit__textbook_book__textbook__grade__stage__name')
    index = {}
    for source_key, code, title, grade, term, stage in sorted(rows, key=lambda row: row[1]):
        head = plain_head(source_key.rpartition(':')[2])
        if not head:
            continue
        row = index.setdefault(head, {'book': grade + terms.get(term, term), 'units': [], 'stage': ''})
        if ' '.join(title.split()) not in row['units']:
            row['units'].append(' '.join(title.split()))
        row['stage'] = row['stage'] or next((key for key, label in TIERS.items() if label == stage), '')
    return index


class Stages:
    """一次页面请求里各词头的学段。没传教材编排时只按分级词表判断，拓展也照常标出。"""

    def __init__(self, textbook=None):
        self.tiers = tier_index()
        self.textbook = {} if textbook is None else textbook

    def of(self, en):
        """学段标识。stage 是分级和教材里较低的一个，筛选时用它；教材与分级同样低时标教材，册次单元更具体。"""
        head = plain_head(en)
        if not head:
            return None
        tier = self.tiers.get(head, '')
        book = self.textbook.get(head)
        # 教材的学段名称对不上分级时，仍按课内词处理。
        taught = (book or {}).get('stage') or 'college'
        candidates = ([tier] if tier else []) + ([taught] if book else [])
        if book and (not tier or ORDER.index(taught) <= ORDER.index(tier)):
            code, label = TEXTBOOK, CODES[TEXTBOOK] + ' · ' + book['book']
            note = '、'.join(book['units']) + (f'（分级：{TIERS[tier]}）' if tier and tier != taught else '')
        elif tier:
            code, label = tier, TIERS[tier]
            note = f"教材 {book['book']} {'、'.join(book['units'])}" if book else ''
        else:
            code, label, note = 'other', CODES['other'], '不在分级词表和已发布教材里'
        return {'code': code, 'label': label, 'note': note,
                'stage': min(candidates, key=ORDER.index) if candidates else 'other', 'textbook': bool(book)}
