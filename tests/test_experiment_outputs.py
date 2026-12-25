from src.experiment_validation import run

def test_experiment_independent_reconciliations_and_privacy():
 assert run()['status']=='PASS'
