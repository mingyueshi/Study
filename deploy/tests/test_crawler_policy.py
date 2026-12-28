"""Regression cases for the simple case-insensitive UA entries in the Study map."""
from pathlib import Path
import re
import unittest


class StudyCrawlerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        text = (Path(__file__).resolve().parents[1] / 'nginx-baota.conf.example').read_text()
        block = text.split('map $http_user_agent $study_crawler {', 1)[1].split('\n}', 1)[0]
        cls.patterns = [re.compile(p, re.I) for p in re.findall(r'^\s*~\*(\S+)\s+1;', block, re.M)]
        cls.empty_blocked = '"" 1;' in block

    def blocked(self, agent):
        if not agent:
            return self.empty_blocked
        return any(pattern.search(agent) for pattern in self.patterns)

    def test_browser_and_device_names(self):
        for name in ('CUBOT X70', 'Cubot_KingKong', 'CUBOT-Note', 'CUBOT', 'Pixel 7',
                     'SogouMobileBrowser/6.0', 'SogouBrowser/2.1', 'YandexBrowser/24.1', 'Bothwell'):
            with self.subTest(name=name):
                self.assertFalse(self.blocked(f'Mozilla/5.0 (Linux; Android 13; {name}) '
                                              'AppleWebKit/537.36 Chrome/120.0 Mobile Safari/537.36'))

    def test_crawler_markers_still_win(self):
        for agent in ('Googlebot/2.1', 'bingbot/2.0', 'Baiduspider', 'gPtBoT/1.1', 'OAI-SearchBot',
                      'ChatGPT-User', 'ClaudeBot', 'Applebot', 'ElevenLabsCrawler', 'ReflectionBot',
                      'Meta-ExternalAgent', 'facebookexternalhit/1.1', 'SERankingBacklinksBot',
                      'YandexImages', 'Sogou web spider', 'HeadlessChrome/120', 'python-requests/2.28',
                      'Bytespider', 'MJ12bot', 'RiverBot', 'Scrapy', 'UnknownCrawler/0.1', '',
                      'Mozilla/5.0 (Linux; Android 13; CUBOT X70) Googlebot/2.1',
                      'Mozilla/5.0 (CUBOT) SomeOtherBot', 'Mozilla/5.0 SogouBrowser/6.0 GPTBot',
                      'Mozilla/5.0 (compatible; UptimeRobot/2.0)', 'SomeScraper/1', 'AdsBot-Google'):
            with self.subTest(agent=agent):
                self.assertTrue(self.blocked(agent))
