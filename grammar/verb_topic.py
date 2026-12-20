"""动词专题中共用的例句、照片、词卡、搭配与回看锚点。"""
import json
import re

from django.core.exceptions import ImproperlyConfigured
from django.urls import NoReverseMatch, reverse

from .word_overview import overview_row, prepare_extensions


class VerbTopic:
    def __init__(self, label, path, forms, pairs):
        self.label = label
        self.path = path
        self.folder = path.stem.replace('-', '_')
        self.forms = forms
        self.words = tuple(forms)
        self.pairs = pairs
        self.family = {form: key for key, variants in forms.items() for form in variants}
        # find out 和 found out 必须先于同前缀的 find 和 found 匹配。
        forms_by_length = sorted(self.family, key=len, reverse=True)
        pattern = '|'.join(map(re.escape, forms_by_length))
        self.verb = re.compile(rf"(?<![a-z])(?:{pattern})(?![a-z])", re.IGNORECASE)

    def require(self, condition, message):
        if not condition:
            raise ImproperlyConfigured(f'「{self.label}」专题数据异常：{message}')

    @staticmethod
    def text(value):
        return isinstance(value, str) and bool(value.strip())

    def fields(self, item, *keys):
        return isinstance(item, dict) and all(self.text(item.get(key)) for key in keys)

    def list(self, value, location, minimum=1):
        self.require(isinstance(value, list) and len(value) >= minimum and all(isinstance(item, dict) for item in value),
                     f'{location} 缺内容')
        return value

    def sentence(self, item, location):
        self.require(self.fields(item, 'word', 'zh') and isinstance(item.get('before'), str)
                     and isinstance(item.get('after'), str), f'{location}的例句不完整')
        sentence = item['before'] + item['word'] + item['after']
        form = item['word'].lower()
        matches = list(self.verb.finditer(sentence))
        self.require(sentence.isascii() and sentence == sentence.strip() and '  ' not in sentence
                     and len(matches) == 1 and matches[0].start() == len(item['before'])
                     and matches[0].group() == item['word'], f'{location}需高亮唯一的目标动词')
        return {**item, 'en': sentence, 'family': self.family[form]}

    def photos(self, manifest):
        self.require(isinstance(manifest, dict) and manifest, '缺少实景照片清单')
        photos = {}
        for key, item in manifest.items():
            self.require(self.text(key) and re.fullmatch('[a-z][a-z0-9-]*', key)
                         and self.fields(item, 'file', 'alt', 'caption', 'author', 'url', 'license', 'license_url')
                         and all(item[field].startswith('https://') for field in ('url', 'license_url')),
                         f'照片 {key} 缺少说明、出处或许可')
            self.require(item['file'] == f'{key}.jpg', f'照片 {key} 文件名错误')
            src = self.folder + '/photos/' + item['file']
            self.require((self.path.parents[1] / 'static' / src).is_file(), f'照片 {key} 不存在')
            photos[key] = {**item, 'src': src, 'id': key}
        return photos

    def photo(self, key, photos, location):
        self.require(self.text(key) and key in photos, f'{location}没有对应照片')
        return photos[key]

    def cards(self, items, photos):
        self.require(tuple(card.get('id') for card in self.list(items, '词卡')) == self.words, '词卡应与本课动词一一对应')
        cards = []
        for card in items:
            word = card['id']
            self.require(self.fields(card, 'label', 'rule', 'note') and self.fields(card.get('wrong'), 'bad', 'good')
                         and card['wrong']['bad'] != card['wrong']['good'], f'{word} 缺讲解或纠错')
            examples = [self.sentence(row, word) for row in self.list(card.get('examples'), word, 4)]
            self.require(tuple(ex['word'].lower() for ex in examples) == self.forms[word], f'{word} 词卡与例句不匹配')
            # 例如 put-on 只用于锚点、筛选和配色，显示、朗读用原形 put on。
            cards.append({**card, 'word': self.forms[word][0], 'examples': examples,
                          'photo': self.photo(card.get('photo'), photos, word),
                          'forms': list(zip(('原形', '第三人称单数', '过去式', '-ing'), self.forms[word]))})
        return cards

    def phrase(self, item):
        self.require(self.fields(item, 'id', 'en', 'zh') and item['id'] in self.words and item['en'].isascii()
                     and [self.family[form] for form in self.verb.findall(item['en'].lower())] == [item['id']], '搭配与动词不符')
        return item

    def load_pairs(self, items, photos):
        self.require(tuple(row.get('id') for row in self.list(items, '对照')) == tuple(self.pairs), '对照组锚点有缺失或重复')
        pairs = []
        for row in items:
            self.require(self.fields(row, 'label', 'title', 'tip'), '对照缺标题或提示')
            sides = []
            for key, word in zip(('a', 'b'), self.pairs[row['id']]):
                side = self.phrase(row.get(key))
                sentence = self.sentence(side.get('sentence'), row['label'])
                self.require(side['id'] == sentence['family'] == word
                             and self.verb.findall(side['en'].lower()) == [sentence['word'].lower()], '对照的词形与例句不符')
                sides.append({**side, 'sentence': sentence, 'photo': self.photo(side.get('photo'), photos, row['label'])})
            shared = sides[0]['photo'] if sides[0]['photo'] == sides[1]['photo'] else None
            pairs.append({**row, 'sides': sides, 'shared_photo': shared})
        return pairs

    def link(self, item, location):
        self.require(self.fields(item, 'route', 'label'), f'{location}的链接不完整')
        query = item.get('query', {})
        self.require(isinstance(query, dict)
                     and all(isinstance(key, str) and key and isinstance(value, str) and value for key, value in query.items())
                     and isinstance(item.get('anchor', ''), str), f'{location}的链接参数无效')
        try:
            url = reverse(item['route'], query=query)
        except NoReverseMatch as error:
            raise ImproperlyConfigured(f'「{self.label}」专题数据异常：{location}的路由不存在') from error
        if item.get('anchor'):
            url += '#' + item['anchor']
        return {**item, 'url': url}

    def prepare(self, data, photo_path, prepare_quiz):
        self.require(isinstance(data, dict), '主课格式有误')
        photos = self.photos(json.loads(photo_path.read_text(encoding='utf-8')))
        sources = self.list(data.get('sources'), '参考资料')
        self.require(all(self.fields(row, 'label', 'url') and row['url'].startswith('https://') for row in sources),
                     '参考资料需要标题和链接')
        phrases = [self.phrase(row) for row in self.list(data.get('phrases'), '常用说法')]
        self.require({item['id'] for item in phrases} == set(self.words)
                     and len({item['en'].lower() for item in phrases}) == len(phrases), '常用说法需覆盖本课动词且不重复')
        cards = self.cards(data.get('cards'), photos)
        overview = []
        for card in cards:
            word = card['id']
            example = next(phrase for phrase in phrases if phrase['id'] == word)
            pos = '短语动词' if ' ' in card['word'] else 'v. 动词'
            row = overview_row(card.get('overview'), card['word'], key=word, pos=pos, example=example)
            overview.append({**row, 'past': self.forms[word][2]})
        pairs = self.load_pairs(data.get('pairs'), photos)
        anchors = {f'word-{word}' for word in self.words} | {f'pair-{key}' for key in self.pairs}
        quiz = prepare_quiz(photos)
        self.require(all(q['target'] in anchors for q in quiz['questions']), '回看目标不存在')
        return {
            'words': {'cards': cards}, 'overview': overview,
            'extensions': prepare_extensions(data.get('extensions')),
            'pairs': {'items': pairs}, 'phrases': phrases, 'sources': sources, 'photos': photos, 'quiz': quiz,
            'links': [self.link(link, '相关学习') for link in self.list(data.get('links'), '相关学习')],
        }
