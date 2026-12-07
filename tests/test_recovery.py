import tempfile
from pathlib import Path
import os
import unittest
from cryptography.exceptions import InvalidTag
from v5.recovery import backup,restore
from v5.engine import Engine,Store
from v5.providers import LocalProvider


class Recovery(unittest.TestCase):
    def test_authenticated_restore_stays_offline(self):
        with tempfile.TemporaryDirectory() as folder:
            directory=Path(folder)
            root=directory/'src'
            repo=root/'payments'
            repo.mkdir(parents=True)
            (repo/'api.py').write_text('@app.get("/pay")\ndef pay(): pass')
            provider=LocalProvider(root)
            state=Store(directory/'live.db')
            baseline=Engine(provider,state).reconcile()
            key=os.urandom(32)
            archive=directory/'archive'
            destination=directory/'restored.db'
            backup(state.path,archive,key)
            self.assertNotIn(b'payments',archive.read_bytes())
            with self.assertRaises(FileExistsError):backup(state.path,archive,key)
            with self.assertRaises(PermissionError):restore(archive,destination,key,'different')
            with self.assertRaises(InvalidTag):restore(archive,destination,os.urandom(32),provider.scope)
            self.assertFalse(destination.exists())
            restore(archive,destination,key,provider.scope)
            with self.assertRaises(FileExistsError):restore(archive,destination,key,provider.scope)
            new=Store(destination)
            with self.assertRaises(RuntimeError):new.snapshot()
            self.assertIsNone(new.read('snapshot'))
            self.assertEqual(Engine(provider,new).reconcile()['version'],baseline['version'])
            raw=bytearray(archive.read_bytes())
            raw[-1]^=1
            archive.write_bytes(raw)
            with self.assertRaises(InvalidTag):restore(archive,directory/'invalid.db',key,provider.scope)
