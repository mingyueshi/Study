"""平面图形按角度构造。所有弧线、标注、拼角和答案共用顶点坐标。"""

from math import acos, atan2, cos, degrees, dist, hypot, radians, sin, tan

from .content import require


def direction(angle):
    return cos(radians(angle)), sin(radians(angle))


def along(point, angle, length):
    x, y = direction(angle)
    return point[0] + length * x, point[1] + length * y


def cross(a, b):
    return a[0] * b[1] - a[1] * b[0]


def intersection(point, bearing, other, second_bearing):
    u, v = direction(bearing), direction(second_bearing)
    offset = other[0] - point[0], other[1] - point[1]
    det = cross(u, v)
    require(abs(det) > 1e-8, '两射线不能平行')
    t, s = cross(offset, v) / det, cross(offset, u) / det
    require(min(t, s) > 0, '交点须位于两条射线上')
    return along(point, bearing, t)


def construct(spec):
    kind = spec['kind']
    dims = spec.get('angles', [])
    require(
        isinstance(dims, list) and all(type(a) is int and 0 < a < 180 for a in dims),
        '构图角须在 0° 与 180° 之间',
    )
    points = {'A': (0, 0), 'B': (1, 0)}
    edges = ['AB', 'BC', 'CA']
    if kind in ('triangle', 'extended', 'split'):
        require(len(dims) == (3 if kind == 'split' else 2) and sum(dims[:2]) < 180, '三角形角度无效')
        a, b = dims[:2]
        points['C'] = intersection(points['A'], a, points['B'], 180 - b)
        if kind == 'extended':
            points['D'] = (1.44, 0)
            edges.append('BD')
        if kind == 'split':
            d = dims[2]
            require(b < d < 180 - a, '分割点必须在底边内')
            length = points['C'][1] / sin(radians(d))
            points['D'] = (points['C'][0] + length * cos(radians(d)), 0)
            edges.append('CD')
    elif kind == 'cross':
        require(len(dims) == 3, '交叉图需要中心角和两翼各一个角')
        x, a, c = dims
        require(x + max(a, c) < 180, '两翼角度无效')
        # X 在原点，A 与 D、B 与 C 各在一条直线上。
        points = {'X': (0, 0), 'A': along((0, 0), 180 - x / 2, 1), 'C': along((0, 0), x / 2, 1)}
        points['B'] = along(points['X'], 180 + x / 2, sin(radians(a)) / sin(radians(180 - a - x)))
        points['D'] = along(points['X'], -x / 2, sin(radians(c)) / sin(radians(180 - c - x)))
        edges = ['AB', 'AD', 'BC', 'CD']
    elif kind == 'parallelogram':
        require(len(dims) == 2 and sum(dims) < 180, '底边与对角线所夹的两个角无效')
        x = intersection(points['A'], dims[0], points['B'], 180 - dims[1])
        points.update(C=(2 * x[0], 2 * x[1]), D=(2 * x[0] - 1, 2 * x[1]), X=x)
        edges = ['AB', 'BC', 'CD', 'DA']
    elif kind == 'pentagon':
        require(len(dims) == 2 and min(dims) > 90, '五边形尖端两侧应为钝角')
        b, d = dims
        points.update(E=(0, 0.8), D=(1, 0.8))
        points['C'] = intersection(points['B'], 180 - b, points['D'], d - 180)
        edges = ['AB', 'BC', 'CD', 'DE', 'EA']
    elif kind == 'quad':
        require(len(dims) == 3 and 0 < 360 - sum(dims) < 180, '四边形角度无效')
        a, b, d = dims
        height = 0.62
        if 'diagonal_angle' in spec:
            angle = spec['diagonal_angle']
            require(dims == [90, 90, 90] and type(angle) is int and 0 < angle < 90, '对角线倾角用于矩形')
            height = tan(radians(angle))
        points['D'] = along(points['A'], a, height)
        points['C'] = intersection(points['B'], 180 - b, points['D'], a + 180 + d)
        edges = ['AB', 'BC', 'CD', 'DA']
        if spec.get('extended'):
            points['E'] = (1.42, 0)
            edges.append('BE')
    elif kind == 'fan':
        n = spec.get('sides')
        require(type(n) is int and 3 <= n <= 8 and not dims, '分割图支持三到八边形')
        points = {chr(65 + i): direction(150 + 360 * i / n) for i in range(n)}
        names = list(points)
        edges = [v + names[(i + 1) % n] for i, v in enumerate(names)]
    else:
        raise ValueError(f'未知构图方式 {kind}')
    return points, edges


def measure(points, code):
    require(len(code) == len(set(code)) == 3 and set(code) <= points.keys(), f'角名无效 {code}')
    p, o, q = (points[k] for k in code)
    u, v = (p[0] - o[0], p[1] - o[1]), (q[0] - o[0], q[1] - o[1])
    cosine = (u[0] * v[0] + u[1] * v[1]) / (hypot(*u) * hypot(*v))
    return degrees(acos(max(-1, min(1, cosine))))


def fit(points, width, height, margin, y_offset=0):
    xs, ys = zip(*points.values())
    scale = min((width - 2 * margin) / (max(xs) - min(xs)), (height - 2 * margin) / (max(ys) - min(ys)))
    centre = (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2
    return {
        k: ((x - centre[0]) * scale + width / 2, (centre[1] - y) * scale + height / 2 + y_offset)
        for k, (x, y) in points.items()
    }


def xy(pair):
    return f'{pair[0]:.2f},{pair[1]:.2f}'


def sector(points, code, radius):
    p, o, q = (points[k] for k in code)
    start = degrees(atan2(p[1] - o[1], p[0] - o[0]))
    end = degrees(atan2(q[1] - o[1], q[0] - o[0]))
    sweep = (end - start) % 360
    if sweep > 180:
        start, sweep = end, 360 - sweep
    a, b = along(o, start, radius), along(o, start + sweep, radius)
    path = f'M{xy(o)} L{xy(a)} A{radius:.2f},{radius:.2f} 0 0 1 {xy(b)} Z'
    return path, start, sweep


def geometry(spec, target=None, reveals=()):
    points, edges = construct(spec)
    fitted = fit(points, 480, 275, 40)
    kind = spec['kind']
    names = list(points)
    polygon = (
        'ABC'
        if kind in ('triangle', 'extended', 'split')
        else 'ABCD'
        if kind in ('quad', 'parallelogram')
        else 'ABCDE'
        if kind == 'pentagon'
        else ''.join(names)
    )
    faces = []
    auxiliary = []
    if kind == 'cross':
        faces = ['ABX', 'CDX']
    elif kind == 'fan':
        faces = ['A' + names[i] + names[i + 1] for i in range(1, len(names) - 1)]
        auxiliary = ['A' + v for v in names[2:-1]]
    else:
        faces = [polygon]
    if kind == 'parallelogram':
        auxiliary.extend(['AC', 'BD'])
    if kind == 'quad' and spec.get('diagonal'):
        auxiliary.append('AC')
    lines = [
        {'name': e, 'path': 'M' + xy(fitted[e[0]]) + ' L' + xy(fitted[e[1]]), 'aux': e in auxiliary}
        for e in edges + auxiliary
    ]
    # Place letters outside the outline, away from interior angle labels.
    centre_names = list(faces[0]) if kind not in ('cross', 'fan') else names
    cx = sum(fitted[k][0] for k in centre_names) / len(centre_names)
    cy = sum(fitted[k][1] for k in centre_names) / len(centre_names)
    vertices = []
    for k, (x, y) in fitted.items():
        angle = degrees(atan2(y - cy, x - cx))
        if k == 'D' and kind == 'split':
            angle = 90
        if k == 'X':
            angle = -90
        tx, ty = along((x, y), angle, 19)
        vertices.append(dict(name=k, x=x, y=y, tx=tx, ty=ty))
    if spec.get('parallel'):
        cx, cy = fitted['C']
        fitted.update(L=(cx - 94, cy), R=(cx + 94, cy))
        lines.append({'name': 'LR', 'path': 'M' + xy(fitted['L']) + ' L' + xy(fitted['R']), 'aux': True})
    marks = []
    occupied = [(v['tx'], v['ty'], 9) for v in vertices]
    known = spec.get('given', [])
    require(isinstance(known, list) and len(set(known)) == len(known), '已知角不可重复')
    codes = list(dict.fromkeys([*known, *([target] if target else []), *(code for code in reveals if code)]))
    if spec.get('parallel'):
        codes += ['LCA', 'BCR']
    for i, code in enumerate(codes):
        actual = measure(fitted, code)
        require(
            abs(round(actual) - actual) < 1e-6 and 0 < round(actual) < 180, '所标角需与图形吻合并为整数度'
        )
        deg = round(actual)
        o = fitted[code[1]]
        near = min(dist(o, fitted[code[0]]), dist(o, fitted[code[2]]))
        radius = min(22, near * 0.19)
        compound = kind == 'split' and code in ('ACB', 'BCA')
        if compound:
            radius = min(near * 0.34, 49)
        path, start, sweep = sector(fitted, code, radius)
        right = deg == 90 and code in known
        if right:
            length = radius * 0.78
            a, b = along(o, start, length), along(o, start + sweep, length)
            corner = (a[0] + b[0] - o[0], a[1] + b[1] - o[1])
            path = f'M{xy(a)} L{xy(corner)} L{xy(b)}'
        label_distance = min(near * 0.48, max(radius + 15, 14 / sin(radians(sweep / 2))))
        tx, ty = along(o, start + sweep / 2, label_distance)
        if not right:
            # Keep nested angles and vertex letters legible at phone size as well.
            half_width = 6 * len(str(deg)) + 6
            for extra in range(0, 73, 6):
                candidate_x, candidate_y = along(o, start + sweep / 2, label_distance + extra)
                if not (half_width < candidate_x < 480 - half_width and 11 < candidate_y < 264):
                    continue
                if all(
                    abs(candidate_x - x) >= half_width + w or abs(candidate_y - y) >= 23
                    for x, y, w in occupied
                ):
                    tx, ty = candidate_x, candidate_y
                    break
            occupied.append((tx, ty, half_width))
        is_given = code in known or code in ('LCA', 'BCR')
        tone = (
            {'BAC': 1, 'LCA': 1, 'ABC': 2, 'BCR': 2, 'ACB': 3}.get(code, 1)
            if spec.get('parallel')
            else i % 3 + 1
        )
        marks.append(
            dict(
                compound=compound,
                tone=tone,
                code=code,
                value=deg,
                path=path,
                tx=tx,
                ty=ty,
                right=right,
                known=is_given,
                target=code == target,
                after=(reveals.index(code) + 1 if code in reveals else 0),
            )
        )
    ticks = []
    equal = spec.get('equal', [])
    if equal:
        require(
            len(equal) in (2, 3) and all(len(e) == 2 and set(e) <= points.keys() for e in equal),
            '等边标记无效',
        )
        lengths = [dist(points[e[0]], points[e[1]]) for e in equal]
        require(all(abs(lengths[0] - length) < 1e-6 for length in lengths), '等长标记须与实际边长一致')
        for edge in equal:
            a, b = (fitted[k] for k in edge)
            mid = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
            normal = degrees(atan2(b[1] - a[1], b[0] - a[0])) + 90
            ticks.append('M' + xy(along(mid, normal, 5)) + ' L' + xy(along(mid, normal, -5)))
    description = '、'.join(f'∠{m["code"]} 为 {m["value"]}°' for m in marks if m['known'])
    if equal:
        description += '。等长边 ' + '、'.join(equal)
    if target:
        description += f'。问号在 ∠{target}'
    return dict(
        description=description,
        vertices=vertices,
        lines=lines,
        marks=marks,
        ticks=ticks,
        faces=[' '.join(xy(fitted[k]) for k in face) for face in faces],
        kind=kind,
    )


def pieces_model(a, b):
    original, _ = construct({'kind': 'triangle', 'angles': [a, b]})
    pts = fit(original, 480, 200, 30)
    parts = []
    next_ray = -180
    for code in ('BAC', 'ABC', 'ACB'):
        o = pts[code[1]]
        path, start, sweep = sector(pts, code, 49)
        rotation = (next_ray - start + 180) % 360 - 180
        label = along(o, start + sweep / 2, 32)
        parts.append(
            dict(
                letter=code[1],
                value=round(sweep),
                path=path,
                x=o[0],
                y=o[1],
                tx=label[0],
                ty=label[1],
                dx=240 - o[0],
                dy=243 - o[1],
                rotation=rotation,
            )
        )
        next_ray += sweep
    return {'outline': ' '.join(xy(p) for p in pts.values()), 'parts': parts}
