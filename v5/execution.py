"""Bounded synthetic playback. Source relationships never become runtime observations."""
from .providers import digest


SCENARIOS = (
    ('success', 'Successful order', (
        ('REQUEST', 'Customer web → Orders API', 'customer-web', 'src/orders.tsx'),
        ('REQUEST', 'Orders API → Fulfilment worker', 'orders-api', 'src/api.py'),
        ('REQUEST', 'Fulfilment worker → Billing API', 'fulfilment-worker', 'src/api.py'),
        ('RESPONSE', 'Billing API → Fulfilment worker', 'billing-api', 'src/Billing.java'),
        ('RESPONSE', 'Fulfilment worker → Orders API', 'fulfilment-worker', 'src/api.py'),
        ('RESPONSE', 'Orders API → Customer web', 'orders-api', 'src/api.py'),
    )),
    ('error', 'Downstream error', (
        ('REQUEST', 'Customer web → Orders API', 'customer-web', 'src/orders.tsx'),
        ('REQUEST', 'Orders API → Fulfilment worker', 'orders-api', 'src/api.py'),
        ('ERROR', 'Fulfilment worker → Orders API', 'fulfilment-worker', 'src/api.py'),
        ('ERROR', 'Orders API → Customer web', 'orders-api', 'src/api.py'),
    )),
    ('async', 'Asynchronous handoff', (
        ('REQUEST', 'Customer web → Orders API', 'customer-web', 'src/orders.tsx'),
        ('ASYNC', 'Orders API queues work for Fulfilment', 'orders-api', 'src/api.py'),
        ('RESPONSE', 'Orders API acknowledges the request', 'orders-api', 'src/api.py'),
        ('ASYNC', 'Fulfilment processes the queued work', 'fulfilment-worker', 'src/api.py'),
    )),
)


class SyntheticExecution:
    def __init__(self, fixture_root):
        files = {(repo, path) for _, _, frames in SCENARIOS for _, _, repo, path in frames}
        self.fixture_hashes = {
            key: digest((fixture_root / key[0] / key[1]).read_bytes()) for key in files
        }

    def scenarios(self, snapshot):
        if snapshot['mode'] != 'SYNTHETIC':
            return []
        indexed = {repo['id'] for repo in snapshot['repositories']}
        evidence = {
            (node['repoId'], node['evidence']['path']): node['evidence']
            for node in snapshot['nodes']
            if node['kind'] == 'FILE' and node['repoId'] in indexed and 'evidence' in node
        }
        results = []
        for scenario_id, title, definitions in SCENARIOS:
            frames = []
            for kind, label, repo, path in definitions:
                entry = evidence.get(('local:' + repo, path))
                if not entry or entry['sha256'] != self.fixture_hashes[(repo, path)]:
                    break
                frames.append({
                    'kind': kind, 'label': label, 'repository': repo, 'path': path,
                    'status': 'ILLUSTRATIVE', 'anchorSha256': entry['sha256'],
                })
            else:
                results.append({
                    'id': scenario_id, 'title': title, 'mode': 'SYNTHETIC_REPLAY',
                    'journey': 'Orders', 'frames': frames,
                })
        return results
