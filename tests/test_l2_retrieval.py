import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
import pytest
from recherche import rrf
from recherche.metrics import parse_expected, score_question
from ingestion import split_text, load_inventory


def test_rrf_uses_ranks_not_incomparable_raw_scores():
    a={'element_id':'a','score':1000}; b={'element_id':'b','score':.01}
    result=rrf([[a,b],[b]])
    assert [r['element_id'] for r in result] == ['b','a']


def test_duplicate_within_one_branch_cannot_boost_rank():
    assert len(rrf([[{'element_id':'a'},{'element_id':'a'}]])) == 1
    assert rrf([[{'element_id':'a'},{'element_id':'a'}]])[0]['score'] == pytest.approx(1/61)


def test_known_recall_and_mrr_ranks():
    ranking=[{'document_id':str(i),'page':1} for i in range(10)]
    assert score_question(ranking,{('4',1)}) == {'hit_at_5':True,'rr_at_10':.2,'access_ok':None}
    assert score_question(ranking,{('9',1)})['rr_at_10']==.1
    assert score_question(ranking,{('absent',1)})['rr_at_10']==0
    assert score_question([],set())['hit_at_5'] is None


def test_expected_multiple_pages_and_malformed_relevance():
    assert parse_expected('batterie_schema p.1;recharge_schema p.2') == {('batterie_schema',1),('recharge_schema',2)}
    with pytest.raises(ValueError): parse_expected('bad format')


def test_chunks_bounded_and_no_tail_loss():
    text='A'*1500+'\n\n'+'B'*800
    chunks=split_text(text)
    assert all(len(c)<=1200 for c in chunks)
    assert chunks[-1].endswith('B'*100)
    with pytest.raises(ValueError): split_text(text,100,100)


def test_corpus_matches_inventory_and_has_two_scans():
    root=Path(__file__).resolve().parents[1]
    rows=load_inventory(root/'corpus')
    assert len(rows)==30
    assert sum(r['format']=='pdf_scanne' for r in rows)==2
    assert {r['famille_equipement'] for r in rows}=={'batterie','recharge'}
