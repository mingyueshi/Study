#!/usr/bin/env python3
"""从 content_sources 生成专题与学习册。服务直接读取生成的文件。"""
import argparse
from hashlib import sha256
import json
import re
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[1]
SOURCE = PROJECT / 'content_sources'
TEMPLATES = PROJECT / 'templates' / 'study_topics'
STATIC = PROJECT / 'static' / 'study_topics'
TOPICS = {
    'history': ('', '', ('index',)),
    'geo': ('', '', ('index',)),
    'history-timeline': ('study-timeline', 'history-timeline', ('index', 'timeline', 'era', 'event', 'dynasties', 'people', 'person', 'civilizations', 'civilization', 'ancient-science', 'technology', 'silk-road', 'silk-city', 'territory')),
    'geo-map': ('study-atlas', 'geography-atlas', ('index', 'china', 'china-3d', 'life-maps', 'animals', 'plants', 'world', 'world-3d', 'world-animals', 'world-plants', 'province', 'province-culture', 'china-landscapes', 'voyages', 'places', 'routes', 'gallery')),
    'earth': ('study-earth', 'geography-earth', ('index', 'rocks', 'quakes', 'plates', 'age')),
    'ocean': ('study-ocean', 'geography-ocean', ('index', 'currents', 'tides', 'life', 'seafloor')),
    'climate': ('study-climate', 'geography-climate', ('index', 'weather', 'types', 'china')),
    'map-skills': ('study-map-skills', 'geography-map-skills', ('index', 'scale', 'direction', 'legend', 'contours', 'profile')),
}
COURSES = ('astro', 'lit', 'sci', 'matter', 'microbes', 'probability', 'computing', 'food', 'hanzi-evo')
# 数据全局名：slug 含连字符时 .upper() 不是合法 JS 标识符，需要单独映射。
COURSE_GLOBALS = {'hanzi-evo': 'HANZI_EVO'}
EVOLUTION_CHARS = PROJECT / 'hanzi' / 'evolution_chars.py'
COURSE_IMAGE = re.compile(r"(?:img|hero): '(images/[^']+)'")
HEAD_ASSET = re.compile(r'<(?:link rel="stylesheet" href|script src)="([^"]+)"[^>]*>')
MAIN = re.compile(r'<main\b([^>]*)>(.*?)</main>', re.DOTALL)
LIFE_MAP_PAGES = ('animals', 'plants', 'world-animals', 'world-plants')
ATLAS_GUIDES = ('china-landscapes', 'voyages')
ATLAS_3D_ROUTES = {
    'china-3d.html': 'geography-china-terrain',
    'world-3d.html': 'geography-globe',
}
ATLAS_TOPIC_ROUTES = {
    'life-maps.html': 'geography-life-maps',
    **{f'{name}.html': f'geography-life-maps-{name}' for name in LIFE_MAP_PAGES},
    'province-culture.html': 'geography-province-culture',
    **{f'{name}.html': f'geography-{name}' for name in ATLAS_GUIDES},
    **ATLAS_3D_ROUTES,
    '../geo/index.html': 'geography-study',
}
MEDIA_RENDERERS = {
    ('history-timeline', 'era-app.js'): 'image',
    ('history-timeline', 'event-app.js'): 'item',
    ('geo-map', 'media.js'): 'img',
}
HISTORY_VERSIONED_ASSETS = {
    'content.js', 'shared.js', 'navigation.js', 'timeline-data.js', 'timeline-app.js', 'timeline.css',
    'influence-data.js', 'people-data.js', 'people-shared.js', 'people.css', 'dynasty-app.js', 'dynasty.css',
}
LESSON_HOOKS = (
    ('].map(l => [l.id, l]));', '].map(l => [l.id, window.StudyTopicConnections.lesson(l)]));'),
    (
        '${esc(l.definition)}</p><h4',
        '${esc(l.definition)}</p>${window.StudyTopicConnections.references(l.id)}<h4',
    ),
    (
        '  if(lessonMap.has(hashLesson)) jump(hashLesson);',
        """  if(lessonMap.has(hashLesson)) jump(hashLesson);
  window.addEventListener('hashchange', () => {
    const anchor = location.hash.slice(1);
    if (anchor.startsWith('lesson-')) jump(anchor.slice('lesson-'.length));
    else if (chapters.some(chapter => chapter.id === anchor)) renderChapter(anchor, true);
  });""",
    ),
)
SCRIPT_HOOKS = {
    ('history', 'app.js'): (*LESSON_HOOKS, (
        "    'hu1-2': {name:'chronology', title:'公元纪年与世纪换算'},\n", '',
    )),
    ('geo', 'app.js'): LESSON_HOOKS,
    ('history-timeline', 'event-app.js'): ((
        '    </nav>\n  </article>',
        "    </nav>\n    ${window.StudyTopicConnections.related('events', ev.id)}\n  </article>",
    ),),
    ('history-timeline', 'era-app.js'): (
        (
            '    </nav>\n    ${bands.length',
            "    </nav>\n    ${window.StudyTopicConnections.related('eras', era.id)}\n    ${bands.length",
        ),
    ),
    ('geo-map', 'map-ui.js'): ((
        '      openCard(id);',
        "      openCard(id);\n      card.insertAdjacentHTML('beforeend', window.StudyTopicConnections.related('places', id));",
    ),),
    ('geo-map', 'province-app.js'): ((
        '      window.GMMedia.preview(p.id) +',
        "      window.StudyTopicConnections.related('places', p.id) +\n      window.GMMedia.preview(p.id) +",
    ),),
}
CALENDAR_SUMMARY = """<p class="study-calendar-summary">
          <a href="{% static 'study_topics/history/assets/audio/chronology.txt' %}" target="_blank" rel="noopener noreferrer">知识摘要：公元纪年与世纪换算 ↗</a>
        </p>"""


def replace_once(source, original, replacement):
    if source.count(original) != 1:
        raise ValueError(f'找不到唯一的专题接入位置：{original}')
    return source.replace(original, replacement, 1)


def rewrite_page_links(content, routes):
    for href, route in routes.items():
        target = "{% url '" + route + "' %}"
        content = re.sub(r'href="' + re.escape(href) + r'(?=["?#])', 'href="' + target, content)
    return content


def atlas_topic_links(page, attrs, content):
    """发布地址拆分后，源页面仍能用相对路径离线互访。"""
    routes = ATLAS_TOPIC_ROUTES.copy()
    if page in (*LIFE_MAP_PAGES, 'province-culture', *ATLAS_GUIDES, 'china-3d', 'world-3d'):
        routes.update({f'{name}.html': f'geography-atlas-{name}' for name in ('china', 'world', 'province', 'gallery', 'routes')})
    if page in (*LIFE_MAP_PAGES, 'province-culture', 'china-landscapes', 'china-3d', 'world-3d'):
        attrs += ''' data-atlas-base="{% url 'geography-atlas' %}"'''
    if page in ('china', 'province'):
        attrs += ''' data-culture-url="{% url 'geography-province-culture' %}"'''
    if page == 'province':
        attrs += ''' data-terrain-url="{% url 'geography-china-terrain' %}"'''
    if page == 'voyages':
        attrs += ''' data-globe-url="{% url 'geography-globe' %}"'''
    if page == 'world-3d':
        attrs += ''' data-life-base="{% url 'geography-life-maps' %}" data-time-story-url="{% url 'time-story' %}#time-zones"'''
        routes.update({
            '../climate/types.html': 'geography-climate-types',
            '../climate/china.html': 'geography-climate-china',
            '../climate/weather.html': 'geography-climate-weather',
            '../earth/plates.html': 'geography-earth-plates',
            '../map-skills/scale.html': 'geography-map-skills-scale',
            '../map-skills/direction.html': 'geography-map-skills-direction',
        })
    content = rewrite_page_links(content, routes)
    if page in ('life-maps', 'china-landscapes'):
        content = re.sub(r'src="(assets/[^"]+\.jpg)"', r'''src="{% static 'study_topics/geo-map/\1' %}"''', content)
    return attrs, content


def template(source, topic, page, theme, index_route):
    title = re.search(r'<title>(.*?)</title>', source).group(1)
    if '乐学堂' not in title:
        title += ' · 乐学堂'
    [(attrs, content)] = MAIN.findall(source)
    if topic == 'geo-map':
        attrs, content = atlas_topic_links(page, attrs, content)
    if topic in ('climate', 'earth', 'map-skills'):
        content = rewrite_page_links(content, {'../geo-map/' + href: route for href, route in ATLAS_3D_ROUTES.items()})
    if (topic, page) == ('earth', 'plates') or (topic == 'map-skills' and page in ('scale', 'contours', 'profile')):
        content = rewrite_page_links(content, {'../geo-map/china.html': 'geography-atlas-china', '../geo/index.html': 'geography-study'})
    if topic == 'ocean' and page in ('currents', 'tides'):
        content = rewrite_page_links(content, {'../geo-map/world.html': 'geography-atlas-world'})
    if topic == 'climate' and page in ('weather', 'china'):
        content = rewrite_page_links(content, {'../geo-map/china.html': 'geography-atlas-china'})
    if (topic, page) == ('ocean', 'life'):
        content = content.replace('../geo-map/world-animals.html', "{% url 'geography-life-maps-world-animals' %}")
    if topic == 'geo':
        title = title.replace('地理知识精讲', '地理小课堂')
        content = replace_once(content, '>地理知识精讲</h1>', '>地理小课堂</h1>')
    if (topic, page) == ('history-timeline', 'dynasties'):
        anchor = '<div class="cal-quiz" id="cal-quiz" aria-label="练一练"></div>'
        content = replace_once(content, anchor, CALENDAR_SUMMARY + '\n        ' + anchor)
    if (topic, page) == ('history-timeline', 'territory'):
        content = rewrite_page_links(content, {'territory.html': 'history-timeline-territory',
                                               '../history/index.html': 'history-study'})
    if topic == 'history-timeline' and page in ('timeline', 'era', 'event'):
        content = rewrite_page_links(content, {'../history/index.html': 'history-study'})
    if topic == 'geo-map' and page in ('china', 'world'):
        anchor = '<p class="gm-layer-hint" id="gm-layer-hint"></p>'
        link = """<a class="study-map-tool" href="{% url 'geography-study' %}#lesson-gu2-3">地图三要素与比例尺 →</a>"""
        content = replace_once(content, anchor, anchor + '\n        ' + link)
    if topic == 'geo-map' and page == 'world-3d':
        content = content.replace('../history-timeline/event.html', "{% url 'history-timeline-event' %}")
        content = content.replace('../astro.html', "{% url 'astronomy-explore' %}")
        attrs = attrs.replace('../history-timeline/event.html', "{% url 'history-timeline-event' %}")
    if topic == 'geo-map' and page == 'voyages':
        attrs = attrs.replace('../history-timeline/event.html', "{% url 'history-timeline-event' %}")
    assets = []
    for path in HEAD_ASSET.findall(source.split('</head>', 1)[0]):
        if path == 'platform-theme.css':
            continue
        asset_path = 'sci/' + Path(path).name if topic == 'geo' and path.startswith('../sci-process') else topic + '/' + path
        if topic == 'history-timeline' and path in ('../history/media.js', '../history/knowledge-dynasties.js'):
            asset_path = 'history/' + Path(path).name
        if topic == 'ocean' and path in ('../geo-map/world-geo.js', '../earth/earth-motion.js'):
            asset_path = path.removeprefix('../')
        if (topic, page) == ('earth', 'index') and path in (
            '../geo-map/assets/vendor/three-map.js', '../geo-map/world-3d-geometry.js',
        ):
            asset_path = path.removeprefix('../')
        if topic == 'climate' and path == '../geo-map/china-geo.js':
            asset_path = 'geo-map/china-geo.js'
        shared_experiment = path in ('../map-skills/experiment.css', '../map-skills/experiment.js')
        if shared_experiment:
            asset_path = path.removeprefix('../')
        asset_url = "{% static 'study_topics/" + asset_path + "' %}"
        if topic in ('geo', 'history') and path == 'lab.js':
            asset_url += '?v=20261114b9' if topic == 'geo' else '?v=20261114b7'
        if topic == 'geo' and (path.startswith('../sci-process') or path in ('earth-data.js', 'earth.js')):
            asset_url += '?v=20261114b9'
        if ((topic == 'geo-map' and path.endswith(('.css', '.js')))
                or (topic in ('geo', 'history') and path in ('app.js', 'styles.css'))):
            asset_url += '?v=' + sha256(resource_content(SOURCE / topic / path, topic, theme)).hexdigest()[:12]
        if shared_experiment or (topic in ('earth', 'ocean', 'climate', 'map-skills') and path.endswith(('.css', '.js'))):
            asset_url += '?v=' + sha256(resource_content(SOURCE / topic / path, topic, theme)).hexdigest()[:12]
        if topic == 'history-timeline' and (path in HISTORY_VERSIONED_ASSETS or (
            path.startswith(('silk-road', 'silk-city', 'territory')) and path.endswith(('.css', '.js'))
        )):
            asset_url += '?v=' + sha256(resource_content(SOURCE / topic / path, topic, theme)).hexdigest()[:12]
        if topic == 'history-timeline' and page in ('era', 'event') and path in ('era.css', 'reading-layout.js', 'era-app.js', 'event-app.js'):
            asset_url += '?v=' + sha256(resource_content(SOURCE / topic / path, topic, theme)).hexdigest()[:12]
        if path.endswith('.css'):
            assets.append(f'<link rel="stylesheet" href="{asset_url}">')
        else:
            assets.append(f'<script src="{asset_url}" defer></script>')

    if theme:
        attrs = attrs.replace(' id="main"', '').replace(' tabindex="-1"', '')
        footer = re.search(r'<footer\b([^>]*)>(.*?)</footer>', source, re.DOTALL)
        local_nav = f'<div{footer[1]}>{footer[2]}</div>' if footer else ''
        content = f'<div class="{theme}">\n<div{attrs}>{content}</div>\n{local_nav}\n</div>'
        content = content.replace('href="index.html"', 'href="{% url \'' + index_route + '\' %}"')

    return '\n'.join([
        '{% extends "study_topics/page.html" %}',
        '{% load static %}',
        '{# 由 scripts/build_study_topics.py 生成。 #}',
        '{% block title %}' + title + '{% endblock %}',
        '{% block study_assets %}',
        *assets,
        '{% endblock %}',
        '{% block study_content %}',
        re.sub(r'[ \t]+$', '', content.strip('\n'), flags=re.MULTILINE),
        '{% endblock %}',
        '',
    ])


def scope_styles(source, theme):
    if theme in ('study-earth', 'study-ocean', 'study-climate', 'study-map-skills'):
        return source
    if theme == 'study-atlas':
        return source[source.index('.gm-topic {'):]
    tokens = re.search(r':root \{(.*?)\}', source, re.DOTALL).group(1)
    styles = source[source.index('.tl-shell {'):]
    return f'.{theme} {{{tokens}}}\n\n' + styles.replace('  html { scroll-behavior: auto; }\n', '')


def resolve_media_from_script(source, item):
    original = f'esc({item}.src)'
    if original not in source:
        raise ValueError(f'找不到待转换的素材路径：{original}')
    return source.replace(
        "  'use strict';",
        "  'use strict';\n  const mediaBase = new URL('.', document.currentScript.src);",
        1,
    ).replace(original, f'esc(new URL({item}.src, mediaBase).href)')


def course_app(source, topic):
    global_name = COURSE_GLOBALS.get(topic, topic.upper())
    source = replace_once(source, "'use strict';", f"""'use strict';

{global_name}.units.forEach(unit => {{
  unit.points = unit.points.map(window.StudyTopicConnections.lesson);
}});""")
    source = replace_once(source, "  parts.push('</article>');", """  parts.push(window.StudyTopicConnections.references(p.id, '接着学'));
  parts.push('</article>');""")
    source = replace_once(source, "    else if (act === 'home') { e.preventDefault(); window.location.href = 'index.html'; }\n", '')
    if topic == 'astro':
        return replace_once(source, '  if (pp) {', '  if (pp && p.showPhoto !== false) {')
    if topic == 'lit':
        source = replace_once(source, "'use strict';", "'use strict';\nconst courseAssets = new URL('.', document.currentScript.src);")
        for field in ('p.img', 'u.hero'):
            source = replace_once(source, f'esc({field})', f'esc(new URL({field}, courseAssets).href)')
    return source


def evolution_chars_module(data_source):
    """从汉字演变馆数据里取全部选字，生成 hanzi 应用反链用的字集模块。"""
    chars = re.findall(r"char: '(.)',", data_source)
    if len(chars) != 100 or len(set(chars)) != 100:
        raise ValueError(f'汉字演变馆应有 100 个不重复选字，当前 {len(chars)}。')
    return (
        '# 由 scripts/build_study_topics.py 生成，请勿手改。'
        '来源：content_sources/hanzi-evo-data.js。\n'
        'CHARS = frozenset(' + repr(''.join(chars)) + ')\n'
    )


def course_outputs():
    for topic in COURSES:
        dest = STATIC / topic
        data = (SOURCE / f'{topic}-data.js').read_text(encoding='utf-8')
        yield dest / f'{topic}-data.js', data.encode('utf-8')
        source = (SOURCE / f'{topic}-app.js').read_text(encoding='utf-8')
        yield dest / f'{topic}-app.js', course_app(source, topic).encode('utf-8')
        figures = f'{topic}-figures.js'
        yield dest / figures, (SOURCE / figures).read_bytes()
        styles = (SOURCE / f'{topic}.css').read_text(encoding='utf-8')
        styles = styles.replace('  body { background:', '  .study-course .study-page { background:')
        yield dest / f'{topic}.css', styles.encode('utf-8')
        for path in sorted(set(COURSE_IMAGE.findall(data))):
            yield dest / path, (SOURCE / path).read_bytes()
        if topic == 'hanzi-evo':
            yield EVOLUTION_CHARS, evolution_chars_module(data).encode('utf-8')
            yield dest / 'hanzi-evo-player.js', (SOURCE / 'hanzi-evo-player.js').read_bytes()
        if topic == 'sci':
            for filename in (
                'sci-demo-data.js', 'sci-demo-motion.js', 'sci-process-data.js', 'sci-process.js', 'sci-process.css',
                'sci-experiments-data.js', 'sci-experiments.js', 'sci-family-data.js', 'sci-family.js', 'sci-family.css',
                'sci-scenes.js', 'sci-listen.js', 'sci-listen.css',
                'sci-optics-data.js', 'sci-optics.js', 'sci-optics.css',
                'sci-design-data.js', 'sci-design.js', 'sci-design.css',
                'sci-field-data.js', 'sci-field.js', 'sci-field.css',
            ):
                yield dest / filename, (SOURCE / filename).read_bytes()
        if topic == 'matter':
            for filename in (
                'matter-family-data.js', 'matter-family.js', 'matter-family.css', 'matter-bench.js', 'matter-figures.css',
                'matter-phase-data.js', 'matter-phase.js', 'matter-phase.css',
                'matter-elements-data.js', 'matter-elements.js', 'matter-elements.css',
                'matter-mix-data.js', 'matter-mix.js', 'matter-mix.css',
            ):
                yield dest / filename, (SOURCE / filename).read_bytes()
        if topic == 'probability':
            for filename in ('probability-labs-data.js', 'probability-labs.js'):
                yield dest / filename, (SOURCE / filename).read_bytes()
        if topic == 'computing':
            for filename in ('computing-labs-data.js', 'computing-labs.js'):
                yield dest / filename, (SOURCE / filename).read_bytes()
        if topic == 'food':
            for filename in ('food-labs-data.js', 'food-labs.js'):
                yield dest / filename, (SOURCE / filename).read_bytes()
        if topic == 'microbes':
            for filename in (
                'microbe-scale-data.js', 'microbe-scale.js',
                'microbe-optics-data.js', 'microbe-optics.js', 'microbe-optics.css',
                'microbe-defense-data.js', 'microbe-defense.js', 'microbe-defense.css',
                'microbe-habits-data.js', 'microbe-habits.js', 'microbe-habits.css',
                'microbe-atlas-data.js', 'microbe-art.js', 'microbe-food.js', 'microbe-family.js', 'microbe-family.css',
            ):
                yield dest / filename, (SOURCE / filename).read_bytes()
        if topic == 'astro':
            for filename in ('astro-discovery-data.js', 'astro-discovery.js', 'astro-media-data.js', 'astro-media.js', 'astro-observation-data.js', 'astro-observation.js', 'astro-lab-data.js', 'astro-lab.js', 'astro-moon-calendar.js', 'astro-portal.js', 'astro-portal.css', 'astro-field.css', 'astro-constellations.js', 'astro-sky.js', 'astro-telescope.js', 'vendor/d3-celestial/LICENSE.txt'):
                yield dest / filename, (SOURCE / filename).read_bytes()
            for filename in ('astronomy.browser.min.js', 'LICENSE.txt'):
                yield dest / 'vendor' / 'astronomy-engine' / filename, (SOURCE / 'vendor' / 'astronomy-engine' / filename).read_bytes()
            photos = (SOURCE / 'astro-photos.js').read_text(encoding='utf-8')
            photos = replace_once(photos, "'images/astro/'", "new URL('images/astro/', document.currentScript.src).href")
            yield dest / 'astro-photos.js', photos.encode('utf-8')
            for path in sorted((SOURCE / 'images' / 'astro').glob('*')):
                if path.suffix not in ('.jpg', '.webm'):
                    continue
                yield dest / path.relative_to(SOURCE), path.read_bytes()


def validate_geometry_lab(data):
    """在生成前核对图形坐标、稳定 ID 和能实际完成的挑战目标。"""
    def require(condition, message):
        if not condition:
            raise ValueError('图形运动实验室数据有误：' + message)

    def text(value):
        return isinstance(value, str) and bool(value.strip()) and not any(
            char in value for char in '"\r\n')

    require(isinstance(data, dict) and set(data) == {'shapes', 'modes'}, '缺少图形或实验。')
    shapes = data['shapes']
    require(isinstance(shapes, list) and bool(shapes), '图形为空。')
    ids = set()
    for shape in shapes:
        require(isinstance(shape, dict) and set(shape) == {'id', 'label', 'points'}, '图形字段。')
        sid = shape['id']
        require(isinstance(sid, str) and re.fullmatch(r'[a-z][a-z-]*', sid) and sid not in ids, '图形 ID。')
        ids.add(sid)
        require(text(shape['label']), '图形名称。')
        points = shape['points']
        require(isinstance(points, list) and len(points) >= 3, '图形顶点不足。')
        for point in points:
            require(isinstance(point, list) and len(point) == 2
                    and all(type(n) is int and -60 <= n <= 60 and n % 30 == 0 for n in point),
                    '顶点需在中心两格内，并落在格点上。')
        require([60, 0] in points and len(set(map(tuple, points))) == len(points), '标记点或重复顶点。')
        area = sum(x * ny - nx * y for (x, y), (nx, ny) in zip(points, points[1:] + points[:1]))
        require(area != 0, '图形面积为零。')
    modes = data['modes']
    require(isinstance(modes, dict) and tuple(modes) == ('translation', 'rotation', 'reflection'), '实验顺序。')
    text_fields = {'label', 'action', 'instruction', 'observation', 'example'}
    challenge_ids = set()
    for name, mode in modes.items():
        require(isinstance(mode, dict) and set(mode) == text_fields | {'challenges'}, '实验字段。')
        require(all(text(mode[field]) for field in text_fields), '实验文案。')
        challenges = mode['challenges']
        require(isinstance(challenges, list) and bool(challenges), '缺少挑战。')
        for challenge in challenges:
            require(isinstance(challenge, dict) and set(challenge) == {'id', 'task', 'target', 'success', 'hint'}, '挑战字段。')
            cid = challenge['id']
            require(isinstance(cid, str) and re.fullmatch(r'[a-z][a-z0-9-]*', cid)
                    and cid not in challenge_ids, '挑战 ID。')
            challenge_ids.add(cid)
            require(all(text(challenge[field]) for field in ('task', 'success', 'hint')), '挑战文案。')
            target = challenge['target']
            if name == 'translation':
                require(isinstance(target, list) and len(target) == 2
                        and all(type(n) is int for n in target)
                        and -2 <= target[0] <= 12 and -2 <= target[1] <= 4
                        and target != [0, 0], '平移目标超出方格纸。')
            elif name == 'rotation':
                require(type(target) is int and 0 < abs(target) <= 360 and target % 15 == 0, '旋转目标。')
            else:
                require(target in ('vertical', 'horizontal'), '折痕方向。')


def geometry_lab_data():
    content = (SOURCE / 'geometry-lab.json').read_bytes()
    validate_geometry_lab(json.loads(content))
    return content


def outputs():
    # 保存可直接离线打开的合并脚本；沿用本命令，不增加前端构建步骤。
    pack = SOURCE / 'geo-map' / 'world-3d-pack.js'
    yield pack, world_pack()
    for topic, (theme, index_route, pages) in TOPICS.items():
        source_dir = SOURCE / topic
        for name in pages:
            path = source_dir / f'{name}.html'
            content = template(path.read_text(encoding='utf-8'), topic, name, theme, index_route)
            yield TEMPLATES / topic / path.name, content.encode('utf-8')

        resources = sorted([
            *source_dir.glob('*.js'), *source_dir.glob('*.css'), *source_dir.glob('*-SOURCES.md'),
            *(
                path for path in (source_dir / 'assets').rglob('*')
                if path.is_file() and not path.name.startswith('.')
                and path.name != 'favicon.svg' and path.parent.name != 'icons'
            ),
        ])
        if topic == 'geo-map' and pack not in resources:
            resources.append(pack)
        for path in resources:
            if path.name == 'platform-theme.css':
                continue
            yield STATIC / topic / path.relative_to(source_dir), resource_content(path, topic, theme)
    yield from course_outputs()
    yield PROJECT / 'mathbook' / 'data' / 'geometry-lab.json', geometry_lab_data()


def resource_content(path, topic, theme):
    """指纹与发布资源共用转换，避免把源样式的哈希误当成最终文件哈希。"""
    if topic == 'geo-map' and path.name == 'world-3d-pack.js':
        return world_pack()
    content = path.read_bytes()
    if path.name == 'styles.css' and theme:
        content = scope_styles(content.decode('utf-8'), theme).encode('utf-8')
    media_item = MEDIA_RENDERERS.get((topic, path.name))
    if media_item:
        content = resolve_media_from_script(content.decode('utf-8'), media_item).encode('utf-8')
    hooks = SCRIPT_HOOKS.get((topic, path.name))
    if hooks:
        script = content.decode('utf-8')
        for original, replacement in hooks:
            script = replace_once(script, original, replacement)
        content = script.encode('utf-8')
    return content


def world_pack():
    directory = SOURCE / 'geo-map'
    manifest = json.loads((directory / 'world-3d-pack.json').read_text())
    if len(set(manifest)) != len(manifest) or manifest[-1] != 'world-3d.js':
        raise ValueError('地球仪合并顺序无效')
    chunks = [b'/* Generated by scripts/build_study_topics.py; edit the source files. */\n']
    for name in manifest:
        if not re.fullmatch(r'[a-z0-9-]+\.js', name) or name == 'world-3d-pack.js':
            raise ValueError('地球仪合并文件名无效')
        chunks.append(('\n;/* ' + name + ' */\n').encode())
        chunks.append(resource_content(directory / name, 'geo-map', 'study-atlas'))
        chunks.append(b'\n')
    return b''.join(chunks).rstrip(b'\n') + b'\n'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true', help='只核对生成文件是否与来源一致')
    args = parser.parse_args()
    changes = 0
    files = list(outputs())
    for path, content in files:
        if path.is_file() and path.read_bytes() == content:
            continue
        changes += 1
        if args.check:
            print(f'需要同步：{path.relative_to(PROJECT)}')
        else:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(content)
    if args.check and changes:
        raise SystemExit(1)
    print(f'专题共 {len(files)} 个文件，需同步 {changes} 个。')


if __name__ == '__main__':
    main()
