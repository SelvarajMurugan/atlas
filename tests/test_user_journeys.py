import tempfile
from pathlib import Path
import unittest
import json
from v5.account import github_scope
from v5.engine import Engine,Store,project
from v5.flows import describe
from v5.providers import LocalProvider


class UserJourneys(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder=Path(tmp.name)

    def test_github_user_grant_intersection(self):
        class Fake:
            def request(self,method,path,token):
                if path=='/user':return dict(login='alex',id=12)
                if path.startswith('/user/installations?'):
                    return dict(total_count=1,installations=[dict(id=45,account=dict(type='Organization',login='north'))])
                if path.startswith('/user/installations/45/repositories?'):
                    return dict(total_count=3,repositories=[dict(id=i,owner={'login':'north'},permissions={'pull':i!=2}) for i in [1,2,3]])
                raise AssertionError
        file=self.folder/'fixture'
        file.write_text('sample-value-only')
        cfg=dict(id=12,tokenFile=str(file))
        scopes={'north':({'scope':'github:north:45:https://api.github.com:selected=1,2'},{'github:north:1','github:north:2'})}
        user,allowed=github_scope(cfg,scopes,Fake())
        self.assertEqual(user,'alex')
        self.assertEqual(allowed['north'][1],{'github:north:1'})
        with self.assertRaises(PermissionError):github_scope(dict(cfg,id=13),scopes,Fake())

    def test_request_contract_and_no_inaccessible_service(self):
        root=self.folder/'repos'
        (root/'client').mkdir(parents=True)
        (root/'server').mkdir()
        (root/'client/app.py').write_text('def submit(): return requests.post("https://other.invalid/pay")')
        op=dict(parameters=[{'in':'header','name':'X-Id','example':'private-value'}],
                requestBody={'content':{'application/json':{}}},security=[{'session':[]}],responses={'201':{'description':'done'}})
        schema={'openapi':'3.0.0','components':{'securitySchemes':{'session':{'type':'http','scheme':'bearer'}}},'paths':{'/pay':{'post':op}}}
        (root/'server/openapi.json').write_text(json.dumps(schema))
        snap=Engine(LocalProvider(root),Store(self.folder/'state.db')).reconcile()
        guide=describe(snap)['guide']
        self.assertEqual(len(guide['connections']),1)
        link=guide['connections'][0]
        self.assertEqual(link['caller']['method'],'submit')
        self.assertEqual(link['contract'],dict(headers=['X-Id'],bearer=True,jsonBody=True,responses=['201']))
        self.assertNotIn('private-value',json.dumps(snap))
        self.assertEqual(describe(project(snap,['local:client']))['guide']['connections'],[])
        (root/'server/api.py').write_text('@app.post("/pay")\ndef pay(): pass')
        combined=Engine(LocalProvider(root),Store(self.folder/'state.db')).reconcile()
        edge=describe(combined)['guide']['connections'][0]
        self.assertEqual(edge['target']['method'],'pay')
        self.assertEqual(edge['contractEvidence']['path'],'openapi.json')
        self.assertEqual(edge['contract']['responses'],['201'])
