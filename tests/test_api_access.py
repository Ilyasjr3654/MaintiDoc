"""HTTP access tests run once FastAPI is available; no model weights required."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
import pytest
pytest.importorskip('fastapi')
from fastapi.testclient import TestClient
from acces import User
import api


def test_forbidden_original_and_image_never_reach_object_store(monkeypatch):
    class Meta:
        def get(self, key): return {'document_id':'batterie_schema','groupes_acces':['techniciens_batterie']}
    class Objects:
        def get(self,key): raise AssertionError('Forbidden object was fetched')
    monkeypatch.setattr(api,'runtime',lambda:(None,Meta(),Objects()))
    api.app.dependency_overrides[api.identity]=lambda:User('tech_recharge',('techniciens_recharge',))
    try:
        client=TestClient(api.app)
        assert client.get('/elements/batterie_schema_p001_page/image').status_code==403
        assert client.get('/elements/batterie_schema_p001_page/document').status_code==403
    finally: api.app.dependency_overrides.clear()
