from dartrd.data import generate_synthetic
from dartrd.splits import audit,chronological,family_disjoint,random_grouped,temporal_family

def test_all_splits_are_disjoint():
    x=generate_synthetic(50,75,events=15)
    for fn in [random_grouped,chronological,family_disjoint,temporal_family]:
        s=fn(x); assert not (s.train&s.test); assert audit(x,s)==[]
