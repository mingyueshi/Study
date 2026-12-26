"""词族短文的情境图。复用复合词插图的手绘图形，按词基生成独立的 SVG。"""
import argparse
import json
from pathlib import Path
from xml.etree import ElementTree

from build_word_compound_art import (
    AQUA, BLUE, BROWN, CLAY, COBALT, GREEN, ICE, INK, JADE, LIME, METAL, MILK, MINT,
    NAVY, ORANGE, PINK, PURPLE, RED, SKY, SUN, TEAL, WHITE, WOOD,
    at, book_bag, c, cloud, e, group, l, p, r, ring, shadow, star, sun, sunflower_head, water,
)

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'static/words/readings'
ART = {}


def scene(name, *pieces, sky='#d3eef5', ground='#fef0d1'):
    if name in ART:
        raise ValueError(name)
    bg = r(0, 0, 320, 200, sky, 0, 0) + p('M0 153Q150 129 320 146V200H0Z', ground, 0)
    ART[name] = bg + '\n'.join(pieces)


# 校园与学习
paper = (r(0, 0, 148, 156, WHITE, 8) + r(18, 16, 112, 24, TEAL, 3, 0)
         + l('M22 60H118M22 81H104M22 102H118M22 123H84', METAL, 6))
pencil = (r(-13, -65, 26, 118, SUN) + p('M-13 53H13L0 85Z', MILK)
          + p('M-5 73H5L0 85Z', INK) + r(-13, -72, 26, 24, RED) + l('M-4 -37V42', ORANGE))
scene('write', shadow(145, 173, 111), at(51, 29, paper, .92, -7), at(226, 92, pencil, 1, 31),
      star(263, 132, 10, ORANGE), star(35, 56, 9, WHITE))
scene('spell', at(48, 16, paper, 1.03, 4), l('M208 120L263 170', INK, 25), l('M208 120L263 170', RED, 14),
      c(177, 87, 55, TEAL), c(177, 87, 45, ICE), l('M151 78H189M151 94H202', NAVY, 7),
      l('M152 110q6 -9 12 0t12 0t12 0', RED), star(270, 52, 9))
scene('speak', r(23, 102, 174, 98, WOOD), r(17, 93, 186, 21, CLAY),
      l('M86 91V66Q86 38 122 38', INK, 8), r(112, 25, 53, 26, NAVY, 12), c(154, 38, 18, METAL),
      r(210, 52, 82, 126, TEAL, 11), c(251, 133, 29, NAVY), c(251, 133, 13, SKY), c(251, 78, 12, MILK),
      l('M181 27l14 -9M185 40h15M181 53l13 8', ORANGE, 6))
scene('art', at(35, 23, r(0, 0, 246, 164, WHITE), 1, -2),
      p('M81 97L162 40L239 97L162 151Z', SUN), p('M211 97L265 58V136Z', RED),
      p('M162 40V151L239 97Z', METAL), p('M155 98H195L155 126Z', TEAL),
      *(c(x, 87, 14, WHITE, INK, 3) + c(x-4, 86, 6, INK, 0) + c(x, 81, 3, WHITE, 0) for x in (112, 141)),
      c(72, 76, 9, AQUA), c(88, 49, 6, AQUA), l('M58 152q12 -12 24 0t24 0', BLUE))
clock = c(0, 0, 37, MILK) + ring(12, 0, 0, l('M0 -27V-31', NAVY, 3))
scene('agree', r(24, 30, 272, 140, GREEN), l('M160 30V170M24 69H62V131H24M296 69H258V131H296', WHITE),
      c(160, 100, 26, None, WHITE), at(92, 101, clock + l('M0 -23V0', COBALT, 6)),
      at(228, 101, clock + l('M0 23V0L5 -16', RED, 6)))

# 家庭与生活
def bun(floppy=False):
    ear = at(36, -24, e(0, 0, 14, 36, WOOD), angle=-68) if floppy else e(17, -33, 14, 36, WOOD)
    return (e(-17, -33, 14, 36, WOOD) + ear + e(0, 0, 47, 38, WOOD)
            + e(-18, -9, 5, 6, BROWN, 0) + e(18, -9, 5, 6, BROWN, 0) + l('M-6 4L0 8L6 4', BROWN))


scene('bake', r(20, 53, 280, 127, METAL, 20), r(33, 66, 254, 101, MILK, 12),
      at(83, 118, bun(), .75, -9), at(158, 108, bun(floppy=True), .95), at(239, 113, bun(), .77, 12),
      l('M120 43q10 -6 0 -20M199 42q10 -7 0 -19', WHITE, 6))
scene('wash', l('M90 56Q110 -9 130 56', INK, 7), p('M84 49H136Q136 100 171 102V172H48V102Q84 100 84 49Z', SUN),
      c(112, 102, 18, RED, 0), c(89, 86, 7, RED, 0), c(126, 130, 6, RED, 0),
      p('M149 123H300L282 181H166Z', BLUE), e(224, 123, 76, 14, AQUA),
      *(c(x, y, size, ICE, TEAL, 3) for x, y, size in [(195, 107, 20), (229, 99, 26), (262, 113, 19), (266, 51, 12)]))
berry = (p('M-23 -9Q0 -32 23 -9Q22 13 0 28Q-22 13 -23 -9Z', RED)
         + p('M-16 -23L0 -17L16 -23L9 -10L0 -6L-9 -10Z', GREEN) + l('M-9 3h1M8 3h1M0 12h1', MILK))
scene('pack', at(-25, -5, book_bag(JADE, SUN), .86), r(157, 94, 141, 81, ORANGE, 17),
      r(165, 101, 125, 58, MILK, 12), at(190, 130, berry, .84, 11), at(231, 124, berry, .85, -7),
      at(269, 130, berry, .8, 22))
scene('paint', cloud(55, 37, .6), r(0, 89, 320, 21, WOOD), r(0, 145, 320, 21, WOOD),
      *(p(f'M{x} 178V69l19 -20l19 20V178Z', WOOD if x == 146 else BLUE) for x in range(14, 300, 44)),
      at(222, 75, r(-9, -74, 18, 92, RED) + r(-24, 0, 48, 48, MILK) + r(-24, 0, 48, 18, METAL), .94, 39),
      ground=MINT)
key = c(0, 0, 22, SUN) + c(0, 0, 9, WHITE) + p('M21 -7H91V16H79V6H68V14H55V6H21Z', SUN)
scene('lock', r(38, 16, 141, 168, METAL), r(53, 28, 111, 140, NAVY),
      p('M45 19L14 37V173L45 181Z', METAL), l('M60 131H158', METAL, 8),
      at(115, 81, p('M-14 27V4Q-38 -23 -14 -10Q-15 -42 6 -42Q22 -40 20 6V27Z', RED)
         + r(-17, 14, 39, 16, MILK), 1, 20),
      p('M67 94H149Q144 134 108 132Q72 131 67 94Z', ORANGE), r(65, 88, 86, 12, SUN),
      at(211, 78, key, 1.1, 47))

# 自然与动物
sprout = (l('M0 0Q-1 -21 4 -50', TEAL, 6) + p('M0 -20Q-37 -16 -42 -50Q-4 -49 0 -20Z', GREEN)
          + p('M2 -36Q4 -68 42 -72Q37 -37 2 -36Z', LIME))
pot = p('M-46 0H46L35 57H-35Z', CLAY) + r(-51, -7, 102, 19, ORANGE)
scene('rain', *(l(f'M{36+i*13} 152a{124-i*13} {124-i*13} 0 0 1 {248-i*26} 0', col, 14)
                for i, col in enumerate([RED, ORANGE, SUN, GREEN, BLUE, PURPLE])),
      cloud(39, 160, .95), cloud(272, 161), e(163, 176, 75, 9, AQUA, 0), ground=MINT)
print_mark = e(0, 0, 9, 7, COBALT, 0) + ''.join(c(x, -11, 3, COBALT, 0) for x in (-8, 0, 8))
scene('snow', cloud(124, 53, .85), e(219, 134, 53, 43, WHITE), c(219, 71, 36, WHITE),
      l('M184 97H253', RED, 14), r(193, 14, 52, 29, TEAL), r(180, 33, 78, 10, TEAL),
      c(207, 64, 4, INK), c(229, 64, 4, INK), p('M216 73L182 82L217 83Z', ORANGE),
      *(at(x, y, print_mark, s, a) for x, y, s, a in [(43, 178, 1.2, 29), (94, 159, 1, 24),
        (91, 123, .9, -20), (129, 101, .76, 20)]), ground=WHITE)
scene('plant', at(50, 123, sprout + p('M-35 0H35L26 60H-26Z', WHITE), .68),
      l('M88 112H124M110 100L124 112L110 124', TEAL, 7),
      at(220, 111, sprout, 1.26), r(147, 114, 150, 60, WOOD), r(139, 103, 166, 19, BROWN),
      l('M147 147H297M168 129V170M275 129V170', BROWN, 3), ground=MINT)
scene('light', c(158, 28, 20, MILK, 0), p('M68 48L320 57V112Z', MILK, 0), water(145), p('M32 169L55 50H88L104 169Z', WHITE),
      p('M44 111L49 81H92L96 111Z', RED), r(48, 36, 47, 29, SUN), p('M38 36L72 9L104 36Z', RED),
      p('M165 132H285L262 163H184Z', RED), r(194, 99, 60, 30, MILK), r(203, 105, 20, 17, BLUE), l('M239 97V73'),
      sky=NAVY)
scene('sun', r(21, 13, 278, 164, SKY), l('M160 13V170M21 94H295', WHITE, 8), sun(74, 58, 23),
      l('M208 165V62', TEAL, 9), at(210, 77, sunflower_head(), .75), at(208, 151, pot, .74))

# 科学与实验
def bridge(x, folded, coins):
    books = r(-64, 0, 28, 45, COBALT) + r(36, 0, 28, 45, COBALT)
    pages = l('M-58 8V36M-50 8V36M43 8V36M51 8V36', ICE, 3)
    paper = (p('M-70 -14H70' + 'l-10 14l-10 -14' * 7 + 'Z', WHITE, INK, 2)
             if folded else r(-68, -5, 136, 5, WHITE, 2, INK, 2))
    top = -14 if folded else -5
    stack = ''.join(r(-24, top-8*(i+1), 48, 8, SUN, 4, BROWN, 2) for i in range(coins))
    return at(x, 124, books + pages + paper + stack + e(0, top-8*coins, 23, 4, MILK, BROWN, 2))


wheel = c(0, 0, 15, NAVY) + c(0, 0, 6, MILK)
car = (r(-51, -17, 102, 31, RED, 10) + p('M-37 -17L-23 -44H9L34 -17Z', WHITE)
       + l('M-5 -42V-19') + at(-27, 13, wheel) + at(28, 13, wheel))
scene('strong', shadow(82, 170, 73), shadow(238, 170, 73), bridge(82, False, 4), bridge(238, True, 10),
      star(285, 36, 9, ORANGE), star(194, 55, 8))
scene('measure', p('M0 29L170 140H0Z', WOOD), at(100, 65, car, .88, 33),
      r(16, 147, 287, 33, SUN), *(l(f'M{30+13*i} 148v{19 if i%5 == 0 else 10}', INK, 3) for i in range(21)),
      l('M184 115H261M248 100L263 115L248 130', TEAL, 6))
bean = p('M-9 -11C0 -25 16 -12 9 -4Q4 0 9 9C14 22 -18 23 -9 -11Z', CLAY, BROWN, 3)
scene('count', *(r(14, y-21, 292, 42, MILK, 14, TEAL, 3) for y in (45, 100, 155)),
      *(at(34+28*i, y, bean, .83, 29 if i%2 else -29) for y in (45, 100, 155) for i in range(10)))
scene('observe', p('M9 115Q164 56 311 116Q170 251 9 115Z', GREEN),
      l('M5 120L292 119M150 120L199 161M96 121L133 162', TEAL, 5),
      p('M63 119Q90 84 172 100Q202 93 202 75Q233 55 239 81Q246 116 209 119Z', SUN),
      c(142, 75, 48, ORANGE), l('M123 115C74 43 171 11 174 75C172 116 118 103 127 74Q135 56 148 71', BROWN, 6),
      l('M211 72L207 46M231 70L245 48'), c(207, 45, 6, INK), c(245, 45, 6, INK), ground=MINT)
bowl = p('M-68 0H68Q65 90 0 90Q-65 90 -68 0Z', AQUA)
scene('predict', at(81, 76, bowl), at(240, 76, bowl),
      c(81, 136, 27, CLAY), l('M70 127l8 -5', MILK, 4),
      p('M188 64Q237 78 292 64Q278 99 240 99Q203 99 188 64Z', CLAY),
      l('M129 42H184M170 29L185 42L170 55', TEAL, 6))

# 运动与健康
track = r(0, 80, 320, 120, CLAY, 0, 0) + l('M0 100H320M0 158H320', WHITE)
scene('run', cloud(90, 52), track, at(164, 104, r(-17, -96, 34, 192, SUN, 16)
      + l('M0 -79V20', MILK, 6) + l('M-16 51H16M-16 68H16', TEAL, 7), 1, 52), l('M38 105H89M50 124H72', MILK, 6))
scene('swim', *(r(24*i, y, 24, 15, RED if i % 2 else MILK, 5, INK, 2)
                for i in range(14) for y in [17, 166]),
      e(157, 106, 80, 23, TEAL, 0), p('M100 104Q105 15 194 64Q210 79 214 104Z', RED),
      l('M123 78Q131 65 145 64', MILK, 6), l('M73 106Q94 92 116 106T162 106T208 106T254 106', ICE, 7),
      sky=AQUA, ground=JADE)
board = (l('M-63 1V16M63 1V16', INK, 9) + at(-63, 25, wheel) + at(63, 25, wheel)
         + p('M-126 -23Q-115 -3 -83 -5H83Q115 -3 126 -23Q133 -1 100 8H-100Q-133 -1 -126 -23Z', SUN))
scene('skate', shadow(y=168, rx=130), at(155, 91, board, 1, -14), star(106, 46, 12), star(236, 140, 9, ORANGE))
scene('finish', track, *(r(200+i*18, 80+j*18, 18, 18, INK if (i+j)%2 else WHITE, 0, 0)
                        for i in range(3) for j in range(7)),
      r(101, 14, 26, 31, METAL), at(114, 100, clock + l('M0 -21V0L21 8', RED, 6), 1.8))
scene('safe', l('M105 111L140 173H170L219 110', NAVY, 10), r(134, 165, 39, 16, ORANGE),
      p('M48 105Q65 20 145 25Q245 24 260 98L291 108Q275 128 214 115L174 113Q168 78 141 110L61 125Z', RED),
      l('M85 81L114 55M128 74L154 49M171 74L194 55', NAVY, 11), l('M196 92L244 98', MILK, 7))

# 发明与探索
scene('invent', at(90, 124, sprout, 1.23), at(90, 124, pot, .92),
      p('M222 34H258V66Q281 72 281 94V171H199V94Q199 72 222 66Z', ICE),
      r(207, 99, 66, 64, AQUA, 2, 0),
      l('M117 122Q149 5 229 20Q245 22 239 143', BROWN, 9),
      l('M117 122Q149 5 229 20Q245 22 239 143', MILK, 4))
scene('design', at(97, 115, car, 1.27), at(236, 97, wheel, 3.1),
      l('M161 124Q200 171 255 159M250 147L267 156L255 172', TEAL, 6))
scene('explore', p('M25 37L104 14L204 35L292 18V158L205 183L117 157L25 183Z', MILK),
      l('M104 17L117 157M204 35L205 181', WOOD, 3),
      p('M55 127Q34 68 93 65Q145 83 168 68C240 4 298 95 244 105Q203 151 164 125T55 127Z', LIME, TEAL),
      l('M68 112l12 -12M96 96l14 1M130 102l15 5M165 111l16 -3M198 97l11 -12', TEAL, 6),
      l('M220 63l26 25M245 62l-25 26', RED, 7), sky=AQUA, ground=SKY)
shell = (p('M-16 36Q-74 1 -39 -24Q-24 -39 -13 -32Q2 -49 13 -32Q30 -38 40 -22Q64 -5 16 36Z', PINK)
         + l('M-34 -13L-9 24M-13 -24L-4 24M12 -23L4 24M37 -12L10 24', CLAY, 3))
scene('collect', at(71, 108, shell, .92, 12), at(174, 84, shell, 1.08, -9), c(172, 71, 8, MILK, BROWN, 3),
      at(259, 137, shell, .74, 23), star(59, 46, 11), star(267, 66), sky=MILK, ground=WOOD)
wing = p('M0 0L-88 -30Q-85 -8 -66 -7Q-65 9 -43 12Q-41 27 0 28Z', MILK)
scene('imagine', cloud(69, 152), cloud(256, 178), at(115, 97, wing), group('translate(205 97) scale(-1 1)', wing),
      r(114, 78, 93, 75, SUN), p('M96 82L161 24L225 82Z', RED), r(129, 98, 26, 27, ICE),
      r(170, 102, 24, 51, TEAL), star(256, 43), star(89, 28), sky=SKY, ground=ICE)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args()
    source = json.loads((ROOT / 'content_sources/word-reading.json').read_text(encoding='utf8'))
    if ART.keys() != {item['base'] for item in source['passages']}:
        raise SystemExit('短文与情境图未一一对应')
    if not args.check:
        OUT.mkdir(parents=True, exist_ok=True)
    for key, image in ART.items():
        svg = ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 320 200" '
               'stroke-linejoin="round" stroke-linecap="round">\n' + image + '\n</svg>\n')
        ElementTree.fromstring(svg)
        path = OUT / f'{key}.svg'
        if args.check:
            if not path.is_file() or path.read_text(encoding='utf8') != svg:
                raise SystemExit(f'情境图需要同步 {path}')
        else:
            path.write_text(svg, encoding='utf8')
    if ART.keys() != {path.stem for path in OUT.glob('*.svg')}:
        raise SystemExit('请检查短文情境图目录')
    print(f'单词家族短文 · {len(ART)} 幅情境图')


if __name__ == '__main__':
    main()
