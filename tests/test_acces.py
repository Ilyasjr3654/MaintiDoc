"""Automatic access tests; model/download-free tests plus real Qdrant integration."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))

import pytest
from acces import User, AccessDenied, require_access, authenticate
from recherche import Search

BAT = User('tech_batterie', ('techniciens_batterie',))
REC = User('tech_recharge', ('techniciens_recharge',))
BAT_ROW = {'element_id': 'batterie_schema_p001_page', 'document_id': 'batterie_schema',
           'page': 1, 'groupes_acces': ['techniciens_batterie', 'responsables']}


def test_recharge_cannot_open_battery_page():
    with pytest.raises(AccessDenied):
        require_access(REC, BAT_ROW)


def test_recharge_cannot_open_battery_figure():
    with pytest.raises(AccessDenied):
        require_access(REC, dict(BAT_ROW, type_element='figure', asset_key='assets/hidden.png'))


def test_empty_groups_are_denied_even_for_existing_element():
    with pytest.raises(AccessDenied):
        require_access(User('anonymous', ()), BAT_ROW)


def test_unknown_or_blank_token_cannot_authenticate(monkeypatch, tmp_path):
    config = tmp_path / 'users.yaml'
    config.write_text('users:\n  user:\n    token_env: TEST_L2_TOKEN\n    groups: [techniciens_batterie]\n')
    monkeypatch.setenv('TEST_L2_TOKEN', 'local-test-token')
    for token in ['', 'wrong-token']:
        with pytest.raises(AccessDenied):
            authenticate(token, config)
    assert authenticate('local-test-token', config).groups == ('techniciens_batterie',)


def test_search_fails_closed_if_adapter_returns_forbidden_document():
    class Encoder:
        def encode_text(self, texts): return [[1.0, 0.0]]
    class BadAdapter:
        def search(self, vector, user, **kwargs): return [BAT_ROW]
    with pytest.raises(AccessDenied):
        Search(Encoder(), BadAdapter()).run('Trouver batterie_schema', REC, mode='text')


def test_authorized_battery_user_and_responsable_can_open():
    require_access(BAT, BAT_ROW)
    require_access(User('responsable', ('responsables',)), BAT_ROW)


def test_qdrant_filters_before_topk_for_direct_target():
    q = pytest.importorskip('qdrant_client')
    from indexation import Store
    client = q.QdrantClient(':memory:')
    store = Store(client)
    store.create(2, 2)
    recharge_row = dict(BAT_ROW, element_id='recharge_schema_p001_page',
                        document_id='recharge_schema', groupes_acces=['techniciens_recharge'])
    for visual in [False, True]:
        store.upsert([BAT_ROW, recharge_row], [[1.,0.], [0.,1.]], visual=visual)
        results = store.search([1.,0.], REC, visual=visual)
        assert [r['document_id'] for r in results] == ['recharge_schema']
    client.close()
