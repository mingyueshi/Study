"""复合词工坊原创插画。画布为 320 × 240，各个词的图形在本文件中维护。

运行 python scripts/build_word_compound_art.py 更新静态 SVG，附加 --check 只核对。
"""
import argparse
from math import cos, sin
from pathlib import Path
from xml.etree import ElementTree

OUT = Path(__file__).resolve().parents[1] / "static/words/compounds"

INK, WHITE, MILK, SUN, ORANGE = "#254353", "#fffefd", "#fff5ce", "#ffcc45", "#ff9740"
RED, PINK, CLAY, BROWN, WOOD = "#f46258", "#ff9fb0", "#bd6144", "#804436", "#efaf62"
TEAL, GREEN, LIME, JADE, MINT = "#177769", "#54b676", "#a2d962", "#3cc6ad", "#bef4d5"
SKY, AQUA, BLUE, COBALT, NAVY = "#bae5f6", "#64d5e5", "#559bdd", "#3f6db6", "#37436d"
LILAC, PURPLE, METAL, ICE = "#c5baff", "#8861b7", "#8ba4b5", "#e2f6ff"
DARK = "#203443"
ART = {}


# p 手绘轮廓，l 线，r 圆角矩形，e 椭圆，c 圆。省略描边传 0。
def shape(tag, coords, fill, pen, width):
    stroke = f' stroke="{pen}" stroke-width="{width}"' if pen else ''
    return f'<{tag} {coords} fill="{fill or "none"}"{stroke}/>'


def p(d, fill, pen=INK, width=4):
    return shape('path', f'd="{d}"', fill, pen, width)


def l(d, pen=INK, width=4):
    return p(d, None, pen, width)


def r(x, y, w, h, color, radius=5, pen=INK, width=4):
    return shape('rect', f'x="{x}" y="{y}" width="{w}" height="{h}" rx="{radius}"', color, pen, width)


def e(x, y, rx, ry, color, pen=INK, width=4):
    return shape('ellipse', f'cx="{x}" cy="{y}" rx="{rx}" ry="{ry}"', color, pen, width)


def c(x, y, radius, color, pen=INK, width=4):
    return shape('circle', f'cx="{x}" cy="{y}" r="{radius}"', color, pen, width)


def group(transform, *pieces):
    return f'<g transform="{transform}">' + ''.join(pieces) + '</g>'


def at(x, y, piece, scale=1, angle=0):
    return group(f'translate({x} {y}) rotate({angle}) scale({scale})', piece)


def fade(opacity, *pieces):
    return f'<g opacity="{opacity}">' + ''.join(pieces) + '</g>'


def ring(n, x, y, piece, offset=0):
    return ''.join(at(x, y, piece, angle=round(i*360/n + offset, 2)) for i in range(n))


def pair(piece, axis=160):
    return piece + group(f'translate({axis*2} 0) scale(-1 1)', piece)


def star(x, y, size=10, color=WHITE):
    return at(x, y, p("M0 -14Q1 -2 10 0Q1 2 0 14Q-1 2 -10 0Q-1 -2 0 -14", color, 0), size/10)


def stars():
    return ''.join(star(x, y, s, col) for x, y, s, col in [
        (45, 75, 6, WHITE), (91, 34, 8, MILK), (282, 61, 7, WHITE),
        (23, 29, 3, SKY), (215, 69, 3, MILK), (253, 19, 4, WHITE), (132, 95, 4, SKY),
        (68, 106, 4, WHITE), (290, 112, 4, WHITE), (190, 25, 3, WHITE)])


def cloud(x, y, scale=1, color=WHITE, pen=0):
    return at(x, y, p('M-38 6C-57 5 -50 -17 -33 -16C-34 -39 -1 -47 8 -22'
                      'C22 -30 35 -22 35 -12C56 -11 58 5 43 6Z', color, pen), scale)


def sun(x, y, radius):
    return at(x, y, ring(12, 0, 0, l('M0 -43V-55', ORANGE, 5)) + c(0, 0, 32, SUN, ORANGE), round(radius/32, 2))


def meadow():
    return (p('M0 179Q56 146 144 181Q232 144 320 174V240H0Z', GREEN, 0)
            + p('M0 198Q75 172 156 199Q249 171 320 192V240H0Z', LIME, 0)
            + l('M22 206l5 6l4 -13 M287 197l4 -9 M271 222l5 -6', TEAL, 3))


def water(top=160, color=BLUE):
    return at(0, top,
              p('M0 0Q33 -7 57 0T119 0T183 0T245 0T320 0V150H0Z', color, 0)
              + l('M12 20H46M53 20H62M263 28H291M16 58H29M37 58H75M251 64H270M281 64H301', SKY))


def shadow(x=160, y=210, rx=97, ry=10):
    return fade(.14, e(x, y, rx, ry, INK, 0))


def card(name, *pieces, top='#cef0ec', bottom='#fff8d9'):
    """每幅画都能单独作为图片使用，不依赖脚本、字体或远程资源。"""
    if name in ART or not name.isalpha() or not name.islower():
        raise ValueError(name)
    art = '\n'.join(pieces)
    ART[name] = f'''<svg xmlns="http://www.w3.org/2000/svg" width="320" height="240" viewBox="0 0 320 240" stroke-linecap="round" stroke-linejoin="round">
<defs><linearGradient id="sky" x2="0" y2="1"><stop stop-color="{top}"/><stop offset="1" stop-color="{bottom}"/></linearGradient></defs>
<path d="M0 0H320V240H0Z" fill="url(#sky)"/>
{art}
</svg>
'''


def object_card(name, *pieces, base=207, span=88, top='#f0eaff', bottom='#ffefd5'):
    card(name, shadow(160, base, span), *pieces, top=top, bottom=bottom)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true')
    check = parser.parse_args().check
    if not check:
        OUT.mkdir(parents=True, exist_ok=True)
    for name, art in ART.items():
        ElementTree.fromstring(art)
        path = OUT / (name + '.svg')
        if check:
            if not path.is_file() or path.read_text(encoding='utf8') != art:
                raise SystemExit(f'插图需要同步 {path}')
        else:
            path.write_text(art, encoding='utf8')
    if check and set(ART) != {path.stem for path in OUT.glob('*.svg')}:
        raise SystemExit('请检查静态目录中多出的插图')
    print(f'复合词工坊 · {len(ART)} 幅插图')


# 阳光和星空
def sunflower_head():
    seeds = c(0, 0, 40, BROWN) + c(0, 0, 31, CLAY, 0)
    for n, radius, size in [(12, 28, 3.4), (7, 17, 3.5), (3, 6, 3)]:
        seeds += ring(n, 0, 0, c(0, radius, size, WOOD, 0))
    return (ring(14, 0, 0, p('M-13 -27Q-23 -60 0 -78Q22 -60 13 -27Z', ORANGE, INK, 3), 13)
            + ring(14, 0, 0, p('M-11 -32Q-19 -61 0 -74Q19 -61 11 -32Z', SUN, INK, 3)
                   + l('M0 -59V-42', MILK, 3)) + seeds)


card('sunflower', cloud(30, 58, .8), cloud(285, 99), meadow(),
     p('M154 228Q163 158 146 90L162 84Q183 157 171 228Z', TEAL),
     p('M162 203Q95 216 77 157Q149 147 162 203Z', GREEN),
     p('M168 181Q173 126 239 134Q218 184 168 181Z', LIME),
     l('M102 170L162 203M216 149L168 181', TEAL, 3),
     at(151, 92, sunflower_head(), angle=-8), top='#9edbf7')

card('sunlight', cloud(40, 84, .9), cloud(269, 56, 1.1), meadow(),
     fade(.64, p('M161 65L84 240H10Z M161 65L150 240H119Z M161 65L232 240H188Z M161 65L312 240H267Z', MILK, 0)),
     sun(161, 77, 39), star(90, 143, 8), star(223, 165, 6), star(145, 210), top='#7bd3f7')


def seabirds(x, y):
    return at(x, y, l('M0 0q10 -2 18 8q3 -11 16 -13M26 22q8 -1 13 6q5 -9 13 -10', INK, 3))


def horizon(day):
    return (c(160, 119, 75, '#ffcc6875', 0)
            + c(160, 119, 50, MILK if day else ORANGE, 0)
            + p('M0 142V78L39 56L90 115L115 98L156 141L230 89L251 99L289 60L320 87V142Z',
                '#899acf' if day else '#904e83', 0)
            + p('M0 110L76 120L136 139L210 132L320 98V142H0Z', COBALT if day else NAVY, 0)
            + water(140, BLUE if day else '#795999')
            + l('M98 146H199M216 146H229M117 158H192M141 170H193M122 183H173M146 197H161M132 209H144',
                MILK if day else '#ffb664', 6))


card('sunrise', horizon(True), cloud(55, 38, .65), seabirds(233, 38),
     l('M160 56V34M125 65L114 45M195 65L206 45', MILK, 5), top='#96d9ee', bottom=SUN)
card('sunset', horizon(False), seabirds(77, 44), fade(.76, l('M151 101H236M57 109H127M123 119H202', '#ff817d', 6)),
     star(251, 25, 6), top='#9959a2', bottom='#ff8c60')

object_card('sunhat', at(160, 120, e(0, 29, 127, 40, WOOD) + e(0, 26, 111, 33, SUN, ORANGE, 2)
            + p('M-73 15Q-68 -64 -21 -67H24Q69 -65 74 15Q8 51 -73 15Z', SUN)
            + l('M-53 -23Q-49 -44 -29 -51', MILK, 6)
            + p('M-73 15L-70 -3Q-16 21 71 -4L74 15Q8 51 -73 15Z', RED)
            + at(37, 12, ring(6, 0, 0, e(0, -12, 6, 10, WHITE, INK, 2))+c(0, 0, 8, ORANGE, INK, 2)), angle=-13))

card('moonlight', stars(), fade(.1, c(161, 80, 78, WHITE, 0)), c(161, 80, 46, MILK, 0),
     c(139, 69, 9, '#f4ddaa', 0), c(155, 95, 5, '#f4ddaa', 0),
     p('M0 185V130Q36 117 143 163Q242 167 320 126V185Z', NAVY, 0), water(164, COBALT),
     l('M112 171H217M118 182H185M142 193H194M132 202H167M156 218H177', MILK, 5), top='#1e2d62', bottom='#a59de5')
card('starlight', stars(), fade(.1, c(160, 91, 90, WHITE, 0)), fade(.15, c(160, 91, 65, MILK, 0)),
     star(160, 91, 52, MILK), star(81, 115, 17, SUN), star(236, 121, 15, WHITE),
     l('M110 56L125 68M195 68L210 56M125 114L113 126M195 114L207 126', MILK),
     p('M0 240V172L52 139L97 187L120 162L154 188L222 146L253 172L292 127L320 156V240Z', NAVY, 0),
     p('M0 240V192Q73 174 158 209Q235 183 320 191V240Z', INK, 0), top='#17204d', bottom='#6869cc')

card('starfish', p('M0 58Q49 69 90 46T223 34T320 62V240H0Z', '#ffdfad', 0),
     shadow(157, 179, 102, 24), at(160, 125, p('M0 -101C17 -104 19 -47 37 -36S97 -43 99 -28'
     'S48 1 48 23S73 80 59 87S16 51 0 51S-46 95 -59 87S-48 44 -48 23S-103 -11 -99 -28'
     'S-57 -25 -37 -36S-17 -104 0 -101Z', RED)
     + ring(5, 0, 0, c(0, -22, 7, SUN, 0)+c(0, -43, 5, MILK, 0)+c(0, -63, 3, MILK, 0))
     + c(0, 0, 9, ORANGE, 0), angle=12),
     c(40, 166, 6, CLAY, 0), c(62, 178, 3, CLAY, 0), c(269, 88, 7, ORANGE, 0), top=JADE)

object_card('mooncake', p('M58 113V161Q59 178 81 177Q84 193 111 193Q126 206 155 202Q176 211 202 197'
            'Q228 198 242 181Q268 178 266 146V113Z', CLAY),
            l('M81 144V175M111 159V192M155 165V200M202 160V196M242 144V181', BROWN),
            group('translate(162 108) scale(1 .65)', ring(16, 0, 0, c(0, -87, 24, ORANGE, BROWN)),
                  c(0, 0, 98, ORANGE, 0), c(0, 0, 82, WOOD, CLAY, 6), c(0, 0, 71, ORANGE, BROWN),
                  ring(8, 0, 0, p('M-12 -15Q-29 -48 0 -64Q29 -48 12 -15Z', SUN, CLAY, 5)), c(0, 0, 21, SUN, CLAY)),
            star(44, 67, 13, WHITE), star(281, 93, 10, WHITE), top='#e5d5ff')

card('lighthouse', stars(), p('M156 72L320 17V110Z', MILK, 0), water(168, COBALT),
     p('M58 220L75 198L123 175H202L251 188L279 219Z', METAL),
     p('M125 198L143 82H188L208 198Z', WHITE),
     p('M142 99L191 101L195 130L135 126Z M131 152L201 154L205 176L128 176Z', RED),
     r(142, 45, 46, 36, SUN), r(129, 78, 73, 13, RED), p('M132 48L165 22L198 48Z', RED),
     l('M165 19V10M159 50V76M173 50V76'), r(156, 170, 22, 28, NAVY, 8),
     top='#333f80', bottom='#aba5ea')

# 风、雨、雪
card('rainbow', *(l(f'M{49+i*11} 169a{111-i*11} {111-i*11} 0 0 1 {222-i*22} 0', color, 12)
                  for i, color in enumerate((RED, ORANGE, SUN, GREEN, AQUA, COBALT, PURPLE))),
     cloud(66, 187, 1.15, WHITE, INK), cloud(242, 190, 1.2, WHITE, INK),
     star(55, 59, 14), star(256, 55), star(227, 29, 6), top='#93d5ef')

drizzle = l('M44 47l-8 16M75 20l-8 16M52 116l-9 18M260 37l-9 18M289 72l-9 18M267 156l-9 18', BLUE, 5)
coat_half = (p('M160 70L125 73L87 90L54 153L88 170L113 128L99 201L160 208Z', SUN)
             + p('M63 137L54 153L88 170L95 155Z', ORANGE)
             + r(115, 146, 30, 34, ORANGE, 7) + l('M115 155H145'))
card('raincoat', drizzle, shadow(), pair(coat_half), c(160, 59, 42, SUN),
     p('M131 67Q160 1 189 67L160 92Z', ORANGE), p('M116 63L160 88L137 109Z M204 63L160 88L183 109Z', ORANGE),
     *(c(170, y, 4, WHITE, INK, 2) for y in range(111, 197, 24)), top=SKY)

drop = (p('M0 -93C-12 -58 -59 -21 -59 20A59 59 0 0 0 59 20C59 -21 15 -59 0 -93Z', AQUA)
        + p('M50 5Q42 69 -37 55Q18 98 47 39Q55 22 50 5', BLUE, 0)
        + l('M-30 -13Q-45 6 -41 27', WHITE, 10) + c(-19, -30, 6, WHITE, 0))
card('raindrop', drizzle, e(160, 205, 90, 16, SKY, BLUE), e(160, 202, 54, 8, BLUE, 0),
     at(160, 113, drop), top=ICE)

palm_leaf = (p('M0 0Q38 -84 115 -44L93 -41L83 -21L75 -30L64 -11L53 -14Q29 10 0 0', GREEN),
             l('M0 0Q39 -35 93 -41', TEAL, 3))
palm = p('M-10 174Q-24 69 0 0L10 2Q0 120 16 174Z', BROWN) + ring(6, 0, 0, ''.join(palm_leaf))
card('rainforest', at(47, 106, palm, .7), at(261, 103, palm, .7), meadow(),
     at(116, 85, palm, 1.12), at(220, 172, palm, .65), at(36, 206, palm, .66),
     drizzle, top=JADE)

snow = (p('M0 170Q45 153 130 172T320 167V240H0Z', WHITE, 0)+
        ''.join(c(x, (31*x) % 137+10, x % 4+2, WHITE, 0) for x in range(21, 319, 21)))
snow_eye = c(146, 79, 5, INK, 0) + c(137, 90, 6, PINK, 0)
card('snowman', snow, shadow(), l('M49 100L137 151M70 113V90M200 141L272 95M246 113L275 110', BROWN, 7),
     c(160, 155, 59, ICE), c(160, 80, 42, WHITE),
     p('M119 68Q112 19 155 17Q192 14 199 54Z', RED), c(149, 16, 10, WHITE),
     at(158, 60, r(-46, -7, 92, 15, RED, 8), angle=-11),
     pair(snow_eye), p('M158 85L194 91L158 95Z', ORANGE, INK, 2), l('M146 99Q159 110 175 99', INK, 3),
     p('M178 116L200 115L224 163L199 173Z', RED), r(110, 110, 100, 21, RED, 10),
     *(c(160, y, 5, INK, 0) for y in (148, 168, 188)), top='#84c6ed')
flake = ring(6, 0, 0, l('M0 0V-93M-21 -82L0 -63L21 -82M-18 -55L0 -38L18 -55', WHITE, 8))
ball_snow = (c(0, 0, 64, ICE) + c(-9, -10, 51, WHITE, 0) + c(36, 21, 5, SKY, 0)
             + c(14, 34, 4, SKY, 0) + c(-38, 9, 3, SKY, 0))
card('snowball', snow, shadow(), at(202, 137, ball_snow), at(110, 164, ball_snow, .78),
     at(145, 83, ball_snow, .9), top=BLUE)
card('snowflake', stars(), at(160, 120, flake), ring(6, 160, 120, c(0, -98, 7, WHITE, 0)),
     c(160, 120, 13, AQUA, WHITE), top=COBALT, bottom=AQUA)

binding = (r(-21, -24, 42, 48, NAVY, 14) + r(-15, -17, 30, 34, METAL, 9)
           + r(-22, -10, 44, 16, WHITE) + r(-4, -9, 15, 14, SUN, 2, INK, 3))
board = (r(-136, -36, 272, 72, RED, 34) + p('M-89 -36L-52 36H55L15 -36Z', SUN)
         + p('M0 -36L33 36H52L15 -36Z', JADE))
card('snowboard', snow, shadow(158, 205, 111),
     at(160, 120, board + at(-54, 0, binding, angle=-14) + at(54, 0, binding, angle=16), angle=-32), top=SKY)
bolt = p('M144 86L114 151H149L132 208L206 126H166L191 86Z', SUN)
card('thunderstorm', cloud(153, 98, 2.35, METAL, INK),
     *(l(f'M{x} 135l-21 41m-6 13l-8 16', SKY, 7) for x in (66, 106, 224, 264)), bolt,
     top='#64799f', bottom=NAVY)

tower = (p('M104 209L134 63H184L213 209Z', MILK) + p('M108 82L160 24L213 82Z', RED) +
         r(146, 165, 25, 44, BROWN, 10))
card('windmill', cloud(266, 102), meadow(), tower, ring(4, 160, 95, l('M0 0V-104', INK, 5)
     + p('M0 -35V-103H26V-57Z', WOOD) + l('M0 -84H26M0 -67H26', BROWN, 3), 36),
     c(160, 95, 11, ORANGE), top=SKY)

# 昆虫和鸟类
def eye(x, y, size=9):
    return c(x, y, size, DARK, 0) + c(x-size//4, y-size//3, size/3, WHITE, 0)


wing = (p('M155 127C47 -66 -19 88 84 130C16 195 137 229 155 145Z', NAVY)
        + p('M146 120Q37 -12 70 81Q74 105 146 120M143 136Q75 124 85 164Q101 208 143 136', ORANGE, 0)
        + l('M73 86L144 122L99 68M145 135L95 164M126 129L78 132', NAVY, 4)
        + e(101, 159, 10, 8, RED, 0) + c(71, 47, 5, MILK, 0) + c(57, 60, 4, MILK, 0)
        + c(58, 79, 4, MILK, 0) + c(109, 193, 4, MILK, 0))
card('butterfly', pair(wing), e(160, 134, 9, 48, BROWN), pair(l('M159 99Q143 64 131 60') + eye(130, 60, 5)),
     c(160, 91, 10, INK), top='#fff0da', bottom=MINT)

card('dragonfly', pair(p('M161 108C39 25 -20 99 147 110C15 107 40 211 157 112Z', ICE)
     + l('M150 108L48 83M148 112L59 152', BLUE, 3)), e(160, 146, 9, 74, JADE),
     *(l(f'M153 {y}h14', TEAL) for y in (149, 165, 181, 197)), e(160, 99, 14, 27, TEAL),
     c(145, 66, 16, AQUA), c(175, 66, 16, AQUA), pair(eye(146, 66)), top=SKY)

card('firefly', stars(), at(160, 120, fade(.16, c(0, 36, 83, SUN, 0))+fade(.3, c(0, 36, 60, SUN, 0))
     + e(0, 19, 36, 54, SUN) + e(0, 42, 26, 22, MILK, 0) + e(0, -8, 36, 22, TEAL)
     + pair(p('M0 -23C-75 -49 -86 53 -64 49S-12 23 0 -23Z', SKY) + l('M-9 -59L-35 -84'), 0)
     + c(0, -45, 29, INK, DARK) + pair(c(-11, -54, 5, WHITE, 0), 0), angle=15),
     top=NAVY, bottom=TEAL)

card('ladybird', p('M0 240Q20 60 320 0Q295 215 0 240', GREEN, 0), l('M0 240L320 0', LIME, 9),
     at(160, 123, pair(l('M-12 -49L-42 -91M-61 -29L-86 -38L-91 -53M-64 14H-95M-55 47L-80 68L-72 81', INK, 7), 0)
     + c(0, -46, 34, DARK) + e(0, 18, 71, 73, RED) + l('M0 -54V90')
     + pair(c(-23, -21, 12, DARK, 0) + c(-46, 15, 14, DARK, 0) + c(-27, 52, 13, DARK, 0)
            + c(-16, -65, 6, WHITE, 0), 0), angle=28), top=MINT)

branch = p('M-10 210Q111 167 332 190V210Q123 190 -10 235Z', WOOD)
card('blackbird', branch, l('M122 154L110 191L96 195M156 155L161 190L144 194', BROWN, 5),
     p('M100 68L35 82L98 89Z', SUN), p('M69 75C65 16 143 11 152 80L286 152L274 167L201 143'
     'C167 202 69 170 69 75Z', DARK), p('M118 93Q155 63 223 146Q147 158 118 93Z', '#40516a'),
     c(98, 60, 10, SUN, 0), eye(98, 60, 7), top=MINT)
card('birdhouse', cloud(280, 60), meadow(), r(147, 153, 26, 84, WOOD),
     p('M83 102L160 34L237 102V195H83Z', SUN), r(69, 185, 181, 17, RED),
     p('M60 103L160 14L260 103L247 118L160 43L73 118Z', RED),
     c(160, 112, 33, DARK, BROWN, 6), r(149, 160, 35, 12, WOOD), c(150, 166, 8, ORANGE), top=SKY)

card('woodpecker', p('M229 244L247 -4H305L298 245Z', WOOD), l('M259 3L256 39M277 108L269 215', BROWN, 7),
     p('M164 98L62 201L88 202L134 173C205 217 222 91 176 63Z', INK),
     e(176, 143, 30, 39, MILK), l('M182 176L224 182L240 170M192 155L237 145', BROWN, 6),
     p('M160 98Q91 94 74 167Q135 178 160 98Z', NAVY), l('M104 141L126 146M121 122L144 125', WHITE, 7),
     p('M198 54L239 80L182 82Z', INK), c(162, 70, 36, WHITE),
     p('M126 75L96 28Q189 15 195 56Q148 41 126 75Z', RED), eye(172, 66),
     l('M223 37L215 18M234 44L246 25M207 42L197 29', ORANGE, 4))
card('hummingbird', p('M142 132C79 145 50 54 59 16Q175 67 142 132', GREEN),
     l('M124 114L82 50M113 119L69 76', TEAL), p('M97 131L33 53Q123 76 135 142Z', JADE),
     p('M40 208L117 135Q169 21 211 93L279 76L207 105Q181 175 109 164L65 222L75 189Z', TEAL),
     p('M105 153Q148 159 171 104L198 118Q164 170 105 153Z', RED), eye(183, 90),
     at(297, 79, ring(6, 0, 0, e(0, -21, 13, 20, PINK)) + c(0, 0, 12, SUN)), top=ICE)

worm = 'M49 172Q69 109 125 158T221 103Q203 58 244 54'
card('earthworm', p('M0 140Q78 186 183 144T320 125V240H0Z', WOOD, 0),
     shadow(), l(worm, BROWN, 43), l(worm, PINK, 35),
     l('M70 133L81 161M102 134L94 161M136 146L115 167M160 162L148 190M223 148L197 132M238 110L211 112', CLAY, 3),
     c(243, 53, 23, PINK, BROWN), eye(251, 46, 6), top=MINT)
card('grasshopper', meadow(), l('M222 97L287 31M229 101L296 61M191 137L200 180L221 204', INK, 5),
     p('M239 119Q205 180 42 107L203 91Z', LIME), p('M208 117Q128 72 33 113Q168 144 208 117Z', GREEN),
     c(231, 105, 29, LIME), eye(242, 97, 12),
     l('M151 68L91 186H65M210 135L244 181H258', TEAL, 7),
     p('M192 133Q181 95 145 62Q123 57 127 78Z', LIME), top=SKY)


# 大海与河流
def ocean(name, *pieces):
    card(name, *(c(x, y, d, None, ICE, 3) for x, y, d in
                 [(52, 87, 11), (34, 56, 6), (67, 30, 4), (278, 117, 8), (268, 88, 4)]),
         p('M0 194Q86 224 154 200T320 191V240H0Z', '#ffe1ac', 0),
         shadow(160, 212, 71), *pieces, top=AQUA, bottom=ICE)


ocean('seahorse', p('M144 33L116 18L111 51L95 58L106 75L88 86L104 113L88 139L129 147Z', RED),
      p('M202 65L242 74L237 95L181 81Q161 92 191 119Q221 149 158 166'
        'C111 183 174 232 187 198C196 175 165 176 159 190Q166 163 192 175'
        'C230 210 152 243 127 196Q116 171 137 146Q87 58 151 31Q182 18 202 65Z', ORANGE),
      eye(175, 54), l('M154 102L169 95M159 119L181 112M164 137L186 131', MILK, 6))
ocean('seashell', p('M113 178L60 105Q42 69 81 72Q87 39 115 51Q132 23 154 42Q182 26 197 49'
      'Q232 40 234 72Q279 62 264 107L207 178L213 193H105Z', PINK),
      l('M81 73L131 166M116 53L144 166M155 44L158 166M197 51L172 166M234 74L187 166M109 179H207', CLAY),
      c(159, 143, 29, WHITE), c(150, 133, 8, ICE, 0))
kelp = (p('M0 0C-55 -65 36 -85 -27 -155C33 -125 -21 -74 29 -22L3 0Z', GREEN)
        + p('M-5 -49Q-60 -50 -51 -109Q-7 -94 -5 -49M-3 -80Q48 -84 26 -129Q-6 -109 -3 -80', LIME))
ocean('seaweed', at(141, 204, kelp, .88, -34), at(187, 218, kelp, .93, 34),
      at(171, 211, kelp, 1.23, 3), e(135, 208, 33, 11, METAL), e(189, 213, 28, 13, METAL))
card('seagull', cloud(265, 71), water(176),
     p('M98 115L41 147L131 130L181 142Q220 125 252 15Q190 19 98 115Z', METAL),
     p('M36 132L74 109C72 79 82 59 112 87Q146 102 224 99C248 105 240 67 270 86L301 103L260 105'
       'Q198 175 108 134L69 146Z', WHITE), p('M261 91L299 104L263 106Z', SUN), eye(251, 91, 4),
     p('M187 116Q131 9 31 42Q68 55 103 107L119 118', ICE), l('M54 46L93 75M78 44L111 71', METAL), top=SKY)
hull = p('M41 147H284L247 190H78Z', RED) + l('M68 165H259', MILK, 7)
card('sailboat', sun(81, 51, 17), cloud(255, 68), water(161), hull,
     l('M164 18V147', BROWN, 6), p('M152 33L47 133H152Z', WHITE), p('M177 43V132H269Z', SUN),
     p('M163 17L222 27L163 40Z', RED), water(186, AQUA), top=SKY)


def buoy(x, y, factor=1):
    return at(x, y, c(0, 0, 27, WHITE) + ring(4, 0, 0, l('M-6 -20H6', RED, 12)) + c(0, 0, 11, RED), factor)


card('lifeboat', cloud(74, 79), water(142, COBALT), p('M66 132L97 62H206L248 138Z', ORANGE),
     p('M94 100L104 75H140V100Z M161 76H195L211 102H161Z', ICE),
     l('M149 26V61M131 37H167'), r(79, 50, 146, 16, ORANGE), c(189, 38, 10, RED),
     p('M35 111L147 127L295 109L263 185H78Z', ORANGE), l('M60 135L99 140M219 139L277 132', INK, 8),
     buoy(162, 136, 1.22), water(175), top=METAL)
card('waterfall', cloud(148, 44), r(0, 70, 320, 145, METAL, 0, 0), l('M40 100V167M85 82V120M267 118V194', INK, 7),
     pair(c(24, 47, 36, TEAL) + c(79, 56, 31, GREEN)), p('M88 76Q160 59 228 76L254 195H61Z', AQUA),
     l('M99 81L83 169M136 74L135 151M167 79V172M197 75L203 162M219 94L232 165', WHITE, 8),
     water(182), cloud(172, 189, 1.6), cloud(99, 187), cloud(238, 190), top=SKY)
object_card('watermelon', e(115, 112, 89, 81, GREEN),
            l('M110 37Q42 63 81 178M95 41Q14 80 56 149M114 44Q90 112 128 177M134 46L162 124', TEAL, 12),
            p('M84 101H296A106 106 0 0 1 84 101', LIME),
            p('M97 106H283A93 87 0 0 1 97 106', RED, WHITE, 6),
            *(e(x, y, 3, 7, DARK, 0) for x, y in ((138, 126), (178, 137), (218, 133), (249, 123), (201, 166), (161, 156))))
ocean('goldfish', p('M206 127Q247 55 290 80Q263 111 284 166Q247 173 206 127M115 74Q153 10 208 49L190 92Z', RED),
      e(142, 121, 84, 62, ORANGE), p('M110 173Q159 118 196 160Q185 210 110 173', SUN),
      p('M122 110Q159 101 168 139Q138 146 122 110Z', RED), eye(94, 108, 14), l('M78 134Q91 148 99 135'))
ocean('jellyfish', *(l(f'M{x} 113q21 21 0 43t0 39', PURPLE, 8) for x in range(105, 223, 28)),
      p('M75 114C77 0 243 0 245 114Q227 143 211 115Q195 141 177 116Q160 144 143 116Q126 144 109 116Q91 143 75 114Z', PINK),
      l('M98 83Q106 56 134 51', WHITE, 7), pair(eye(138, 95, 6)), l('M153 103Q160 111 167 103', INK, 3))

# 学习用品与校园
def chalkboard(color):
    return r(29, 26, 262, 172, WOOD, 8) + r(40, 36, 240, 151, color) + r(20, 192, 280, 14, WOOD)


def desk(x, y, scale=1):
    return at(x, y, l('M-48 38V0M48 38V0', BROWN, 8) + r(-62, -18, 124, 20, WOOD)
              + r(-36, 7, 72, 26, ORANGE) + l('M-29 33V47M29 33V47', INK, 6), scale)


card('classroom', r(0, 158, 320, 83, WOOD, 0, 0),
     at(61, 24, chalkboard(TEAL), .62), c(54, 58, 22, WHITE), l('M54 47V58L64 64'),
     r(260, 31, 62, 82, SKY), l('M289 31V113M260 72H320', WHITE),
     desk(99, 136, .77), desk(220, 136, .77), desk(77, 184), desk(241, 184))
card('blackboard', shadow(), chalkboard(TEAL), l('M71 77H174M70 104H132M69 130H158M216 71L182 129H250Z', WHITE, 6),
     r(54, 174, 45, 12, WHITE), r(206, 166, 55, 24, ORANGE), top=ICE)
card('whiteboard', shadow(), chalkboard(WHITE), r(82, 87, 55, 55, SKY, 2, BLUE),
     p('M70 86L108 55L148 86Z', PINK, RED), c(220, 71, 21, SUN, ORANGE), l('M66 149H246', GREEN, 7),
     r(181, 174, 67, 12, COBALT), top=MINT)


def book_bag(color, pocket):
    return (r(142, 22, 36, 45, None, 9, INK, 9) + r(85, 39, 150, 166, color, 41)
            + r(99, 116, 122, 74, pocket, 14) + l('M99 136H221M197 136V151', INK, 4))


object_card('schoolbag', book_bag(BLUE, SUN), r(120, 65, 80, 31, WHITE, 8),
            l('M134 81H185', METAL), r(69, 122, 23, 65, AQUA), r(234, 122, 23, 65, RED))


def window(x, y, w=34, h=38):
    return at(x, y, r(0, 0, w, h, SKY, 2) + l(f'M{w//2} 2V{h-2}M2 {h//2}H{w-2}', WHITE, 3))


school = (r(34, 99, 254, 103, MILK) + r(22, 82, 276, 20, RED)
          + r(108, 65, 104, 139, WOOD) + p('M91 78L160 26L231 78Z', RED)
          + c(159, 96, 20, WHITE) + l('M159 83V96L170 101')
          + r(133, 141, 54, 61, TEAL) + l('M160 143V202')
          + pair(window(52, 118, 37, 55)))
card('schoolyard', cloud(82, 44), meadow(), at(75, -6, school, .52),
     p('M0 240L80 110H241L320 240Z', WOOD), e(160, 176, 71, 24, None, WHITE, 5),
     l('M19 197H300', WHITE, 5), r(15, 74, 54, 34, WHITE), l('M43 106V190', INK, 7),
     l('M27 105H59', RED, 6), c(206, 187, 16, ORANGE), top=SKY)
card('schoolhouse', cloud(47, 49), sun(263, 41, 17), meadow(), school, top=SKY)

object_card('notebook', at(160, 120, r(-74, -86, 148, 172, MILK, 10)
            + r(-74, -92, 148, 168, JADE, 10) + r(-35, -65, 88, 50, WHITE)
            + l('M-18 -47H33M-18 -33H13', COBALT)
            + ''.join(l(f'M-87 {y}h26', INK, 8) for y in range(-70, 68, 20)), angle=9))


def book(color):
    return (r(81, 32, 151, 185, color, 14) + r(85, 182, 146, 29, WHITE, 11) +
            r(81, 21, 162, 159, color, 12) + l('M102 25V174', INK, 3)
            + l('M107 192H219M115 201H220', METAL, 2))


object_card('textbook', book(COBALT), c(171, 100, 43, AQUA), e(171, 100, 22, 43, None, TEAL, 3),
            l('M130 98H211M171 58V142', TEAL), e(171, 100, 65, 15, None, MILK, 3), base=216)
object_card('storybook', book(PURPLE), r(137, 76, 58, 73, MILK), r(119, 95, 24, 54, PINK),
            r(191, 95, 24, 54, PINK), p('M129 77L165 40L204 77ZM115 94L130 71L149 94ZM186 94L203 71L220 94Z', SUN),
            r(156, 118, 21, 32, BROWN, 9), star(210, 51, 9), base=216)
object_card('bookmark', r(35, 50, 250, 150, TEAL, 9),
            p('M48 181V44Q120 23 160 56Q215 22 271 44V181Q199 159 160 194Q119 159 48 181Z', WHITE),
            l('M160 57V190'), *(l(f'M65 {y}q31 -10 77 6M180 {y+7}q38 -16 74 -6', METAL) for y in (79, 103, 127, 151)),
            p('M191 37L226 32L226 162L208 141L191 162Z', RED), star(208, 62), span=134)


# 家中常见的物件
def book_row(x, y, colors):
    pieces = ''
    for i, color in enumerate(colors):
        h = (55, 43, 59, 50)[i % 4]
        pieces += r(x, y-h, 22, h, color, 3, INK, 3) + l(f'M{x+6} {y-h+10}h10', MILK, 3)
        x += 22
    return pieces


object_card('bookshelf', r(59, 28, 202, 182, WOOD), r(73, 42, 174, 154, BROWN),
            book_row(78, 110, [SKY, RED, SUN, BLUE, MINT]),
            at(219, 108, r(-15, -56, 24, 59, LILAC, 4), angle=-21),
            r(66, 110, 188, 12, WOOD), book_row(151, 194, [BLUE, MILK, ORANGE, GREEN]),
            *(r(79, 177-17*i, 68, 17, col, 4) for i, col in enumerate((PINK, AQUA, SUN))),
            r(50, 18, 220, 17, WOOD), span=119, base=212)

floor = r(-8, 157, 338, 100, WOOD, 0, BROWN, 3)
card('bedroom', floor, window(168, 17, 100, 61),
     r(24, 80, 74, 117, BROWN, 9), pair(r(45, 177, 19, 39, CLAY)),
     r(45, 115, 209, 68, WHITE, 19), r(44, 93, 78, 32, MILK, 15),
     r(121, 95, 137, 86, BLUE, 18), r(109, 95, 31, 86, SKY, 11),
     r(35, 175, 246, 19, CLAY), r(250, 121, 30, 88, BROWN, 9), star(188, 132, 15))
card('bathroom', floor, r(22, 18, 72, 71, ICE, 32), l('M36 55L58 32M50 57L68 38', WHITE, 6),
     l('M272 117V42Q272 19 241 32', METAL, 12), p('M205 47Q227 13 249 46Z', AQUA),
     *(l(f'M{x} 59l-6 17', BLUE, 4) for x in (211, 226, 241)),
     pair(c(91, 198, 12, METAL)), p('M43 119Q56 200 106 192H213Q264 197 277 119Z', ICE),
     *(c(x, y, z, WHITE, BLUE, 3) for x, y, z in [(96, 109, 22), (126, 111, 23), (145, 72, 12), (165, 105, 21)]),
     r(25, 107, 270, 22, WHITE, 11), top=SKY)
card('doorbell', r(-25, -15, 129, 278, TEAL, 0), c(61, 132, 18, SUN),
     r(128, 29, 113, 181, METAL, 21), r(135, 33, 98, 165, WHITE, 15),
     c(184, 146, 30, RED), c(184, 90, 9, ORANGE),
     p('M156 86Q166 75 165 64Q183 36 203 64Q201 76 212 86Z', SUN),
     l('M256 101L276 91M261 121H287M256 141L276 152', ORANGE, 6))
front_door = r(67, -32, 186, 173, WOOD, 1) + r(81, -24, 158, 154, JADE, 0) + c(210, 44, 11, SUN)
card('doorstep', meadow(), front_door, window(106, -19, 77, 65),
     *(r(58-22*i, 127+28*i, 204+i*44, 30, col, 2)
       + l(f'M{61-i*22} {133+28*i}h{198+44*i}', WHITE)
       for i, col in enumerate((ICE, SKY, METAL))))
card('doormat', at(-32, -32, front_door, 1.2), at(0, -37, floor),
     p('M69 132H251L292 212H28Z', RED), p('M80 145H240L260 197H60Z', WOOD),
     *(at(x, 179, e(0, 0, 12, 7, BROWN, 0) + ''.join(c(dx, dy, 4, BROWN, 0)
        for dx, dy in [(-13, -10), (0, -16), (13, -10)]), angle=a) for x, a in [(126, -12), (194, 12)]))
card('mailbox', cloud(53, 66), meadow(), r(152, 121, 28, 107, WOOD),
     p('M109 51H208Q259 52 259 105V154H109Z', RED), l('M166 67H212', MILK, 5),
     p('M62 154V101A47 50 0 1 1 156 101V154Z', CLAY), r(71, 104, 76, 46, WHITE),
     l('M74 108L108 134L144 108'), r(50, 148, 114, 14, RED),
     p('M203 111V28H242V47H214V111Z', SUN), c(208, 111, 9, MILK))
object_card('armchair', pair(r(85, 171, 20, 43, BROWN)),
            r(71, 29, 178, 154, TEAL, 42), r(86, 40, 148, 128, JADE, 37),
            pair(c(129, 78, 6, TEAL)), r(60, 149, 200, 42, TEAL, 10),
            r(82, 129, 159, 41, MINT, 18), pair(r(45, 100, 49, 91, JADE, 24)), base=213, span=116)
flame = (p('M0 0Q-62 -12 -38 -70L-24 -50Q-21 -89 11 -103Q7 -76 31 -54Q67 -11 0 0Z', ORANGE)
         + p('M-3 -8Q-32 -15 1 -56Q37 -20 -3 -8', SUN, 0))
object_card('fireplace', r(51, 54, 218, 147, CLAY),
            *(l(f'M53 {y}h213', WOOD) for y in (83, 118, 153)),
            p('M90 201V136A70 64 0 1 1 230 136V201Z', DARK), at(160, 187, flame),
            l('M117 190L200 179M128 179L202 190', BROWN, 11),
            r(32, 33, 256, 28, WOOD), r(33, 193, 254, 19, METAL), base=211, span=137)
card('houseboat', sun(269, 47, 16), cloud(52, 58), water(), r(70, 80, 180, 80, MILK),
     r(195, 30, 22, 40, CLAY), p('M54 81L157 24L263 81Z', TEAL),
     pair(window(84, 94)), r(138, 93, 42, 67, WOOD), hull, water(185, AQUA), top=SKY)


# 随身物品和个人护理
object_card('toothbrush', star(270, 43, 13, JADE), star(285, 64, 8, BLUE),
            at(161, 135, ''.join(r(43+i*12, -48, 12, 39, col, 5, INK, 3)
               for i, col in enumerate([AQUA, WHITE, WHITE, WHITE, AQUA, AQUA]))
               + p('M-112 -14H-8Q13 1 40 -10H112Q130 2 112 12H40Q15 25 -10 16H-112Q-134 2 -112 -14Z', JADE)
               + l('M-101 1H-23', MINT, 10), angle=-32), span=119)
object_card('toothpaste', at(155, 116, r(-112, -19, 32, 38, RED)
            + p('M-80 -24L109 -53V53L-80 24Z', WHITE) + p('M-45 -29L83 -50L32 41L-47 29Z', AQUA)
            + l('M98 -50V50M-102 -11V10', INK, 3)
            + p('M-28 -11Q-22 -24 -9 -16Q15 -27 20 -5L12 16L1 1L-14 16Z', MILK), angle=-30),
            star(47, 68, 12, BLUE), star(65, 45, 7, JADE))
object_card('hairbrush', at(152, 123, r(-116, -15, 156, 30, RED, 15)
            + l('M-91 0H-52', PINK, 6) + e(45, 0, 75, 54, RED)
            + e(45, 0, 64, 45, MILK)
            + ''.join(c(x, y, 5, BROWN, INK, 2) for x in range(5, 86, 20) for y in range(-24, 25, 16)), angle=-31))


def scissors():
    return (pair(p('M-15 28L20 -56Q32 -38 1 29Z', ICE), 0)
            + pair(e(-16, 44, 14, 19, RED), 0) + pair(e(-16, 44, 6, 10, MILK, 0), 0)
            + c(0, 1, 5, SUN))


card('haircut', p('M38 240Q50 167 124 168Q204 168 217 240Z', BLUE),
     pair(c(54, 117, 17, WOOD), 124), e(124, 111, 64, 75, '#ffd7a5'),
     p('M54 111Q9 33 97 34Q192 -14 200 99Q157 90 147 63Q128 93 54 111Z', BROWN),
     pair(eye(94, 119, 6), 124), l('M114 149Q126 162 138 149'),
     at(234, 85, scissors(), angle=-31), l('M250 157q13 12 27 5M229 173q7 19 23 15', BROWN, 7))
object_card('handbag', l('M106 104Q106 23 160 23Q212 23 212 104', BROWN, 15),
            p('M78 82H242L271 199Q161 221 49 199Z', RED),
            p('M78 82H242Q255 143 161 145Q66 143 78 82Z', PINK), r(141, 124, 38, 30, SUN),
            pair(c(105, 94, 8, SUN)), span=118)
object_card('handbook', at(18, 20, book(TEAL), .84),
            r(116, 53, 99, 68, WHITE), l('M133 70H193M133 85H187M133 99H165', METAL),
            c(222, 158, 49, WOOD), c(222, 158, 40, MILK),
            p('M197 180L213 149L247 133L231 166Z', RED), p('M197 180L213 149L231 166Z', BLUE))
card('backpack', cloud(74, 60), meadow(), shadow(160, 213, 108),
     pair(e(95, 136, 52, 67, None, BROWN, 17)), book_bag(ORANGE, WOOD),
     pair(r(111, 41, 18, 112, BROWN)), pair(r(106, 115, 28, 26, MILK)),
     p('M143 82L161 64L179 82L161 99Z', TEAL))
card('sunglasses', sun(251, 48, 22), water(158, AQUA), p('M0 195Q170 162 320 207V240H0Z', MILK, 0),
     shadow(160, 199, 132), pair(l('M38 94L102 45Q124 33 133 60', RED, 12)), l('M128 103H192', RED, 15),
     pair(p('M25 87Q74 70 147 89Q146 178 78 176Q25 173 25 87Z', NAVY, INK, 8)
          + l('M45 121L71 95M65 136L100 99', SKY, 8)))
object_card('swimsuit', p('M105 25H130Q160 120 190 25H215Q242 69 214 108Q204 129 229 163'
                          'Q194 157 177 207H143Q122 156 91 163Q116 127 106 108Q78 69 105 25Z', RED),
            p('M109 117Q165 124 219 95L212 118Q178 142 106 140Z', MILK), star(188, 74, 14), top=SKY)
object_card('earring', pair(l('M97 81C63 33 112 13 119 44', WOOD, 7) + c(97, 79, 12, SUN)
            + p('M97 91C40 150 47 196 97 198C152 196 153 145 97 91Z', SUN)
            + p('M97 118C65 155 71 179 97 181C124 180 129 155 97 118Z', AQUA)
            + star(90, 152, 8)), star(45, 76, 11, ORANGE), star(265, 189, 13, ORANGE), span=108)


# 运动和游戏
football = (c(0, 0, 89, WHITE) + ring(5, 0, 0, p('M-22 -86Q0 -92 22 -86L28 -78L0 -58L-28 -78Z', INK)
            + l('M0 -31V-59M-28 -78L-65 -51'))
            + p('M0 -34L33 -10L21 28H-21L-33 -10Z', INK))
object_card('football', at(160, 117, football, angle=14), top=MINT)
object_card('basketball', at(160, 117, c(0, 0, 90, ORANGE)
            + l('M0 -89V90M-89 0H89M-64 -64Q-4 0 -64 64M64 -64Q4 0 64 64', BROWN, 6)
            + l('M-66 -26Q-72 -12 -72 -6', MILK, 6), angle=26), top=SKY)
stitches = ''.join(at(round(36*cos(i/10), 2), round(79*sin(i/10), 2),
                    l('M-7 -3L0 2L7 -3', RED, 4), angle=i*4) for i in range(-8, 9, 2))
object_card('baseball', at(160, 117, c(0, 0, 90, WHITE)
            + pair(at(-85, 0, l('M20 -63Q53 0 20 63', CLAY, 3) + stitches), 0), angle=26), top=MINT)
object_card('volleyball', at(160, 117, c(0, 0, 90, WHITE)
            + ring(3, 0, 0, p('M0 0Q45 -36 90 0A90 90 0 0 0 75 -50Q31 -76 -21 -11Q-13 -3 0 0Z', SUN)
                   + p('M-21 -11Q31 -76 75 -50A90 90 0 0 0 37 -82Q0 -90 -37 -33Q-31 -20 -21 -11Z', COBALT), 12)))
object_card('skateboard', at(162, 118, pair(r(-88, 3, 32, 33, METAL)
            + c(-72, 42, 18, RED) + c(-72, 42, 6, MILK), 0)
            + p('M-137 -16Q-122 -28 -101 -9H101Q122 -28 137 -16L130 2L100 21H-100L-130 2Z', WOOD)
            + p('M-137 -16Q-125 -49 -91 -29H91Q125 -49 137 -16L100 3H-100Z', JADE)
            + pair(c(-76, -14, 4, INK), 0), angle=-22), span=124)
card('playground', sun(172, 41, 16), cloud(77, 56), meadow(), e(136, 184, 164, 46, CLAY),
     e(136, 184, 141, 36, None, WHITE), e(136, 184, 119, 25, LIME, WHITE),
     l('M43 166V97H114V166M221 165V91H281V165', INK, 7), r(208, 43, 88, 56, WHITE),
     l('M229 90H273', RED, 8), l('M252 95V166', INK, 9), at(219, 188, football, .28), top=SKY)


def tower(x, y):
    return at(x, y, p('M-36 0L-28 -74H-36V-99H-20V-87H-8V-99H8V-87H20V-99H36V-74H28L36 0Z', WOOD)
              + r(-7, -61, 14, 25, BROWN, 6) + l('M-26 -73H26', MILK))


card('sandcastle', cloud(56, 64), water(98), p('M0 173Q156 121 320 174V240H0Z', MILK, 0),
     shadow(160, 208, 140), l('M160 74V19'), p('M161 18L216 35L161 47Z', RED),
     tower(160, 164), r(85, 137, 151, 67, ORANGE), tower(81, 206), tower(239, 206),
     p('M138 204V179A22 21 0 1 1 182 179V204Z', BROWN), top=SKY)
object_card('paintbrush', at(153, 125, p('M-121 0Q-126 -14 12 -21V21Q-126 14 -121 0Z', RED)
            + p('M40 -26Q67 -60 129 -16Q106 -16 91 16Q68 50 40 26Z', WOOD)
            + p('M83 -35Q114 -27 129 -16Q106 -16 91 16Q82 32 63 34Q95 12 83 -35Z', TEAL)
            + r(9, -28, 45, 56, SKY) + l('M23 -25V25M41 -25V25', METAL), angle=-37),
            c(254, 125, 13, TEAL, 0), c(227, 145, 7, JADE, 0))
card('racehorse', cloud(52, 53), meadow(), shadow(154, 213, 123),
     l('M82 121Q45 74 22 142Q33 117 71 140', BROWN, 14),
     l('M174 148L208 181L259 167M110 145L93 191L45 184', BROWN, 14),
     l('M177 145L219 138L262 125M108 144L59 165L25 198', CLAY, 16),
     l('M252 127L265 123M31 192L24 199M51 185L42 183M249 169L258 167', INK, 17),
     p('M81 144Q52 89 126 100Q183 106 197 65Q208 35 235 36L233 15L253 39L282 76'
       'Q296 108 266 104L223 85Q215 164 155 163Q100 158 81 144Z', WOOD),
     p('M231 38Q190 26 163 86L189 83L182 101Z', BROWN), eye(245, 58, 6), c(274, 84, 3, DARK),
     l('M259 96L271 68M264 87L188 94', RED), r(108, 95, 54, 47, COBALT), l('M115 100H155', MILK, 7),
     top=SKY)
goal = (r(39, 40, 242, 151, None, 8, WHITE, 10)
        + ''.join(l(f'M{x} 43V190', WHITE, 2) for x in range(60, 280, 20))
        + ''.join(l(f'M40 {y}H280', WHITE, 2) for y in range(65, 190, 24)))
card('goalkeeper', meadow(), goal, l('M144 160L114 208H102M176 160L206 208H218', INK, 19),
     l('M133 124L85 73M187 124L235 73', ORANGE, 23),
     pair(at(72, 59, r(-18, -21, 31, 49, WHITE, 15) + r(7, -3, 13, 26, WHITE, 6), angle=-30)),
     r(122, 107, 76, 65, ORANGE, 18), r(120, 157, 80, 20, NAVY), c(160, 86, 42, WOOD),
     p('M118 76Q137 9 194 46L208 81L176 65L144 75L145 61Z', BROWN),
     pair(eye(144, 89, 5)), l('M153 108Q160 114 167 108'), at(251, 41, football, .34), top=BLUE)


# 茶具和食物
steam = l('M115 64q-12 -10 0 -22t0 -21M150 64q-12 -10 0 -22t0 -21', WHITE, 6)
object_card('teapot', e(243, 124, 47, 49, None, INK, 23), e(243, 124, 47, 49, None, WOOD, 15),
            p('M111 176Q71 176 58 118L26 84H62Q85 119 116 113Z', JADE),
            e(158, 135, 91, 72, JADE), c(157, 49, 15, SUN), p('M94 83Q158 25 222 83Z', TEAL),
            l('M100 115Q155 130 216 115M100 159Q159 172 216 159', MILK, 6), span=119)
saucer = e(152, 184, 123, 28, WHITE) + e(150, 185, 95, 14, SKY, 0)
cup = (c(238, 119, 35, None, INK, 20) + c(238, 119, 35, None, MILK, 12)
       + p('M51 94Q61 198 153 191Q226 189 232 94Z', MILK) + e(142, 94, 91, 23, WHITE)
       + e(141, 99, 77, 15, CLAY, 0) + l('M85 137Q142 160 202 137', TEAL, 7))
object_card('teacup', saucer, cup, steam, base=210, span=118, top=AQUA)
object_card('teaspoon', at(139, 7, cup, .54),
            at(156, 132, r(-118, -10, 162, 20, SKY, 10) + e(70, 0, 50, 35, ICE)
               + l('M46 -11Q73 -30 95 -7', METAL, 6), angle=-28), span=108)
object_card('pancake', saucer, *(at(153, y, e(0, 0, 99, 36, CLAY) + e(0, -15, 99, 33, WOOD))
            for y in (156, 132, 108, 84)), p('M87 64Q130 42 209 61Q233 83 194 95V142'
            'Q179 159 176 133V100Q156 96 150 125Q139 134 132 114V89Q64 86 87 64Z', BROWN),
            p('M126 56L154 40L192 58L161 74Z', SUN), base=210, span=132)
object_card('cupcake', p('M80 112H240L215 207H105Z', PINK),
            pair(l('M108 130L121 192M134 130L141 192', RED, 7)),
            p('M84 139Q42 121 87 92Q74 64 115 61Q142 29 165 51Q214 43 213 77Q266 83 241 112'
              'Q235 152 191 132Q150 153 133 130Q108 149 84 139Z', WHITE),
            l('M104 106l12 -10M161 94l12 9M211 108l6 -8', ORANGE, 7),
            l('M128 78l10 2M188 79l4 -10M148 123l5 -6', BLUE, 6),
            c(159, 47, 21, RED), l('M160 33Q162 17 178 14', TEAL), c(151, 42, 5, WHITE, 0))


def kernel(x, y, color, scale=1):
    return at(x, y, p('M-17 9C-43 6 -35 -21 -14 -14C-11 -40 24 -31 15 -10'
                      'C38 -21 38 13 19 11C24 29 -13 29 -17 9Z', color)
              + l('M-9 -6L-4 1L7 -5', ORANGE, 6), scale)


object_card('popcorn', *(kernel(x, y, col) for x, y, col in [
            (155, 49, MILK), (121, 68, SUN), (195, 69, MILK), (86, 86, MILK),
            (139, 85, WHITE), (224, 91, SUN), (173, 95, MILK)]),
            p('M67 88H253L223 207H97Z', RED),
            *(p(f'M{160+i*36-9} 90h19L{167+i*23} 205h-15Z', WHITE, 0) for i in range(-2, 3)),
            r(60, 85, 200, 18, MILK), kernel(56, 33, MILK, .54), kernel(265, 44, MILK, .56))
leaves = pair(p('M159 87Q102 91 83 36Q133 36 159 87Z', GREEN))
object_card('pineapple', leaves, p('M161 90Q107 38 149 12Q164 36 164 51Q184 21 210 18L186 78Z', TEAL),
            r(95, 65, 130, 157, SUN, 58),
            pair(l('M110 92L219 164M98 129L200 199M101 176L157 214M143 72L223 125', ORANGE, 6)),
            l('M110 129Q108 103 133 89', MILK, 5), base=221)
object_card('strawberry', p('M162 214Q138 219 80 134Q29 33 155 54Q290 20 239 133Q186 211 162 214Z', RED),
            *(e(x, y, 4, 7, MILK, 0) for y, n in [(99, 6), (126, 5), (154, 4), (181, 2)]
              for x in range(160-12*(n-1), 160+12*n, 24)),
            l('M161 62Q158 36 179 23', TEAL, 12),
            p('M161 55Q112 12 99 47L128 58L97 75Q121 80 145 69L164 91L180 66L224 74L197 53'
              'L218 35Q194 20 161 55Z', GREEN), base=214, top=MINT)


def blueberry(x, y, angle):
    return at(x, y, c(0, 0, 56, COBALT) + c(-14, -14, 39, BLUE, 0)
              + p('M-14 -21L0 -38L8 -22L28 -19L14 -3L16 13L-4 7L-21 16L-18 -7L-35 -17Z', NAVY)
              + l('M-39 -29L-32 -35', ICE, 6), angle=angle)


object_card('blueberry', leaves, blueberry(110, 120, -34), blueberry(206, 113, 31), blueberry(168, 161, -21),
            base=213, span=107)
object_card('blackberry', at(-37, -18, leaves, 1.22), l('M158 81L173 21', TEAL, 8),
            *(c(x, y, 22, NAVY) + c(x-6, y-7, 7, LILAC, 0)
              for y, n in [(80, 3), (108, 4), (136, 5), (164, 4), (192, 3)]
              for x in range(160-15*(n-1), 160+15*n, 30)), base=214)


# 道路和交通
plane = (p('M140 100L84 27L120 26L208 96Z', RED),
         p('M42 117L23 49H55L93 98H224Q267 97 292 132Q293 154 62 145Q30 141 42 117Z', WHITE),
         p('M144 129L84 205H124L210 129Z', RED),
         *(c(x, 116, 8, SKY) for x in (87, 115, 143, 171, 199)),
         p('M232 100Q258 101 270 113H230Z', AQUA))
card('airport', cloud(55, 60), meadow(), r(-5, 169, 340, 85, METAL),
     l('M23 207H78M120 207H181M221 207H288', WHITE, 8), r(55, 90, 39, 78, WHITE),
     p('M52 114L31 62H117L96 114Z', AQUA), l('M74 36V64M43 87H106M73 67V108'),
     r(26, 56, 96, 14, RED), r(115, 131, 170, 40, SKY),
     *(l(f'M{x} 133V167') for x in range(132, 280, 28)), r(106, 122, 189, 12, WHITE),
     at(130, 36, ''.join(plane), .51, -18), top=SKY)
card('airplane', cloud(290, 164), cloud(85, 213, 1.2), cloud(122, 60),
     at(-19, 46, ''.join(plane), 1, -16), top=BLUE, bottom=SKY)
rails = (p('M0 240L134 103H183L320 240Z', METAL, 0)
         + ''.join(l(f'M{266-y} {y}H{54+y}', BROWN, (y-78)//8) for y in (114, 131, 151, 181, 219))
         + pair(l('M54 245L145 101', INK, 10) + l('M57 245L147 101', WHITE, 4)))
card('railway', sun(97, 56, 21), cloud(242, 67), p('M0 115L51 63L153 107L229 59L320 114V240H0Z', GREEN, 0),
     rails, r(49, 48, 10, 102, METAL), r(34, 29, 40, 72, NAVY, 17),
     c(54, 48, 11, RED), c(54, 80, 11, DARK), top=SKY)
road = p('M-20 244L101 104H150L239 244Z', METAL) + l('M124 108L122 131M121 153L119 212', WHITE, 7)
tree = (l('M0 0V-55', BROWN, 15) + c(0, -69, 41, TEAL)
        + c(-5, -92, 32, GREEN) + l('M-20 -100L-14 -107', LIME, 6))
field = p('M0 115Q134 80 320 101V240H0Z', LIME, 0)
card('roadside', cloud(69, 46), field, road, at(33, 146, tree, .91), at(276, 176, tree),
     l('M198 170V85', NAVY, 10), p('M156 89V56H219L244 73L219 89Z', SUN),
     *(ring(7, x, y, e(0, 10, 5, 7, SUN, 0)) + c(x, y, 7, CLAY, 0)
       for x, y in [(253, 215), (288, 196), (31, 197)]), top=SKY)
wheel = c(0, 0, 42, INK) + c(0, 0, 28, ICE) + c(0, 0, 13, METAL)
object_card('motorbike', pair(at(65, 157, wheel)), l('M68 151L106 105H212L150 169Z', BROWN, 13),
            p('M40 83L131 101Q176 43 216 97L173 145H114Q97 106 40 108Z', RED),
            r(54, 78, 92, 18, NAVY, 9), r(116, 122, 56, 51, METAL, 16),
            l('M131 139H158M131 151H158'), l('M255 157L196 44H166', INK, 12),
            c(225, 72, 19, SUN), span=137, base=202)
object_card('wheelchair', l('M66 35H91L125 135H206L231 182H265', INK, 13),
            r(87, 39, 28, 95, BLUE), r(98, 107, 116, 29, BLUE), c(215, 190, 20, NAVY),
            c(215, 190, 9, SKY), c(111, 147, 64, INK), c(111, 147, 50, ICE),
            ring(10, 111, 147, l('M0 0V50', METAL, 3)), c(111, 147, 13, BLUE), base=212, span=122)
card('crosswalk', field, r(-5, 80, 330, 168, METAL, 0), cloud(56, 42), at(260, 78, tree, .61),
     l('M47 83V23', INK, 9), r(31, 9, 32, 58, NAVY, 9), c(47, 25, 9, DARK), c(47, 50, 9, LIME),
     *(p(f'M{88+i*26} 89h16L{48+i*45} 234h-29Z', WHITE, 0) for i in range(6)), top=SKY)
card('sidewalk', cloud(123, 44), field, road, p('M164 105H193L343 240H243Z', ICE),
     l('M175 124L210 123M194 155L246 151M216 196L288 189', METAL), at(267, 144, tree),
     at(220, 114, tree, .56), at(31, 140, tree, .74), top=SKY)
card('footbridge', cloud(80, 70), sun(237, 42, 16), water(141, AQUA), at(37, 153, tree),
     pair(p('M-10 141Q116 133 30 212L0 217Z', LIME)),
     *(l(f'M{x} {74+(x-160)**2//300}v55', BROWN, 9) for x in range(40, 281, 40)),
     l('M15 141Q160 3 305 141', CLAY, 11),
     p('M10 192Q160 55 310 192V217Q160 86 10 217Z', WOOD), top=SKY)
card('spaceship', stars(), c(45, 176, 29, ORANGE, 0), e(45, 176, 48, 9, None, SUN),
     at(158, 113, pair(p('M-28 12Q-63 31 -63 92L-17 71Z', RED), 0)
        + p('M-18 73Q-28 107 0 130Q32 99 17 73Z', ORANGE)
        + p('M-33 70Q-56 -36 0 -104Q56 -36 33 70Z', WHITE)
        + p('M-29 -54Q-18 -83 0 -104Q20 -79 29 -54Z', RED)
        + c(0, -6, 25, BLUE) + c(-7, -13, 8, ICE, 0) + r(-36, 62, 72, 15, TEAL), angle=37),
     top=DARK, bottom=PURPLE)


if __name__ == '__main__':
    main()
