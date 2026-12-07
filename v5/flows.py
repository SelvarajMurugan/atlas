"""Generate bounded paths from the visible graph only. Never infer execution order."""
from collections import defaultdict
from .journey_map import guide

CROSS = {'POTENTIAL_HTTP_CALL': 'REQUEST', 'POTENTIAL_EVENT_DELIVERY': 'ASYNC'}
FOLLOW = set(CROSS) | {'POTENTIAL_HANDLER', 'HAS_FACT'}


def describe(view):
    nodes = {n['id']: n for n in view['nodes']}
    repos = {r['id']: r['name'] for r in view['repositories']}
    outgoing = defaultdict(list)
    architecture = []
    for edge in view['edges']:
        if edge['type'] not in FOLLOW:
            continue
        outgoing[edge['source']].append(edge)
        if edge['type'] in CROSS:
            a, b = nodes[edge['source']], nodes[edge['target']]
            architecture.append({'from': repos[a['repoId']], 'to': repos[b['repoId']],
                                 'kind': CROSS[edge['type']], 'label': a['label'],
                                 'source': a['id'], 'target': b['id']})
    sequences = []
    pending = [(e['source'], (), ()) for e in reversed(architecture)]
    truncated = len(pending) > 5000
    pending = pending[-5000:]
    walked = 0
    while pending and len(sequences) < 100 and walked < 5000:
        current, seen, frames = pending.pop()
        walked += 1
        next_edges = outgoing[current]
        if current in seen or len(seen) >= 24 or not next_edges:
            if frames:
                sequences.append({'id': 'path-' + str(len(sequences)),
                                  'title': 'Candidate · ' + frames[0]['label'] + ' · ' + str(len(frames)) + (' hop' if len(frames)==1 else ' hops'),
                                  'frames': frames, 'bounded': bool(next_edges)})
            continue
        for edge in reversed(next_edges):
            target = edge['target']
            path = frames
            if edge['type'] in CROSS:
                a, b = nodes[current], nodes[target]
                start, end = repos[a['repoId']], repos[b['repoId']]
                path += ({'kind': CROSS[edge['type']], 'label': f"{start} → {end} · {a['label']}",
                          'repository': start, 'path': a['evidence']['path'] + ':' + str(a['evidence']['line']),
                          'source': current, 'target': target, 'start': start, 'end': end},)
            if len(pending) < 5000:
                pending.append((target, seen + (current,), path))
            else:
                truncated = True
    return dict(view, guide=guide(view), architecture=architecture, candidatePaths=sequences,
                pathsLimited=truncated or bool(pending) or any(p['bounded'] for p in sequences))
