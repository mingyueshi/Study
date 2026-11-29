"""世界文化遗产专题：名录数据加载与结构校验。数据见 data/README.md。

sites.json 的名录信息以 UNESCO《世界遗产名录》官方页面为准（中国 61 处，
截至 2026 年）。序列/跨国遗产取最具代表性的组成点作为地球仪坐标，口径写在
data/README.md。坏数据抛 ``ImproperlyConfigured`` 拒绝上线。
"""
import json
import re
import urllib.parse
from functools import lru_cache
from pathlib import Path

from django.core.exceptions import ImproperlyConfigured

DATA_PATH = Path(__file__).resolve().parent / "data" / "sites.json"
POETRY_PLACES_PATH = Path(__file__).resolve().parents[1] / "poetry" / "map_data" / "places.json"
KINDS = ('culture', 'nature', 'mixed')
KIND_LABELS = {'culture': '文化遗产', 'nature': '自然遗产', 'mixed': '双重遗产'}
DEPTHS = ('featured', 'brief')
MIN_SITES = 60
MIN_FEATURED = 24
CIV_ID_RE = re.compile(r'^[a-z][a-z0-9-]*$')
# 外部延伸资料允许的域名白名单：UNESCO 档案、维基百科词条、维基共享图库分类，
# 以及逐一验证可达的遗产官方管理/博物馆网站（新增官方站先在此登记，再写进数据）。
RESOURCE_HOSTS = frozenset({
    'whc.unesco.org', 'zh.wikipedia.org', 'commons.wikimedia.org',
    'www.dpm.org.cn', 'www.dha.ac.cn', 'www.bmy.com.cn', 'www.jiuzhai.com',
    'www.potalapalace.cn', 'www.szgarden.com.cn', 'www.culturalheritage.mo',
    'www.yinxubwg.cn', 'www.lzmuseum.cn',
    'www.machupicchu.gob.pe', 'www.visitpetra.jo', 'www.tajmahal.gov.in',
    'www.mezquita-catedraldecordoba.es',
    'www.sypm.org.cn', 'www.summerpalace.net.cn', 'www.zkd.cn',
    'bjaxiscloud.com.cn', 'www.bishushanzhuang.com.cn', 'www.jnkzwljt.com',
    'www.mingshisanling.com', 'www.wtsykfwzx.com', 'www.yellowsea-wetland.cn',
    'dttzn.com', 'westlake.hangzhou.gov.cn', 'www.chinaxidi.com.cn',
    'www.huangshan.com.cn', 'www.grandcanalmuseum.cn', 'www.djy517.com',
    'www.huanglong.com', 'www.ljgc517.com', 'tsgw.taian.gov.cn',
    'www.wyschina.com', 'www.zhangjiajieforestpark.com', 'www.fanjingshan.cn',
    'www.lmsk.cn',
    'egymonuments.gov.eg', 'www.ysma.gr', 'ticketing.colosseo.it',
    'www.persepolis.ir', 'boletos.culturaguate.gob.gt',
    'www.rapanuinationalpark.com',
})
MAX_RESOURCES = 4


@lru_cache(maxsize=1)
def load_data():
    with DATA_PATH.open(encoding="utf-8") as file:
        data = json.load(file)
    validate(data)
    return data


def _walk_strings(value):
    if isinstance(value, str):
        yield value
    elif isinstance(value, list):
        for item in value:
            yield from _walk_strings(item)
    elif isinstance(value, dict):
        for item in value.values():
            yield from _walk_strings(item)


def validate(data):
    if data.get("schema_version") != 1 or data.get("source_code") != "primary-heritage":
        raise ImproperlyConfigured("Unsupported heritage dataset.")
    about = data.get("about", [])
    sites = data.get("sites", [])
    if len(about) < 3 or len(sites) < MIN_SITES:
        raise ImproperlyConfigured("世界遗产数据不足：至少 3 张名录说明卡与 60 处遗产。")
    for card in about:
        if not isinstance(card, dict) or not all(isinstance(card.get(key), str) and card[key].strip()
                                                 for key in ("id", "emoji", "title", "text")):
            raise ImproperlyConfigured("名录说明卡字段不全。")
    poetry_ids = _poetry_place_ids()
    seen = set()
    featured = 0
    for site in sites:
        site_id = site.get("id", "")
        if not CIV_ID_RE.fullmatch(site_id) or site_id in seen:
            raise ImproperlyConfigured("遗产 id 缺失、重复或格式不合法：" + repr(site_id))
        seen.add(site_id)
        if site.get("kind") not in KINDS or site.get("depth") not in DEPTHS:
            raise ImproperlyConfigured(f"{site_id} 的类型或分层不合法。")
        if not isinstance(site.get("name"), str) or not site["name"].strip():
            raise ImproperlyConfigured(f"{site_id} 缺少名称。")
        if not isinstance(site.get("country"), str) or not site["country"].strip():
            raise ImproperlyConfigured(f"{site_id} 缺少国家/地区。")
        lat, lng = site.get("lat"), site.get("lng")
        if not all(isinstance(value, (int, float)) for value in (lat, lng)):
            raise ImproperlyConfigured(f"{site_id} 缺少经纬度。")
        if abs(lat) > 90 or abs(lng) > 180:
            raise ImproperlyConfigured(f"{site_id} 的经纬度超出范围。")
        if site["country"] == "中国" and not (15 <= lat <= 55 and 70 <= lng <= 140):
            raise ImproperlyConfigured(f"{site_id} 的坐标落在中国域之外。")
        years = site.get("years")
        if not isinstance(years, list) or not years \
                or not all(isinstance(year, int) and 1978 <= year <= 2099 for year in years):
            raise ImproperlyConfigured(f"{site_id} 的入选年份不合法。")
        ref = site.get("unesco_ref")
        if ref is not None and (not isinstance(ref, int) or not 1 <= ref <= 99999):
            raise ImproperlyConfigured(f"{site_id} 的 UNESCO 编号不合法。")
        poetry_place = site.get("poetry_place")
        if poetry_place is not None and poetry_place not in poetry_ids:
            raise ImproperlyConfigured(f"{site_id} 的诗词地图关联地点不存在：{poetry_place!r}")
        civ = site.get("civ")
        if civ is not None and not CIV_ID_RE.fullmatch(civ):
            raise ImproperlyConfigured(f"{site_id} 的文明巡礼关联 id 格式不合法。")
        blurb = site.get("blurb", "")
        if not isinstance(blurb, str) or len(blurb) < 6:
            raise ImproperlyConfigured(f"{site_id} 缺少一句话简介。")
        image = site.get("image")
        if not isinstance(image, str) \
                or not image.startswith('https://whc.unesco.org/uploads/sites/site_'):
            raise ImproperlyConfigured(f"{site_id} 缺少 UNESCO 官方实景照或链接不合法。")
        images = site.get("images")
        if not isinstance(images, list) or not images:
            raise ImproperlyConfigured(f"{site_id} 的图库缺失。")
        for item in images:
            if not isinstance(item, dict) or not all(isinstance(item.get(key), str) and item[key].strip()
                                                     for key in ("src", "caption", "page")):
                raise ImproperlyConfigured(f"{site_id} 的图库条目字段不全。")
            if not item["src"].startswith(('https://whc.unesco.org/uploads/sites/site_',
                                           'https://thumb.wikimedia.org/wikipedia/commons/thumb/',
                                           'https://upload.wikimedia.org/wikipedia/commons/')):
                raise ImproperlyConfigured(f"{site_id} 的图库图片链接不合法：{item['src'][:60]}")
            if not item["page"].startswith(('https://whc.unesco.org/en/list/',
                                            'https://commons.wikimedia.org/wiki/')):
                raise ImproperlyConfigured(f"{site_id} 的图库出处链接不合法。")
            if '?' in item['src']:
                raise ImproperlyConfigured(f"{site_id} 的图库图片链接不应带查询参数：{item['src'][:60]}")
        resources = site.get("resources")
        if resources is not None:
            if not isinstance(resources, list) or not resources or len(resources) > MAX_RESOURCES:
                raise ImproperlyConfigured(f"{site_id} 的外部资源数量不合法。")
            for item in resources:
                if not isinstance(item, dict) or not all(isinstance(item.get(key), str) and item[key].strip()
                                                         for key in ("label", "url", "note")):
                    raise ImproperlyConfigured(f"{site_id} 的外部资源条目字段不全。")
                parts = urllib.parse.urlsplit(item["url"])
                if parts.scheme != "https" or parts.hostname not in RESOURCE_HOSTS:
                    raise ImproperlyConfigured(f"{site_id} 的外部资源链接不在白名单：{item['url'][:60]}")
        if site["depth"] == "featured":
            featured += 1
            emoji = site.get("emoji", "")
            if not isinstance(emoji, str) or not emoji.strip():
                raise ImproperlyConfigured(f"{site_id} 缺少 emoji 视觉。")
            points = site.get("points")
            if not isinstance(points, list) or len(points) < 3 \
                    or not all(isinstance(point, str) and len(point) >= 8 for point in points):
                raise ImproperlyConfigured(f"{site_id} 的看点不足三条或过短。")
            for key in ("protect", "clue"):
                if not isinstance(site.get(key), str) or len(site[key]) < 8:
                    raise ImproperlyConfigured(f"{site_id} 的 {key} 字段缺失或过短。")
            if site["name"] in site["clue"]:
                raise ImproperlyConfigured(f"{site_id} 的竞猜线索泄露了名字。")
            story = site.get("story")
            if not isinstance(story, list) or len(story) < 2 \
                    or not all(isinstance(paragraph, str) and len(paragraph) >= 40 for paragraph in story):
                raise ImproperlyConfigured(f"{site_id} 的讲解不足两段或过短。")
            facts = site.get("facts")
            if not isinstance(facts, list) or len(facts) < 3 \
                    or not all(isinstance(fact, str) and len(fact) >= 8 for fact in facts):
                raise ImproperlyConfigured(f"{site_id} 的数字与事实不足三条或过短。")
            timeline = site.get("timeline")
            if not isinstance(timeline, list) or len(timeline) < 3 or not all(
                    isinstance(row, list) and len(row) == 2
                    and all(isinstance(cell, str) and cell.strip() for cell in row) for row in timeline):
                raise ImproperlyConfigured(f"{site_id} 的时间线须为 [年代, 事件] 且不少于三行。")
            for key in ("question", "answer"):
                if not isinstance(site.get(key), str) or len(site[key]) < 8:
                    raise ImproperlyConfigured(f"{site_id} 的想一想问答缺失或过短。")
        for text in _walk_strings(site):
            if '"' in text or "\n" in text or "\r" in text:
                raise ImproperlyConfigured(f"{site_id} 的文本出现英文双引号或裸换行。")
            if re.search(r"<[a-zA-Z]", text):
                raise ImproperlyConfigured(f"{site_id} 的文本出现 HTML 标签形态。")
    if featured < MIN_FEATURED:
        raise ImproperlyConfigured("深读卡不足 24 处。")


@lru_cache(maxsize=1)
def _poetry_place_ids():
    """诗词地图地点 id 集合：校验互链用，关联字段指向不存在即拒绝上线。"""
    try:
        with POETRY_PLACES_PATH.open(encoding="utf-8") as file:
            places = json.load(file)["places"]
        return {place["id"] for place in places}
    except (OSError, ValueError, KeyError) as error:
        raise ImproperlyConfigured("无法读取诗词地图地点表用于互链校验。") from error


@lru_cache(maxsize=1)
def site_index():
    return {site["id"]: site for site in load_data()["sites"]}


@lru_cache(maxsize=1)
def quiz_pool():
    """竞猜题池：深读卡按 id 排序保证确定性，前端抽题、服务端复核都基于它。"""
    return tuple(sorted((site for site in load_data()["sites"] if site["depth"] == "featured"),
                        key=lambda site: site["id"]))


@lru_cache(maxsize=1)
def quiz_pool_ids():
    return {site["id"] for site in quiz_pool()}


def ordered_sites():
    """按入选年份（首年）排序，同年按名称，呈现中国申遗史的推进顺序。"""
    return sorted(load_data()["sites"], key=lambda site: (min(site["years"]), site["name"]))


def filters_from_query(kind=None, area=None):
    """GET 参数 → 过滤口径；未知取值一律忽略，返回 (kind, area, 过滤函数)。"""
    kind = kind if kind in KINDS else ""
    area = area if area in ("china", "world") else ""
    def match(site):
        if kind and site["kind"] != kind:
            return False
        if area == "china" and site["country"] != "中国":
            return False
        if area == "world" and site["country"] == "中国":
            return False
        return True
    return kind, area, match


def neighbour_ids(site_id):
    """详情页上一处/下一处：沿 ordered_sites 的顺序绕行。"""
    order = [site["id"] for site in ordered_sites()]
    position = order.index(site_id)
    return order[(position - 1) % len(order)], order[(position + 1) % len(order)]
