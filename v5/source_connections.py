"""Simulated GitHub installation backed exclusively by bundled sample files."""
from .engine import Engine, Store
from .providers import LocalProvider


HOST = 'github.com'
ORGANIZATION = 'atlas-sandbox'
AUTHORIZED_REPOSITORIES = frozenset({'billing-api', 'customer-web', 'orders-api'})
CONFIG_KEY = 'pilot_connection'


class FixtureInstallation(LocalProvider):
    def __init__(self, root, store):
        super().__init__(root)
        self.scope = f'simulated-github:{HOST}:{ORGANIZATION}'
        self.store = store

    def authorized(self):
        return [repo for repo in super().inventory() if repo.name in AUTHORIZED_REPOSITORIES]

    def inventory(self):
        connection = self.store.read(CONFIG_KEY) or {}
        selected = set(connection.get('repositories', []))
        return [repo for repo in self.authorized() if repo.name in selected]


class SourceConnections:
    def __init__(self, state, fixtures):
        self.store = Store(state)
        self.provider = FixtureInstallation(fixtures, self.store)
        self.engine = Engine(self.provider, self.store)
        self.engine.reconcile()

    def status(self):
        with self.store.lock:
            connection = self.store.read(CONFIG_KEY)
            authorized = self.provider.authorized()
            try:
                snapshot = self.store.snapshot()
                indexed = snapshot['repositories']
                checked_at = snapshot['createdAt'] if connection else None
                state = 'indexed' if connection else 'disconnected'
            except RuntimeError:
                indexed, checked_at, state = [], None, 'failed'
            coverage = {row['name']: row['status'] for row in indexed}
            selected = set(connection['repositories']) if connection else set()
            if state == 'indexed' and any(coverage.get(name) != 'INDEXED' for name in selected):
                state = 'partial'
            return {
                'mode': 'simulated', 'host': HOST, 'organization': ORGANIZATION,
                'connection': connection, 'status': state, 'checkedAt': checked_at,
                'repositories': [
                    {'name': repo.name, 'selected': repo.name in selected,
                     'status': coverage.get(repo.name, 'NOT_SELECTED')}
                    for repo in authorized
                ],
            }

    def update(self, payload):
        if not isinstance(payload, dict):
            raise ValueError('Expected a connection object.')
        with self.store.lock:
            connection = self._validated_connection(payload)
            # Withdraw the old publication before changing scope or starting a scan.
            with self.store.connect() as db:
                self.store.put(db, 'health', {'ok': False})
                self.store.put(db, CONFIG_KEY, connection)
            try:
                self.engine.reconcile()
            except Exception:
                return self.status()
            return self.status()

    def _validated_connection(self, payload):
        if payload == {'action': 'disconnect'}:
            return None
        fields = {'action', 'host', 'organization', 'repositories'}
        if set(payload) != fields or payload['action'] != 'connect':
            raise ValueError('Expected a connection update or disconnect.')
        if payload['host'] != HOST or payload['organization'] != ORGANIZATION:
            raise ValueError(f'The simulated installation is available only for {HOST}/{ORGANIZATION}.')
        names = payload['repositories']
        if not isinstance(names, list) or not names or any(not isinstance(name, str) for name in names):
            raise ValueError('Select at least one authorized repository.')
        allowed = {repo.name for repo in self.provider.authorized()}
        if len(names) != len(set(names)) or not set(names) <= allowed:
            raise ValueError('Select distinct repositories from the installation inventory.')
        return {'host': HOST, 'organization': ORGANIZATION, 'repositories': sorted(names)}
