import json
import tempfile
import unittest
import os
from pathlib import Path
from unittest.mock import patch
from v5.engine import Engine,Store,project
from v5.providers import LocalProvider
from v5.insights import explore
from v5.workspace import action


class Closure(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder=Path(tmp.name)
        self.root=self.folder/'sources'
        for name,ddl in [('in','CREATE TABLE source.orders (order_id int, status text);'),
                         ('out','CREATE TABLE reports.summary (key_id int, state text);'),
                         ('job','INSERT INTO reports.summary (key_id, state) SELECT order_id, status FROM source.orders;')]:
            d=self.root/name
            d.mkdir(parents=True)
            (d/'m.sql').write_text(ddl)
        self.engine=Engine(LocalProvider(self.root),Store(self.folder/'state.sqlite'))
        self.view=self.engine.reconcile()

    def mappings(self,view):
        result=explore(view,dict(repository='local:in',direction='upstream'))
        return [r['label'] for r in result['relations'] if r['type']=='COLUMN_DEPENDENCY']

    def test_columns_require_visible_transformation_and_unique_tables(self):
        self.assertEqual(self.mappings(self.view),['source.orders.order_id → reports.summary.key_id','source.orders.status → reports.summary.state'])
        self.assertEqual(self.mappings(project(self.view,['local:in','local:out'])),[])
        (self.root/'out/dup.sql').write_text('CREATE TABLE reports.summary (other int);')
        self.assertEqual(self.mappings(self.engine.reconcile()),[])

    def test_no_assumptions_for_transformations(self):
        for stmt in ['INSERT INTO reports.summary (key_id) SELECT sum(order_id) FROM source.orders',
                     'INSERT INTO reports.summary (key_id) SELECT * FROM source.orders',
                     'INSERT INTO reports.summary (key_id,state) SELECT order_id FROM source.orders']:
            (self.root/'job/m.sql').write_text(stmt)
            self.assertEqual(self.mappings(self.engine.reconcile()),[])

    def test_otlp_replay_denied_stale_and_redacted(self):
        file=self.folder/'batch.json'
        cfg={'otlp':dict(path=str(file),environment='test',services={'in':'local:in','out':'local:out'})}
        def group(name,i):
            version=next(r['version'] for r in self.view['repositories'] if r['name']==name)
            fields={'service.name':name,'service.version':version,'deployment.environment.name':'test'}
            span=dict(traceId='a'*32,spanId=str(i)*16,parentSpanId='1'*16 if i==2 else '',
                startTimeUnixNano='1770000000000000000',endTimeUnixNano='1770000000050000000',
                status={'code':2},name='private-customer-reference')
            return {'resource':{'attributes':[{'key':k,'value':{'stringValue':v}} for k,v in fields.items()]},'scopeSpans':[{'spans':[span]}]}
        file.write_text(json.dumps({'resourceSpans':[group('in',1),group('out',2)]}))
        def run(v):return action(v,dict(version=v['version'],operation='runtime'),cfg)
        with patch.dict(os.environ,ATLAS_OTLP_APPROVED='no'):
            self.assertEqual(run(self.view)['mode'],'DISABLED')
        with patch.dict(os.environ,ATLAS_OTLP_APPROVED='yes'):
            result=run(self.view)
            self.assertEqual(result['mode'],'OTLP_EXPORT')
            self.assertEqual([f['kind'] for f in result['traces'][0]],['REQUEST','ERROR'])
            self.assertNotIn('private-customer-reference',json.dumps(result))
            self.assertFalse(run(project(self.view,['local:in']))['traces'])
            os.utime(file,(1,1))
            self.assertEqual(run(self.view)['mode'],'UNAVAILABLE')
