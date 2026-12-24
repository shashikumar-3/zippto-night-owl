# Unit economics findings

Period: 28 September through 22 November 2026. INR; delivered, cleaned orders. A is the literal source formula; B is the refund-adjusted sensitivity. See [methodology](../docs/FINANCIAL_METHODOLOGY.md) for accounting and allocation assumptions.

| Band | Orders | Contribution A | INR/order A | Contribution B | INR/order B |
|---|---:|---:|---:|---:|---:|
| Night | 29,343 | -631,513.4296 | -21.52 | -714,893.0512 | -24.36 |
| Day | 144,383 | 14,030,313.7592 | 97.17 | 13,699,481.5542 | 94.88 |

Night variable contribution is positive: INR 48.71/order in A and INR 45.87 in B. Fixed store expense averages INR 70.23/night order, making full night contribution negative. The refund sensitivity adds INR 83,379.6216 to night losses; the sign and city ranking do not change. These margins exclude unspecified company overhead.

## Break-even scenario

Volumes below are total night orders over the same 56-night horizon, holding observed basket size, discount/refund mix, fees and variable costs constant. They are not demand forecasts.

| City | Observed orders | Required A | Increase A | Required B |
|---|---:|---:|---:|---:|
| Bengaluru | 10,070 | 10,431 | 3.58% | 11,087 |
| Gurugram | 5,239 | 10,805 | 106.24% | 11,487 |
| Hyderabad | 5,061 | 10,376 | 105.02% | 10,933 |
| Mumbai | 8,973 | 10,732 | 19.60% | 11,430 |

## Concentration and empty-night exposure

All four cities lose money on nights in both scenarios. Hyderabad is worst per order (A: -52.14; B: -54.67), followed by Gurugram (-50.65; -53.49), Mumbai (-9.41; -12.34) and Bengaluru (-1.77; -4.69). Gurugram has the largest total loss; its lower per-order loss than Hyderabad reflects higher volume.

Gurugram and Hyderabad contribute 83.81% of total night losses in A and 77.90% in B. Midnight to 02:00 carries 71.73% of the allocated night loss in A; this is an order-share allocation and does not estimate the savings from closing those hours.

755 of 896 store-nights lose money in A. The ten largest losing store-nights represent only 2.84% of gross negative store-night contribution, suggesting broad exposure rather than a few isolated nights. Gross losses exclude offsetting positive store-nights; do not confuse this denominator with net loss.

There are no zero-order eligible store-nights in the observed calendar. Empty-night cost exposure is 0%; all INR 2,060,800 is allocated. Production tests separately prove that an empty store-night remains charged.

The immediate evidence supports a store-cost/demand-density problem. It does not establish whether future customer habit offsets the loss or whether free delivery creates profitable incremental demand. Those questions require the separately authorized Phase 5 experiment analysis.