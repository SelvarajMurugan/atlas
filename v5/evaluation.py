"""Run a reproducible bilingual evaluation on bundled synthetic source only."""
import argparse
import json
import re
from pathlib import Path
from tempfile import TemporaryDirectory
from .engine import Engine,Store,project
from .providers import ROOT,LocalProvider
from .insights import explain
from .intelligence import ApprovedChatTransport,ROLES


def evaluate(snapshot,transport=None):
    cases=[]
    expected={'POST /orders','POST /fulfil','POST /billing/invoice','/orders'}
    by_label={j['label']:j['root'] for j in snapshot['journeys']}
    if not expected<=set(by_label):raise ValueError('Expected sample journeys missing')
    for label in sorted(expected):
        root=by_label[label]
        for role in sorted(ROLES):
            for language in ('en','ko'):
                body=dict(root=root,language=language,role=role)
                reference=explain(snapshot,body)
                response=explain(snapshot,body,transport) if transport else reference
                citations=set(response['citations'])
                checks=dict(root=root in citations,authorized=citations<=set(reference['citations']),
                            language=bool(re.search('[가-힣]' if language=='ko' else '[A-Za-z]',response['answer'])),
                            purpose=bool(response.get('purpose')),
                            mode=response['mode']==('AI_GENERATED_UNVERIFIED' if transport else 'DETERMINISTIC'))
                cases.append(dict(journey=label,role=role,language=language,checks=checks,passed=all(checks.values())))
    scoped=project(snapshot,['local:billing-api'])
    denied=explain(scoped,dict(root=by_label['POST /billing/invoice'],query='fulfil'),transport)
    return dict(mode='APPROVED_GATEWAY' if transport else 'LOCAL_RULES',cases=cases,
                passed=sum(c['passed'] for c in cases),total=len(cases),deniedSearchEmpty=not denied['citations'],
                humanQualityReview='PENDING')


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--approved-gateway',action='store_true')
    options=parser.parse_args()
    model=ApprovedChatTransport.from_environment() if options.approved_gateway else None
    if options.approved_gateway and model is None:parser.error('Approved gateway required')
    with TemporaryDirectory() as tmp:
        sample=Engine(LocalProvider(ROOT/'v5/fixtures'),Store(Path(tmp)/'sample.sqlite')).reconcile()
        result=evaluate(sample,model)
        print(json.dumps(result,ensure_ascii=False,indent=2))
        raise SystemExit(0 if result['passed']==result['total'] and result['deniedSearchEmpty'] else 1)
