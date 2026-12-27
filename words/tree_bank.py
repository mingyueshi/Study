"""公共练习题库。只按课程内容生成版本，不读取请求中的账号或复习状态。"""
import gzip
import json
from functools import lru_cache
from hashlib import sha256
from typing import NamedTuple

from django.http import HttpResponse, HttpResponseNotFound
from django.templatetags.static import static
from django.utils.cache import get_conditional_response
from django.utils.http import parse_header_parameters
from django.views.decorators.http import require_safe
from django.views.decorators.vary import vary_on_headers

from .tree_growth import question_index
from .tree_mastery import usage_clues, usage_pairs
from .tree_practice import get_questions
from .tree_reading import get_passages


class Bank(NamedTuple):
    version: str
    raw: bytes
    compressed: bytes


@lru_cache(maxsize=1)
def practice_passages():
    return {key: {**item, 'image': static(f'words/readings/{key}.svg')}
            for key, item in get_passages().items()}


@lru_cache(maxsize=1)
def practice_bank():
    data = {
        'questions': get_questions(), 'passages': practice_passages(), 'clues': usage_clues(),
        'usagePairs': {qid: link['id'] for qid, link in usage_pairs(question_index()[0]).items()},
    }
    raw = json.dumps(data, ensure_ascii=False, separators=(',', ':')).encode()
    return Bank(sha256(raw).hexdigest()[:20], raw, gzip.compress(raw, compresslevel=6, mtime=0))


def accepts_gzip(header):
    for item in header.split(','):
        name, params = parse_header_parameters(item.strip())
        if name == 'gzip':
            try:
                return float(params.get('q', '1')) > 0
            except ValueError:
                return False
    return False


@require_safe
@vary_on_headers('Accept-Encoding')
def bank_page(request, version):
    bank = practice_bank()
    if version != bank.version:
        return HttpResponseNotFound(headers={'Cache-Control': 'no-store'})
    compressed = accepts_gzip(request.headers.get('Accept-Encoding', ''))
    response = HttpResponse(bank.compressed if compressed else bank.raw, content_type='application/json')
    if compressed:
        response['Content-Encoding'] = 'gzip'
    response['Cache-Control'] = 'public, max-age=31536000, immutable'
    response['ETag'] = f'W/"{version}"'
    return get_conditional_response(request, etag=response['ETag'], response=response)
