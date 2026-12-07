"""Mock HTTPS boundary with real JWT signing, provider, and publication engine."""
import base64
import io
import json
import tempfile
import unittest
from pathlib import Path
from urllib.parse import urlsplit

from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import padding, rsa

from test_github_pilot import COMMIT, TREE, Fake
from github_pilot import Http, Pilot, app_jwt, git_blob_sha
from v5.engine import Engine, Store
from v5.providers import GitHubProvider


class GitHubTransportFixture:
    def __init__(self, public_key):
        self.public_key = public_key
        self.account = 'demo'
        self.fixture = Fake()
        self.fixture.raw = b'@app.get("/signin")\ndef sign_in(): pass\n# synthetic-source-marker\n'
        self.blob = git_blob_sha(self.fixture.raw)
        self.fixture.tree = [{
            'path': 'src/app.py', 'type': 'blob', 'mode': '100644',
            'size': len(self.fixture.raw), 'sha': self.blob,
        }]

    def open(self, request, timeout):
        address = urlsplit(request.full_url)
        assert (address.scheme, address.netloc) == ('https', 'api.github.test')
        assert timeout == 30
        path = address.path + ('?' + address.query if address.query else '')
        auth = request.get_header('Authorization').removeprefix('Bearer ')
        if path.startswith('/app/installations/'):
            header, payload, signature = auth.split('.')
            self.public_key.verify(
                base64.urlsafe_b64decode(signature + '=='),
                f'{header}.{payload}'.encode(),
                padding.PKCS1v15(), hashes.SHA256(),
            )
            claims = json.loads(base64.urlsafe_b64decode(payload + '=='))
            assert claims['iss'] == '42' and claims['exp'] - claims['iat'] == 600
        if path == '/app/installations/123':
            result = {'id': 123, 'account': {'login': self.account, 'type': 'Organization'},
                      'suspended_at': None}
        elif path == '/repos/demo/one/git/blobs/' + self.blob:
            assert auth == 'scope-[1]'
            result = {'sha': self.blob, 'size': len(self.fixture.raw), 'encoding': 'base64',
                      'content': base64.b64encode(self.fixture.raw).decode()}
        else:
            body = json.loads(request.data) if request.data else None
            if request.get_method() == 'POST':
                assert body['permissions'] == {'contents': 'read', 'metadata': 'read'}
            if path.startswith('/repos/'):
                assert auth == 'scope-[1]'
            result = self.fixture.request(request.get_method(), path, auth, body)
        return io.BytesIO(json.dumps(result).encode())


class GitHubConnectionE2E(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        root = Path(temporary.name)
        key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
        pem = root / 'test-app.pem'
        pem.write_bytes(key.private_bytes(
            serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8,
            serialization.NoEncryption(),
        ))
        http = Http('https://api.github.test')
        self.transport = GitHubTransportFixture(key.public_key())
        http.opener = self.transport
        pilot = Pilot(http, 'demo', '123', lambda: app_jwt('42', pem))
        self.store = Store(root / 'restricted.sqlite')
        self.engine = Engine(GitHubProvider(pilot, [1]), self.store, mode='RESTRICTED_PILOT_METADATA')

    def test_signed_installation_selected_source_publication_and_revocation(self):
        snapshot = self.engine.reconcile()
        self.assertEqual(snapshot['mode'], 'RESTRICTED_PILOT_METADATA')
        self.assertEqual([r['id'] for r in snapshot['repositories']], ['github:demo:1'])
        self.assertEqual(snapshot['repositories'][0]['version'], COMMIT)
        self.assertIn('GET /signin', {journey['label'] for journey in snapshot['journeys']})
        published = json.dumps(self.store.snapshot())
        self.assertNotIn('synthetic-source-marker', published)
        self.assertNotIn('scope-[1]', published)
        self.transport.fixture.rows.pop(0)
        self.engine.reconcile()
        self.assertEqual(self.store.snapshot()['nodes'], [])

    def test_wrong_installation_fails_before_token_and_withdraws_snapshot(self):
        self.engine.reconcile()
        self.transport.fixture.calls.clear()
        self.transport.account = 'different-org'
        self.transport.fixture.rows.clear()
        with self.assertRaisesRegex(RuntimeError, 'does not match'):
            self.engine.reconcile()
        self.assertEqual(self.transport.fixture.calls, [])
        with self.assertRaisesRegex(RuntimeError, 'unavailable'):
            self.store.snapshot()
