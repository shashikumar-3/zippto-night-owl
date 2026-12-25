import csv,json
from pathlib import Path
root=Path('.');out=root/'outputs/experiment'
lines=['# Experiment analysis','', 'All estimates use original assignment. Primary outcome p-values have a separate Holm correction; exploratory intervals are pointwise. See docs/EXPERIMENT_METHODOLOGY.md for assumptions.','']
for name in ['core_metrics','randomization_balance','weekly_novelty','novelty_tests','city_effects','heterogeneity_tests','incremental_economics','decision_matrix']:
 with (out/(name+'.csv')).open() as f:rows=list(csv.DictReader(f))
 lines += ['## '+name.replace('_',' ').title(),'']
 cols=list(rows[0]);cols=[c for c in cols if c not in ['seed','standard_error','bootstrap_replicates']]
 lines+=['| '+' | '.join(cols)+' |','| '+' | '.join(['---']*len(cols))+' |']
 for r in rows:
  vals=[]
  for c in cols:
   v=r.get(c,'')
   try:v=f'{float(v):.6g}'
   except (ValueError,TypeError):pass
   vals.append(str(v))
  lines.append('| '+' | '.join(vals)+' |')
 lines.append('')
lines+=['## Interpretation','', 'Free delivery increases night frequency but does not show a clear conversion gain. Variable contribution falls under both refund scenarios. The fee waiver is not offset by additional variable goods contribution. Formal weekly contrasts indicate attenuation; this does not identify its psychological cause. City and baseline-history interaction tests do not support strong heterogeneity claims. Modify the offer and test fee levels before expansion. No universal rollout forecast or dashboard is included.']
(root/'reports/EXPERIMENT_ANALYSIS.md').write_text('\n'.join(lines),encoding='utf-8')
