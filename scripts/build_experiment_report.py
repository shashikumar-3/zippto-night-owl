import csv
from pathlib import Path
root=Path(__file__).resolve().parents[1];out=root/'outputs/experiment'
lines=['# Experiment analysis','', 'All estimates use original assignment. Primary outcomes have a separate Holm correction. Exploratory intervals are pointwise.','']
for name in ['core_metrics','randomization_balance','weekly_novelty','novelty_tests','city_effects','heterogeneity_tests','incremental_economics','decision_matrix']:
 with (out/(name+'.csv')).open() as f:rows=list(csv.DictReader(f))
 cols=list(rows[0]);lines.extend(['## '+name.replace('_',' ').title(),'','| '+' | '.join(cols)+' |','| '+' | '.join(['---']*len(cols))+' |'])
 for row in rows:lines.append('| '+' | '.join(str(row[c]) for c in cols)+' |')
lines.extend(['','See docs/EXPERIMENT_METHODOLOGY.md. Free delivery raises frequency but lowers variable contribution per assigned user. The experiment does not show a clear conversion increase. Weekly lift attenuates. Modify the offer and test fee levels before expansion. Shared store cost allocations are not causal treatment costs.'])
(root/'reports/EXPERIMENT_ANALYSIS.md').write_text('\n'.join(lines),encoding='utf-8')
