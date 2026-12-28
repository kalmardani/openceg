import io,json,tempfile,unittest
from pathlib import Path
from openceg.registry_index import import_snapshot,search

class RegistryIndexTest(unittest.TestCase):
    def sample(self,rows=None,**kwargs):
        rows=rows if rows is not None else [{"registration_number":"01-09-123456","name":"Fiktív Próba Kft.","status":"minta"}]
        m=dict(format="openceg-registry/1",source_name="Fiktív teszt",source_url="https://example.org/data",license="CC-BY-4.0",coverage="full",as_of="2026-12-01",count=len(rows));m.update(kwargs)
        return io.BytesIO(("\n".join(json.dumps(x,ensure_ascii=False) for x in [m]+rows)+"\n").encode())
    def test_import_search_and_refresh(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"db"
            self.assertEqual(import_snapshot(self.sample(),p)["count"],1)
            self.assertEqual(search("proba",p)["entries"][0]["name"],"Fiktív Próba Kft.")
            with self.assertRaises(ValueError):import_snapshot(self.sample(count=2),p)
            self.assertEqual(search("proba",p)["metadata"]["count"],1)
            with self.assertRaises(ValueError):import_snapshot(self.sample(as_of="2026-01-01"),p)
            with self.assertRaises(ValueError):import_snapshot(self.sample(coverage="partial"),p)
            with self.assertRaises(ValueError):import_snapshot(self.sample(rows=[{"registration_number":"01-09-123456","name":"Fiktív","personal_id":"x"}]),p)
            import_snapshot(self.sample(rows=[{"registration_number":"01-09-123457","name":"Fiktív Másik Kft."}],as_of="2026-12-02"),p)
            self.assertEqual(search("proba",p)["entries"],[])
            self.assertEqual(len(search("masik",p)["entries"]),1)
    def test_duplicate(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"db"; r={"registration_number":"01-09-123456","name":"Fiktív"}
            with self.assertRaises(ValueError):import_snapshot(self.sample(rows=[r,r]),p)
            self.assertIsNone(search("Fiktív",p)["metadata"])
