import tempfile
import unittest
from pathlib import Path

from v5.source_connections import SourceConnections


class SourceConnectionsTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.state = Path(self.temp.name) / 'connections.sqlite'
        self.fixtures = Path(self.temp.name) / 'fixtures'
        for name in ('orders-api', 'billing-api', 'unauthorized'):
            repo = self.fixtures / name
            repo.mkdir(parents=True)
            (repo / 'app.py').write_text(f'@app.get("/{name}")\ndef run(): pass\n', encoding='utf-8')
        self.sources = SourceConnections(self.state, self.fixtures)

    def connect(self, *repositories, host='github.com', organization='atlas-sandbox'):
        return self.sources.update({
            'action': 'connect', 'host': host, 'organization': organization,
            'repositories': list(repositories),
        })

    def test_selected_repositories_are_indexed_and_persisted(self):
        self.assertEqual(self.sources.status()['status'], 'disconnected')
        self.assertEqual(self.connect('orders-api')['status'], 'indexed')
        snapshot = self.sources.store.snapshot()
        self.assertEqual([repo['name'] for repo in snapshot['repositories']], ['orders-api'])
        self.assertIn('GET /orders-api', {journey['label'] for journey in snapshot['journeys']})
        restarted = SourceConnections(self.state, self.fixtures)
        self.assertEqual(restarted.status()['connection']['repositories'], ['orders-api'])

    def test_scope_change_and_disconnect_remove_old_publication(self):
        self.connect('orders-api', 'billing-api')
        self.connect('billing-api')
        snapshot = self.sources.store.snapshot()
        self.assertEqual({node['repoId'] for node in snapshot['nodes']}, {'local:billing-api'})
        self.assertEqual(self.sources.update({'action': 'disconnect'})['status'], 'disconnected')
        self.assertEqual(self.sources.store.snapshot()['repositories'], [])

    def test_invalid_scope_or_identity_preserves_existing_connection(self):
        self.connect('orders-api')
        for repos, identity in [
            (['unauthorized'], {}), ([], {}), (['orders-api', 'orders-api'], {}),
            (['orders-api'], {'host': 'other.example'}),
            (['orders-api'], {'organization': 'other-org'}),
        ]:
            with self.subTest(repos=repos, identity=identity), self.assertRaises(ValueError):
                self.connect(*repos, **identity)
        self.assertEqual(self.sources.status()['connection']['repositories'], ['orders-api'])

    def test_failed_reconciliation_withdraws_previous_snapshot(self):
        self.connect('orders-api')

        def fail_inventory():
            raise OSError('simulated fixture failure')

        self.sources.provider.inventory = fail_inventory
        self.assertEqual(self.connect('billing-api')['status'], 'failed')
        with self.assertRaises(RuntimeError):
            self.sources.store.snapshot()
