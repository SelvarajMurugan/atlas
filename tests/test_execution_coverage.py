import copy
import tempfile
import unittest
from pathlib import Path

from v5.analyzers import py_analyze
from v5.engine import Engine, Store, project
from v5.execution import SyntheticExecution
from v5.providers import LocalProvider, ROOT


class ExecutionCoverageTests(unittest.TestCase):
    def setUp(self):
        self.replay = SyntheticExecution(ROOT / 'v5/fixtures')
        self.snapshot = {
            'mode': 'SYNTHETIC',
            'repositories': [
                {'id': 'local:' + repo} for repo in sorted({key[0] for key in self.replay.fixture_hashes})
            ],
            'nodes': [
                {'kind': 'FILE', 'repoId': 'local:' + repo,
                 'evidence': {'path': path, 'sha256': sha}}
                for (repo, path), sha in self.replay.fixture_hashes.items()
            ],
        }

    def test_phase_order_and_mode(self):
        scenarios = {item['id']: item for item in self.replay.scenarios(self.snapshot)}
        self.assertEqual(set(scenarios), {'success', 'error', 'async'})
        self.assertEqual([f['kind'] for f in scenarios['async']['frames']],
                         ['REQUEST', 'ASYNC', 'RESPONSE', 'ASYNC'])
        self.assertTrue(all(frame['status'] == 'ILLUSTRATIVE'
                            for scenario in scenarios.values() for frame in scenario['frames']))
        self.assertEqual(self.replay.scenarios({**self.snapshot, 'mode': 'RESTRICTED_PILOT_METADATA'}), [])

    def test_stale_evidence_or_partial_scope_withdraws_scenarios(self):
        stale = copy.deepcopy(self.snapshot)
        for node in stale['nodes']:
            if node['repoId'] == 'local:orders-api':
                node['evidence']['sha256'] = '0' * 64
        self.assertEqual(self.replay.scenarios(stale), [])
        scoped = dict(self.snapshot, repositories=[{'id': 'local:orders-api'}])
        self.assertEqual(self.replay.scenarios(scoped), [])

    def test_malformed_http_target_preserves_other_python_facts(self):
        source = """@app.get('/orders')
def orders():
    requests.get('https://[')
    requests.get('https://example.test/items')
"""
        facts = py_analyze(source, '.py')
        self.assertIn('GET /orders', {fact['label'] for fact in facts})
        self.assertIn('GET /items', {fact['label'] for fact in facts})
        self.assertTrue(any(fact['status'] == 'UNRESOLVED' for fact in facts if 'status' in fact))

    def test_literal_kafka_candidates_evidence_ambiguity_and_scope(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            workspace = root / 'workspace'
            publisher = workspace / 'producer'
            subscriber = workspace / 'consumer'
            publisher.mkdir(parents=True)
            subscriber.mkdir()
            (publisher / 'Producer.java').write_text(
                'class Producer { KafkaTemplate<String,String> bus; '
                'void send() { bus.send("orders.created", "test"); } }', encoding='utf-8')
            consumer_source = (
                'class Consumer { @KafkaListener(topics="orders.created") '
                'void receive(String value) {} }'
            )
            (subscriber / 'Consumer.java').write_text(consumer_source, encoding='utf-8')
            engine = Engine(LocalProvider(workspace), Store(root / 'atlas.sqlite'))
            snapshot = engine.reconcile()
            edges = [edge for edge in snapshot['edges'] if edge['type'] == 'POTENTIAL_EVENT_DELIVERY']
            self.assertEqual(len(edges), 1)
            self.assertEqual(edges[0]['status'], 'CANDIDATE')
            self.assertEqual(len(edges[0]['evidence']), 2)
            self.assertNotIn(edges[0]['id'], {edge['id'] for edge in project(snapshot, ['local:producer'])['edges']})
            duplicate = workspace / 'another-consumer'
            duplicate.mkdir()
            (duplicate / 'Consumer.java').write_text(consumer_source, encoding='utf-8')
            ambiguous = engine.reconcile()
            self.assertNotIn('POTENTIAL_EVENT_DELIVERY', {edge['type'] for edge in ambiguous['edges']})
            self.assertIn('AMBIGUOUS', {warning['status'] for warning in ambiguous['warnings']})
