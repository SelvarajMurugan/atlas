"""Anonymous discovery of public repositories on GitHub.com."""
import json
import re
from urllib.error import HTTPError, URLError
from urllib.request import HTTPRedirectHandler, ProxyHandler, Request, build_opener


ORG = re.compile(r'[A-Za-z0-9](?:[A-Za-z0-9-]{0,37}[A-Za-z0-9])?')
REPOSITORY = re.compile(r'[A-Za-z0-9_.-]{1,100}')
PAGE_SIZE = 25


class PublicLookupError(Exception):
    def __init__(self, status, message):
        super().__init__(message)
        self.status = status


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


def public_repositories(organization, page, opener=None):
    if not ORG.fullmatch(organization):
        raise PublicLookupError(400, 'Enter a GitHub organization name, such as github.')
    if not re.fullmatch(r'[1-9][0-9]{0,3}', page):
        raise PublicLookupError(400, 'The repository page is invalid.')
    organization = organization.lower()
    page_number = int(page)
    url = (
        f'https://api.github.com/orgs/{organization}/repos'
        f'?type=public&sort=full_name&direction=asc&per_page={PAGE_SIZE}&page={page_number}'
    )
    opener = opener or build_opener(ProxyHandler({}), NoRedirect())
    request = Request(url, headers={
        'Accept': 'application/vnd.github+json',
        'User-Agent': 'Engineering-Atlas-Public-Discovery',
    })
    try:
        with opener.open(request, timeout=8) as response:
            raw = response.read(1_000_001)
            if len(raw) > 1_000_000:
                raise ValueError('Unexpected response size')
            rows = json.loads(raw)
            link = response.headers.get('Link', '')
    except HTTPError as error:
        code = error.code
        remaining = error.headers.get('X-RateLimit-Remaining')
        retry = error.headers.get('Retry-After')
        error.close()
        if code == 404:
            raise PublicLookupError(
                404, 'GitHub did not find an organization visible to this public lookup. Check the name or see Private repository access.'
            ) from None
        if code == 429 or code == 403 and (remaining == '0' or retry):
            raise PublicLookupError(429, 'GitHub is limiting anonymous requests. Try again later.') from None
        raise PublicLookupError(502, 'GitHub could not complete the public lookup.') from None
    except (URLError, OSError, ValueError, RecursionError):
        raise PublicLookupError(502, 'Atlas could not reach GitHub or read its response. Try again later.') from None
    if not isinstance(rows, list) or len(rows) > PAGE_SIZE:
        raise PublicLookupError(502, 'GitHub returned an unexpected repository list.')

    repositories = []
    for row in rows:
        if not isinstance(row, dict) or row.get('private') is not False or row.get('visibility') != 'public':
            continue
        owner, name = row.get('owner'), row.get('name')
        if not isinstance(owner, dict) or not isinstance(owner.get('login'), str):
            continue
        if owner['login'].lower() != organization or not isinstance(name, str) or not REPOSITORY.fullmatch(name) or name in {'.', '..'}:
            continue
        repositories.append({
            'name': name,
            'url': f'https://github.com/{organization}/{name}',
            'description': str(row.get('description') or '')[:280],
            'language': str(row.get('language') or '')[:50],
            'archived': row.get('archived') is True,
        })
    # Only the relation is used. The next request is rebuilt against the fixed API host.
    has_next = re.search(r';\s*rel="next"(?:\s*[,;]|\s*$)', link) is not None
    return {
        'organization': organization, 'page': page_number,
        'repositories': repositories, 'hasNext': has_next and page_number < 9999,
    }
