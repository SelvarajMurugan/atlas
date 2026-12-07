"""Derive the service map exclusively from visible evidence, never from guessed hosts."""
from collections import defaultdict


def guide(view):
    nodes={n['id']:n for n in view['nodes']}
    by_repo=defaultdict(list)
    symbols=defaultdict(list)
    for n in nodes.values():
        by_repo[n['repoId']].append(n)
    for e in view['edges']:
        if e['type']=='HAS_FACT':symbols[e['target']].append(nodes[e['source']]['label'])
        elif e['type']=='POTENTIAL_HANDLER':symbols[e['source']].append(nodes[e['target']]['label'])
    def anchor(n):
        ev=n.get('evidence',{})
        return dict(id=n['id'],repo=n['repoId'],label=n['label'],file=ev.get('path'),line=ev.get('line'),
                    method=symbols[n['id']][0] if len(symbols[n['id']])==1 else None)
    inventory=[]
    for repo in view['repositories']:
        items=by_repo[repo['id']]
        kinds={n['kind'] for n in items}
        roles=[]
        routes=[anchor(n) for n in items if n['kind']=='UI_ROUTE']
        if routes:roles.append('Web UI')
        elif set(repo.get('frameworks',[]))&{'React','Angular','Vue'}:roles.append('Possible UI')
        if 'ENDPOINT' in kinds:roles.append('API')
        if 'EVENT_CONSUMER' in kinds:roles.append('Event consumer')
        if 'EVENT_PUBLISH' in kinds:roles.append('Publisher')
        if 'DATA_RESOURCE' in kinds:roles.append('Data')
        if not roles and 'HTTP_CALL' in kinds:roles.append('HTTP client')
        inventory.append(dict(id=repo['id'],name=repo['name'],roles=roles or ['Unclassified'],routes=routes))
    connections=[]
    for edge in view['edges']:
        if edge['type'] not in ('POTENTIAL_HTTP_CALL','POTENTIAL_EVENT_DELIVERY'):continue
        caller,target=nodes[edge['source']],nodes[edge['target']]
        connections.append(dict(id=edge['id'],caller=anchor(caller),target=anchor(target),
            kind='HTTP' if caller['kind']=='HTTP_CALL' else 'Event',verb=caller.get('verb'),path=caller.get('path'),
            contract=target.get('contract'),contractEvidence=target.get('contractEvidence') or (target.get('evidence') if target.get('contract') else None),status='Candidate'))
    return dict(services=inventory,connections=connections)
