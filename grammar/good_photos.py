"""「好」的实景从已有英语专题引用，只在本课维护图注。"""
import json
import re
from pathlib import Path

from django.core.exceptions import ImproperlyConfigured

PHOTO_PATH = Path(__file__).resolve().parents[1] / 'content_sources' / 'english-good-photos.json'


def _manifest(topic):
    path = PHOTO_PATH.with_name(f'english-{topic}-photos.json')
    if not path.is_file():
        raise ImproperlyConfigured(f'找不到 {topic} 的照片清单')
    return json.loads(path.read_text(encoding='utf-8'))


def validate_photos(data):
    if not isinstance(data, dict) or not data:
        raise ImproperlyConfigured('「好」缺少实景照片')
    sources, photos = {}, {}
    for key, ref in data.items():
        if not (isinstance(ref, dict) and set(ref) == {'topic', 'caption'}
                and all(isinstance(value, str) and re.fullmatch('[a-z][a-z0-9-]*', value)
                        for value in (key, ref['topic']))
                and ref['topic'] != 'good' and isinstance(ref['caption'], str)
                and re.search(r'[\u4e00-\u9fff]', ref['caption'])):
            raise ImproperlyConfigured(f'「好」的照片 {key} 需要来源专题和中文图注')
        topic = ref['topic']
        if topic not in sources:
            sources[topic] = _manifest(topic)
        item = sources[topic].get(key) if isinstance(sources[topic], dict) else None
        if not (isinstance(item, dict) and item.get('file') == f'{key}.jpg'
                and all(isinstance(item.get(field), str) and item[field].strip()
                        for field in ('alt', 'author', 'license', 'url', 'license_url'))
                and all(item[field].startswith('https://') for field in ('url', 'license_url'))):
            raise ImproperlyConfigured(f'{topic} 的照片 {key} 缺少原图、说明、署名或许可')
        src = f'english_{topic.replace("-", "_")}/photos/{key}.jpg'
        if not (PHOTO_PATH.parents[1] / 'static' / src).is_file():
            raise ImproperlyConfigured(f'找不到本地照片 {src}')
        photos[key] = {**item, 'id': key, 'src': src, 'caption': ref['caption']}
    return photos


def prepare_photos():
    return validate_photos(json.loads(PHOTO_PATH.read_text(encoding='utf-8')))
