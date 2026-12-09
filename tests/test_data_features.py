import pytest
from dartrd.data import generate_synthetic,validate_events
from dartrd.features import build_matrix,prefix

def test_synthetic_is_valid():
    x=generate_synthetic(10,15,events=30); assert set(x.label)=={0,1}; assert x.sample_sha256.str.len().eq(64).all()

def test_validation_rejects_negative_bytes():
    x=generate_synthetic(2,3,events=5); x.loc[0,"bytes_written"]=-1
    with pytest.raises(ValueError): validate_events(x)

def test_causal_prefix_and_matrix():
    x=generate_synthetic(3,5,events=30); g=next(iter(x.groupby("execution_id")))[1]; assert len(prefix(g,max_events=5))==5
    m=build_matrix(x,[10,20]); assert set(m.horizon)=={10,20}; assert len(m)==x.execution_id.nunique()*2
