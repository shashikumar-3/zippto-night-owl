# Experiment analysis

All estimates use original assignment. Primary outcome p-values have a separate Holm correction; exploratory intervals are pointwise. See docs/EXPERIMENT_METHODOLOGY.md for assumptions.

## Core Metrics

| metric | family | control | treatment | difference | lift_pct | ci_low | ci_high | p_value | bootstrap_low | bootstrap_high | n_control | n_treatment | holm_p_primary |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| night_conversion | primary | 0.21175 | 0.215281 | 0.003531 | 1.66753 | -0.00430746 | 0.0113695 | 0.377279 | -0.00435821 | 0.0112673 | 20902 | 21098 | 0.377279 |
| night_frequency | primary | 0.650129 | 0.746706 | 0.0965767 | 14.855 | 0.06696 | 0.126193 | 1.66098e-10 | 0.0694234 | 0.126566 | 20902 | 21098 | 3.32195e-10 |
| variable_contribution_a | primary | 40.2984 | 27.8211 | -12.4774 | -30.9625 | -14.1554 | -10.7993 | 5.50278e-48 | -14.2459 | -10.7411 | 20902 | 21098 | 1.65084e-47 |
| variable_contribution_b | sensitivity | 38.4422 | 25.7081 | -12.7341 | -33.1254 | -14.3469 | -11.1213 | 7.30918e-54 | -14.3988 | -11.0036 | 20902 | 21098 |  |
| night_aov | conditional ratio | 474.543 | 475.536 | 0.993219 | 0.2093 | -4.20661 | 6.19305 | 0.708121 | -3.98109 | 6.22389 | 20902 | 21098 |  |
| night_active_frequency | conditional ratio | 3.07027 | 3.46852 | 0.398249 | 12.9712 | 0.329153 | 0.467346 | 1.49933e-29 | 0.328744 | 0.467323 | 20902 | 21098 |  |
| gmv | exploratory | 308.514 | 355.085 | 46.5714 | 15.0954 | 32.0306 | 61.1122 | 3.47328e-10 | 32.1184 | 60.9791 | 20902 | 21098 |  |
| discount | exploratory | 7.13404 | 8.0085 | 0.874462 | 12.2576 | 0.37601 | 1.37291 | 0.00058536 | 0.381341 | 1.37468 | 20902 | 21098 |  |
| delivery_fee | exploratory | 16.2532 | 0 | -16.2532 | -100 | -16.7474 | -15.7591 | 0 | -16.7521 | -15.758 | 20902 | 21098 |  |
| goods_contribution_a | exploratory | 66.3036 | 76.3569 | 10.0533 | 15.1626 | 6.92268 | 13.184 | 3.122e-10 | 6.94911 | 13.2481 | 20902 | 21098 |  |
| rider_cost | exploratory | 37.7075 | 43.3089 | 5.60145 | 14.855 | 3.88368 | 7.31921 | 1.66098e-10 | 3.86881 | 7.29493 | 20902 | 21098 |  |
| packaging_cost | exploratory | 4.5509 | 5.22694 | 0.676037 | 14.855 | 0.46872 | 0.883353 | 1.66098e-10 | 0.47735 | 0.881701 | 20902 | 21098 |  |
| day_orders | exploratory | 3.4213 | 3.45393 | 0.0326299 | 0.953728 | -0.0259775 | 0.0912373 | 0.27517 | -0.0255995 | 0.0932155 | 20902 | 21098 |  |
| overall_orders | exploratory | 4.07143 | 4.20064 | 0.129207 | 3.17349 | 0.0635284 | 0.194885 | 0.000115484 | 0.0648201 | 0.188355 | 20902 | 21098 |  |
| refunds | exploratory | 8.43758 | 9.60451 | 1.16693 | 13.8302 | -0.0663752 | 2.40024 | 0.0636697 | -0.0438523 | 2.44171 | 20902 | 21098 |  |
| allocated_margin_a | descriptive allocation | -8.31492 | -32.9137 | -24.5987 | 295.839 | -26.1694 | -23.0281 | 1.17532e-204 | -26.1184 | -23 | 20902 | 21098 |  |
| refund_rate | conditional ratio | 0.0273491 | 0.0270485 | -0.000300636 | -1.09925 | -0.00384105 | 0.00323978 | 0.867815 | -0.00369536 | 0.00322132 | 20902 | 21098 |  |
| on_time_rate | conditional ratio | 0.802561 | 0.803605 | 0.00104454 | 0.130151 | -0.00809404 | 0.0101831 | 0.822735 | -0.00814873 | 0.00983669 | 20902 | 21098 |  |

## Randomization Balance

| characteristic | control | treatment | smd | p_value |
| --- | --- | --- | --- | --- |
| signup_age | 256.569 | 253.617 | -0.0255499 | 0.00884705 |
| pre_orders | 3.41412 | 3.40757 | -0.00214947 | 0.825681 |
| pre_gmv | 1972.91 | 1961.78 | -0.00607373 | 0.533723 |
| pre_aov | 496.155 | 499.784 | 0.014 | 0.151438 |
| pre_night | 0 | 0 | 0 | 1 |
| pre_day | 3.41412 | 3.40757 | -0.00214947 | 0.825681 |
| city_Bengaluru | 0.340589 | 0.343871 | 0.00691735 | 0.478444 |
| city_Gurugram | 0.181705 | 0.176747 | -0.0129281 | 0.185281 |
| city_Hyderabad | 0.1785 | 0.176652 | -0.00483524 | 0.620282 |
| city_Mumbai | 0.299206 | 0.30273 | 0.00768346 | 0.4311 |

## Weekly Novelty

| week | metric | control | treatment | difference | lift_pct | ci_low | ci_high | p_value | bootstrap_low | bootstrap_high | n_control | n_treatment |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | night_orders | 0.0793704 | 0.108399 | 0.0290285 | 36.5735 | 0.0222364 | 0.0358206 | 5.60762e-17 | 0.0225927 | 0.0360744 | 20902 | 21098 |
| 2 | night_orders | 0.078892 | 0.100341 | 0.0214493 | 27.1882 | 0.014909 | 0.0279896 | 1.30709e-10 | 0.0159614 | 0.0271271 | 20902 | 21098 |
| 3 | night_orders | 0.0851115 | 0.0953645 | 0.010253 | 12.0466 | 0.00365184 | 0.0168542 | 0.00233348 | 0.00420488 | 0.01641 | 20902 | 21098 |
| 4 | night_orders | 0.0790355 | 0.0904351 | 0.0113996 | 14.4234 | 0.00511398 | 0.0176852 | 0.000378845 | 0.00513807 | 0.0168238 | 20902 | 21098 |
| 5 | night_orders | 0.0801359 | 0.0883022 | 0.00816634 | 10.1906 | 0.00185349 | 0.0144792 | 0.0112325 | 0.00207673 | 0.0151485 | 20902 | 21098 |
| 6 | night_orders | 0.0814755 | 0.0916675 | 0.010192 | 12.5093 | 0.00381111 | 0.0165729 | 0.00174521 | 0.00391631 | 0.0166274 | 20902 | 21098 |
| 7 | night_orders | 0.0818582 | 0.0879704 | 0.00611223 | 7.46685 | -0.000305659 | 0.0125301 | 0.0619543 | 0.000199034 | 0.0126031 | 20902 | 21098 |
| 8 | night_orders | 0.0842503 | 0.084226 | -2.4318e-05 | -0.028864 | -0.00631674 | 0.00626811 | 0.993956 | -0.00728912 | 0.0054077 | 20902 | 21098 |
| 1 | gmv | 36.7872 | 51.2619 | 14.4747 | 39.347 | 11.0125 | 17.9368 | 2.58807e-16 | 10.9748 | 17.7315 | 20902 | 21098 |
| 2 | gmv | 38.017 | 48.1515 | 10.1345 | 26.6578 | 6.73007 | 13.5389 | 5.42873e-09 | 7.01406 | 13.2674 | 20902 | 21098 |
| 3 | gmv | 40.4323 | 45.0891 | 4.65679 | 11.5175 | 1.28887 | 8.02471 | 0.00672904 | 1.70907 | 7.69886 | 20902 | 21098 |
| 4 | gmv | 37.3113 | 42.9806 | 5.66929 | 15.1946 | 2.43755 | 8.90104 | 0.000585799 | 2.26978 | 8.70565 | 20902 | 21098 |
| 5 | gmv | 38.032 | 42.0842 | 4.05223 | 10.6548 | 0.78033 | 7.32414 | 0.0152086 | 0.706683 | 7.98327 | 20902 | 21098 |
| 6 | gmv | 38.8524 | 43.8755 | 5.02308 | 12.9286 | 1.70989 | 8.33627 | 0.00296458 | 1.76323 | 8.183 | 20902 | 21098 |
| 7 | gmv | 38.7675 | 41.5399 | 2.77237 | 7.15127 | -0.505053 | 6.04979 | 0.097329 | -0.583074 | 6.36334 | 20902 | 21098 |
| 8 | gmv | 40.3143 | 40.1027 | -0.211516 | -0.524669 | -3.469 | 3.04596 | 0.898728 | -3.68366 | 2.39102 | 20902 | 21098 |
| 1 | variable_contribution_a | 4.73785 | 3.97014 | -0.767706 | -16.2037 | -1.20367 | -0.331737 | 0.000558156 | -1.23047 | -0.320564 | 20902 | 21098 |
| 2 | variable_contribution_a | 5.01236 | 3.83565 | -1.17671 | -23.4762 | -1.61383 | -0.739594 | 1.32449e-07 | -1.63144 | -0.780613 | 20902 | 21098 |
| 3 | variable_contribution_a | 5.26236 | 3.50683 | -1.75553 | -33.3601 | -2.18601 | -1.32505 | 1.3507e-15 | -2.15448 | -1.39322 | 20902 | 21098 |
| 4 | variable_contribution_a | 4.86708 | 3.36812 | -1.49896 | -30.798 | -1.9162 | -1.08172 | 1.93177e-12 | -1.93987 | -1.11634 | 20902 | 21098 |
| 5 | variable_contribution_a | 4.96406 | 3.31368 | -1.65038 | -33.2465 | -2.07642 | -1.22433 | 3.20406e-14 | -2.06906 | -1.20898 | 20902 | 21098 |
| 6 | variable_contribution_a | 5.09716 | 3.47027 | -1.62689 | -31.9175 | -2.0578 | -1.19597 | 1.38957e-13 | -2.05823 | -1.20821 | 20902 | 21098 |
| 7 | variable_contribution_a | 5.04902 | 3.21764 | -1.83138 | -36.272 | -2.25468 | -1.40809 | 2.3284e-17 | -2.2896 | -1.38412 | 20902 | 21098 |
| 8 | variable_contribution_a | 5.30855 | 3.13872 | -2.16983 | -40.8742 | -2.59492 | -1.74475 | 1.54737e-23 | -2.60058 | -1.79173 | 20902 | 21098 |
| 1 | night_conversion | 0.0661181 | 0.0857427 | 0.0196246 | 29.6812 | 0.0145626 | 0.0246867 | 3.05369e-14 | 0.0145975 | 0.0246717 | 20902 | 21098 |
| 2 | night_conversion | 0.0674577 | 0.0814295 | 0.0139719 | 20.712 | 0.00895358 | 0.0189901 | 4.86783e-08 | 0.00933361 | 0.0184378 | 20902 | 21098 |
| 3 | night_conversion | 0.0708545 | 0.0766897 | 0.00583527 | 8.23557 | 0.000835822 | 0.0108347 | 0.0221598 | 0.00151362 | 0.0107136 | 20902 | 21098 |
| 4 | night_conversion | 0.0674577 | 0.0748412 | 0.00738356 | 10.9455 | 0.00246717 | 0.0122999 | 0.00324589 | 0.00256574 | 0.0113904 | 20902 | 21098 |
| 5 | night_conversion | 0.0678404 | 0.0731349 | 0.0052945 | 7.80434 | 0.000398887 | 0.0101901 | 0.0340355 | 0.000588483 | 0.0101707 | 20902 | 21098 |
| 6 | night_conversion | 0.0688929 | 0.07541 | 0.00651706 | 9.4597 | 0.00156865 | 0.0114655 | 0.00984481 | 0.00158763 | 0.0110993 | 20902 | 21098 |
| 7 | night_conversion | 0.0676969 | 0.0719026 | 0.00420568 | 6.21252 | -0.000667957 | 0.00907931 | 0.0907698 | -0.00015335 | 0.00926751 | 20902 | 21098 |
| 8 | night_conversion | 0.0716678 | 0.0692483 | -0.00241951 | -3.37601 | -0.00731496 | 0.00247593 | 0.332692 | -0.00776842 | 0.00193381 | 20902 | 21098 |

## Novelty Tests

| metric | contrast | control | treatment | difference | lift_pct | ci_low | ci_high | p_value | bootstrap_low | bootstrap_high | n_control | n_treatment |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| night_orders | linear weekly slope treatment minus control; user clustered | 0.000466463 | -0.0029082 | -0.00337466 | -723.458 | -0.00425393 | -0.00249539 | 5.47794e-14 | -0.00423797 | -0.0025531 | 20902 | 21098 |
| night_orders | late-minus-early within user treatment difference | 0.00132762 | -0.0105934 | -0.011921 | -897.923 | -0.0159265 | -0.00791563 | 5.46836e-09 | -0.0158193 | -0.0083338 | 20902 | 21098 |
| gmv | linear weekly slope treatment minus control; user clustered | 0.290744 | -1.3775 | -1.66824 | -573.784 | -2.13175 | -1.20472 | 1.76137e-12 | -2.16047 | -1.22009 | 20902 | 21098 |
| gmv | late-minus-early within user treatment difference | 0.854565 | -4.9702 | -5.82477 | -681.606 | -7.93901 | -3.71053 | 6.7045e-08 | -8.24358 | -3.72882 | 20902 | 21098 |
| variable_contribution_a | linear weekly slope treatment minus control; user clustered | 0.0449955 | -0.108025 | -0.153021 | -340.08 | -0.21523 | -0.090811 | 1.43219e-06 | -0.216857 | -0.0909108 | 20902 | 21098 |
| variable_contribution_a | late-minus-early within user treatment difference | 0.134786 | -0.385106 | -0.519892 | -385.717 | -0.804291 | -0.235493 | 0.000340075 | -0.830547 | -0.249541 | 20902 | 21098 |

## City Effects

| segment | level | outcome | control | treatment | difference | lift_pct | ci_low | ci_high | p_value | bootstrap_low | bootstrap_high | n_control | n_treatment |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| city | Bengaluru | night_orders | 0.66456 | 0.735906 | 0.0713466 | 10.7359 | 0.0207942 | 0.121899 | 0.00567501 | 0.0190316 | 0.121836 | 7119 | 7255 |
| city | Gurugram | night_orders | 0.627962 | 0.765353 | 0.137391 | 21.8788 | 0.0665058 | 0.208275 | 0.00014618 | 0.0702628 | 0.21127 | 3798 | 3729 |
| city | Hyderabad | night_orders | 0.644867 | 0.712369 | 0.0675019 | 10.4676 | -0.0016627 | 0.136666 | 0.0557661 | -0.00267816 | 0.126944 | 3731 | 3727 |
| city | Mumbai | night_orders | 0.650304 | 0.768123 | 0.117819 | 18.1175 | 0.063619 | 0.172019 | 2.05051e-05 | 0.0599486 | 0.17385 | 6254 | 6387 |
| city | Bengaluru | variable_contribution_a | 41.0902 | 28.2375 | -12.8526 | -31.2791 | -15.7253 | -9.97998 | 2.00368e-18 | -15.7274 | -10.1153 | 7119 | 7255 |
| city | Gurugram | variable_contribution_a | 38.355 | 27.9292 | -10.4258 | -27.1823 | -14.3811 | -6.4704 | 2.44219e-07 | -14.0415 | -6.59817 | 3798 | 3729 |
| city | Hyderabad | variable_contribution_a | 40.8057 | 26.5784 | -14.2273 | -34.8659 | -18.2364 | -10.2182 | 3.80793e-12 | -18.4054 | -10.7016 | 3731 | 3727 |
| city | Mumbai | variable_contribution_a | 40.2748 | 28.01 | -12.2649 | -30.453 | -15.3122 | -9.21762 | 3.30622e-15 | -15.283 | -9.22589 | 6254 | 6387 |

## Heterogeneity Tests

| segment | outcome | wald_chi2 | df | p_value |
| --- | --- | --- | --- | --- |
| city | night_orders | 3.499 | 3 | 0.320891 |
| city | variable_contribution_a | 1.85022 | 3 | 0.604067 |
| history | night_orders | 0.058163 | 1 | 0.809423 |
| history | variable_contribution_a | 0.440996 | 1 | 0.506642 |

## Incremental Economics

| metric | population | users | incremental_fixed_cost_assumption | incremental_total | ci_low | ci_high |
| --- | --- | --- | --- | --- | --- | --- |
| variable_contribution_a | observed treated population counterfactual control | 21098 | 0 | -263248 | -298652 | -227844 |
| variable_contribution_a | observed treated population counterfactual control | 21098 | 50000 | -313248 | -348652 | -277844 |
| variable_contribution_a | observed treated population counterfactual control | 21098 | 100000 | -363248 | -398652 | -327844 |
| variable_contribution_a | all assigned population transportability scenario | 42000 | 0 | -524050 | -594529 | -453572 |
| variable_contribution_a | all assigned population transportability scenario | 42000 | 50000 | -574050 | -644529 | -503572 |
| variable_contribution_a | all assigned population transportability scenario | 42000 | 100000 | -624050 | -694529 | -553572 |
| variable_contribution_b | observed treated population counterfactual control | 21098 | 0 | -268664 | -302691 | -234638 |
| variable_contribution_b | observed treated population counterfactual control | 21098 | 50000 | -318664 | -352691 | -284638 |
| variable_contribution_b | observed treated population counterfactual control | 21098 | 100000 | -368664 | -402691 | -334638 |
| variable_contribution_b | all assigned population transportability scenario | 42000 | 0 | -534833 | -602569 | -467096 |
| variable_contribution_b | all assigned population transportability scenario | 42000 | 50000 | -584833 | -652569 | -517096 |
| variable_contribution_b | all assigned population transportability scenario | 42000 | 100000 | -634833 | -702569 | -567096 |
| delivery_fee | observed treated population counterfactual control | 21098 | 0 | -342911 | -353336 | -332486 |
| delivery_fee | all assigned population transportability scenario | 42000 | 0 | -682636 | -703389 | -661882 |
| goods_contribution_a | observed treated population counterfactual control | 21098 | 0 | 212105 | 146055 | 278156 |
| goods_contribution_a | all assigned population transportability scenario | 42000 | 0 | 422240 | 290752 | 553727 |
| rider_cost | observed treated population counterfactual control | 21098 | 0 | 118179 | 81937.9 | 154421 |
| rider_cost | all assigned population transportability scenario | 42000 | 0 | 235261 | 163115 | 307407 |
| packaging_cost | observed treated population counterfactual control | 21098 | 0 | 14263 | 9889.06 | 18637 |
| packaging_cost | all assigned population transportability scenario | 42000 | 0 | 28393.5 | 19686.2 | 37100.8 |

## Decision Matrix

| question | finding | interpretation |
| --- | --- | --- |
| Conversion | Difference 0.003531; p=0.377279 | ITT under randomization and no interference |
| Frequency | Lift 14.855%; p=1.66098e-10 | Primary ITT; Holm correction reported |
| Variable economics | Difference INR -12.4774; CI [-14.1554,-10.7993] | Shared fixed costs excluded from incremental effect |
| Recommendation | Modify the offer; retain randomized validation before expansion | No universal-rollout forecast; test fee level and capacity; subgroup results exploratory |

## Interpretation

Free delivery increases night frequency but does not show a clear conversion gain. Variable contribution falls under both refund scenarios. The fee waiver is not offset by additional variable goods contribution. Formal weekly contrasts indicate attenuation; this does not identify its psychological cause. City and baseline-history interaction tests do not support strong heterogeneity claims. Modify the offer and test fee levels before expansion. No universal rollout forecast or dashboard is included.