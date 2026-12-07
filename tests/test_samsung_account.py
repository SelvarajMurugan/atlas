import tempfile
import shutil
from pathlib import Path
import unittest
from v5.signin import SignInLab,evidence
from v5.providers import ROOT
from v5.runtime import normalize


class SamsungAccount(unittest.TestCase):
    def setUp(self):
        self.time=1
        self.lab=SignInLab(lambda:self.time)
        self.addCleanup(self.lab.close)

    def test_evidence_and_routes(self):
        doc=evidence()
        self.assertEqual(len(doc['sources']),23)
        self.assertEqual([r['path'] for r in doc['routes']],['/api/auth/signin','/internal/authenticate','/internal/token'])
        self.assertIn('onClick={handleSubmit}',doc['sources']['Sign In']['code'])
        self.assertIn('account.requiresMfa()',doc['sources']['IdentityService.authenticate']['code'])
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder)
            (root/'demo').mkdir()
            shutil.copy(ROOT/'demo/v4-snapshot.json',root/'demo')
            for name in ('sample-repositories','v4-fixtures'):
                shutil.copytree(ROOT/name,root/name)
            (root/'sample-repositories/demo-account-web/src/SignIn.tsx').write_text('changed')
            with self.assertRaises(ValueError):evidence(root)

    def test_success_retry_and_expiry(self):
        for scenario in ('success','retry'):
            run=self.lab.execute(dict(scenario=scenario))
            self.assertEqual((run['session'],run['audit'],run['code']),(True,1,200))
            kinds=[s['kind'] for s in run['steps']]
            self.assertEqual('RETRY' in kinds,scenario=='retry')
            self.assertIn('ASYNC',kinds)
        self.time+=301
        self.lab.execute({'scenario':'invalid'})
        self.assertEqual(self.lab.db.execute('SELECT count(*) FROM sessions').fetchone()[0],0)

    def test_invalid_has_no_success_side_effects(self):
        run=self.lab.execute(dict(scenario='invalid'))
        self.assertEqual((run['session'],run['audit'],run['code']),(False,0,401))
        self.assertFalse(any(s['target'] in ('Token service','Audit') for s in run['steps']))
        for bad in ({'password':'secret','scenario':'success'},{'scenario':'other'},{}):
            with self.assertRaises(ValueError):self.lab.execute(bad)

    def test_mfa_outcomes_and_replay(self):
        for decision,code in [('approve',200),('reject',401),('expire',410)]:
            request=self.lab.execute({'scenario':'mfa'})
            self.assertEqual((request['session'],request['audit'],request['code']),(False,0,202))
            payload=dict(challenge=request['challenge'],decision=decision)
            result=self.lab.execute(payload)
            self.assertEqual((result['session'],result['audit'],result['code']),(decision=='approve',int(decision=='approve'),code))
            with self.assertRaises(ValueError):self.lab.execute(payload)
        challenge=self.lab.execute({'scenario':'mfa'})['challenge']
        self.time+=121
        with self.assertRaises(ValueError):self.lab.execute(dict(challenge=challenge,decision='approve'))

    def test_single_trace_parent_chain(self):
        names=['web','bff','identity','token']
        routes=['GET /signin','POST /api/auth/signin','POST /internal/authenticate','POST /internal/token']
        view={'repositories':[dict(id=n,name=n,version='abc') for n in names],
              'nodes':[dict(repoId=n,kind='ENDPOINT',label=route) for n,route in zip(names,routes)]}
        profile={'hops':[{'from':names[i-1],'to':names[i],'operation':routes[i]} for i in range(1,4)]}
        rows=[dict(trace_id='100',span_id=str(i+1),parent_id=str(i),service=n,resource_name=routes[i],env='qa',
                   version='abc',start_timestamp='2026-01-01T00:00:00Z',end_timestamp='2026-01-01T00:00:01Z')
              for i,n in enumerate(names)]
        class Provider:
            def observations(self):return rows
        def match():return normalize(Provider(),view,{n:n for n in names},'qa',profile)['signin']
        self.assertEqual(match()['matchedTraces'],1)
        rows[3]['trace_id']='200'
        self.assertEqual(match()['matchedTraces'],0)
        rows[3].update(trace_id='100',parent_id='2')
        self.assertEqual(match()['matchedTraces'],0)
        rows[3].update(parent_id='3',version='wrong')
        self.assertEqual(match()['matchedTraces'],0)
        rows[3].update(version='abc',resource_name='POST /unmatched')
        self.assertEqual(match()['matchedTraces'],0)
