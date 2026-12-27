from html.parser import HTMLParser
from urllib.parse import urljoin

from django.urls import reverse


class _NextHomePage(HTMLParser):
    href = ''

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == 'a' and attrs.get('rel') == 'next':
            self.href = attrs['href']


def next_home_url(response):
    parser = _NextHomePage()
    parser.feed(response.content.decode())
    return urljoin(response.wsgi_request.get_full_path(), parser.href) if parser.href else ''


def home_pages(test_case, *, area=None):
    url = reverse('home')
    params = {'area': area} if area else {}
    seen = set()
    while url:
        test_case.assertNotIn(url, seen, '首页翻页链接形成循环')
        seen.add(url)
        response = test_case.client.get(url, params)
        test_case.assertEqual(response.status_code, 200, url)
        yield response
        url = next_home_url(response)
        params = {}


def assert_home_contains(test_case, *fragments, area=None):
    pages = [response.content.decode() for response in home_pages(test_case, area=area)]
    for fragment in fragments:
        test_case.assertEqual(sum(page.count(fragment) for page in pages), 1, fragment)
