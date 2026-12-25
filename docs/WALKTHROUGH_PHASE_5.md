# Phase 5 walkthrough

Random assignment makes treatment groups comparable in expectation; finite samples can still differ. We inspect baseline standardized differences as well as tests. Zero-order users matter because excluding them changes the question and selects users after treatment.

Conversion is the proportion assigned who make at least one delivered night order. Intention-to-treat compares everyone by original assignment regardless of activity. A confidence interval describes the uncertainty of the estimation procedure under its assumptions. A p-value measures compatibility with a specified null, not the probability the null is true or business importance.

Repeated orders from one person are correlated. Our resampling unit is the user, retaining that user's numerator and denominator together. AOV and active-user frequency depend on who becomes active, so their interpretation differs from the all-assigned-user comparison.

Weekly slopes and early/late contrasts are first calculated within users. This respects repeated observations. Declining effects support attenuation but cannot establish a psychological novelty mechanism.

Positive variable contribution covers rider and packaging costs. Full contribution also deducts store operations. The experiment changes fee revenue and order activity; an accounting allocation of shared store costs is not an incremental treatment expense. The observed fee waiver increases frequency but reduces variable contribution per assigned user. Frequency growth alone does not establish financial benefit.

Find calculation locations: user SQL and output specifications in src/experiment.py; compare() in src/experiment_stats.py; full-cost formulas in src/finance.py; test fixtures in tests/test_experiment_stats.py. Discuss bootstrap assumptions, retrospective outcome selection, multiple testing and interference when defending causal interpretations.
