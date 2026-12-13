from backend.domain import Measurement,level_for,now
def data():
    return dict(value=1,unit='cohorts',verified=True,test_registered=True,target_accounts=20,discoveries=10,proposals=5,reconciled_through=now(),cohort_ids=['a'],successful_cohort_ids=['a'],cohort_buyer_refs={'a':['account1','account2']},cohort_contributions={'a':10},cohort_exposures={'a':20},cohort_discoveries={'a':10},cohort_proposals={'a':5},success_policy='2 independent paid accounts and positive contribution')
def test_b2b_default_is_two_accounts_not_five():
    m=Measurement(**data());assert level_for('repeatability',m,True,m.reconciled_through)[0]==1
def test_b2b_individual_cohort_must_be_exposed():
    d=data();d['cohort_proposals']={'a':4};m=Measurement(**d)
    assert level_for('repeatability',m,True,m.reconciled_through)[0] is None
def test_failed_cohorts_cannot_reuse_buyers_as_independent():
    d=data();d.update(cohort_ids=['a','b'],successful_cohort_ids=[],cohort_buyer_refs={'a':['same'],'b':['same']},cohort_contributions={'a':0,'b':0},cohort_exposures={'a':20,'b':20},cohort_discoveries={'a':10,'b':10},cohort_proposals={'a':5,'b':5})
    m=Measurement(**d);assert level_for('repeatability',m,True,m.reconciled_through)[0] is None
