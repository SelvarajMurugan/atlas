import io
import json
import unittest
from email.message import Message
from urllib.error import HTTPError
from urllib.parse import parse_qs, urlsplit

from v5.public_github import PublicLookupError, public_repositories


class GitHubFixture:
    def __init__(self, status=200):
        self.status = status
        self.calls = []

    def open(self, request, timeout):
        self.calls.append(request)
        headers = Message()
        headers['Link'] = '<https://example.invalid/repos/next>; rel="next"'
        headers['X-RateLimit-Remaining'] = '0'
        if self.status != 200:
            raise HTTPError(request.full_url, self.status, 'mock', headers, io.BytesIO())
        public = {
            'name': 'sample', 'owner': {'login': 'GitHub'}, 'private': False,
            'visibility': 'public', 'html_url': 'https://example.invalid/fixture',
            'description': '<script>text only</script>', 'language': 'Python',
        }
        rows = [public, dict(public, name='secret', private=True),
                dict(public, name='other', owner={'login': 'other'})]
        response = io.BytesIO(json.dumps(rows).encode())
        response.headers = headers
        return response


class PublicGitHubTests(unittest.TestCase):
    def test_public_request_uses_fixed_origin_without_credentials(self):
        fixture = GitHubFixture()
        result = public_repositories('GitHub', '2', fixture)
        request = fixture.calls[0]
        address = urlsplit(request.full_url)
        self.assertEqual((address.scheme, address.netloc, address.path),
                         ('https', 'api.github.com', '/orgs/github/repos'))
        self.assertEqual(parse_qs(address.query)['type'], ['public'])
        self.assertEqual(parse_qs(address.query)['page'], ['2'])
        self.assertIsNone(request.get_header('Authorization'))
        self.assertEqual([repo['name'] for repo in result['repositories']], ['sample'])
        self.assertEqual(result['repositories'][0]['url'], 'https://github.com/github/sample')
        self.assertTrue(result['hasNext'])
        self.assertEqual(len(fixture.calls), 1)

    def test_bad_names_and_page_never_contact_provider(self):
        fixture = GitHubFixture()
        for organization, page in [('../github', '1'), ('https://github.com/github', '1'), ('github', '0')]:
            with self.subTest(organization=organization, page=page), self.assertRaises(PublicLookupError) as error:
                public_repositories(organization, page, fixture)
            self.assertEqual(error.exception.status, 400)
        self.assertEqual(fixture.calls, [])

    def test_handled_rate_limit_not_found_and_redirect(self):
        for upstream, local in [(403, 429), (404, 404), (302, 502)]:
            with self.subTest(upstream=upstream), self.assertRaises(PublicLookupError) as error:
                public_repositories('github', '1', GitHubFixture(upstream))
            self.assertEqual(error.exception.status, local)
