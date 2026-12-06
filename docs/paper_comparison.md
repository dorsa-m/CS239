# Reproduced values versus the paper

Counts: MATCH 222, CONSISTENT 0, MISMATCH 0, SKIPPED 0

| Target | Where | Paper | Reproduced | MC SE | Status |
|---|---|---|---|---|---|
| table1 (0,0) P(A) | Table 1 | 0.667 | 0.666667 |  | MATCH |
| table1 (0,0) P(B) | Table 1 | 0.167 | 0.166667 |  | MATCH |
| table1 (0,0) P(0) | Table 1 | 0.167 | 0.166667 |  | MATCH |
| table1 (0,0) fitted gap | Table 1 | 1.39 | 1.38629 |  | MATCH |
| table1 (0,0) match | Table 1 | 2.369 | 2.36898 |  | MATCH |
| table1 (0,0) cost | Table 1 | 0.000 | 0 |  | MATCH |
| table1 (0,0) welfare | Table 1 | 2.369 | 2.36898 |  | MATCH |
| table1 (.01,.30) AB P(A) | Table 1 | 0.737 | 0.737208 |  | MATCH |
| table1 (.01,.30) AB P(B) | Table 1 | 0.078 | 0.0784749 |  | MATCH |
| table1 (.01,.30) AB P(0) | Table 1 | 0.184 | 0.184318 |  | MATCH |
| table1 (.01,.30) AB fitted gap | Table 1 | 2.24 | 2.24009 |  | MATCH |
| table1 (.01,.30) AB match | Table 1 | 2.277 | 2.27673 |  | MATCH |
| table1 (.01,.30) AB cost | Table 1 | 0.069 | 0.0691837 |  | MATCH |
| table1 (.01,.30) AB welfare | Table 1 | 2.208 | 2.20755 |  | MATCH |
| table1 (.01,.30) BA P(A) | Table 1 | 0.645 | 0.64535 |  | MATCH |
| table1 (.01,.30) BA P(B) | Table 1 | 0.177 | 0.177275 |  | MATCH |
| table1 (.01,.30) BA P(0) | Table 1 | 0.177 | 0.177375 |  | MATCH |
| table1 (.01,.30) BA fitted gap | Table 1 | 1.29 | 1.29209 |  | MATCH |
| table1 (.01,.30) BA match | Table 1 | 2.346 | 2.34647 |  | MATCH |
| table1 (.01,.30) BA cost | Table 1 | 0.265 | 0.264963 |  | MATCH |
| table1 (.01,.30) BA welfare | Table 1 | 2.082 | 2.08151 |  | MATCH |
| table1 (.01,1.97) AB P(A) | Table 1 | 0.800 | 0.799987 |  | MATCH |
| table1 (.01,1.97) AB P(B) | Table 1 | < 1e-8 | 2.02969e-09 |  | MATCH |
| table1 (.01,1.97) AB P(0) | Table 1 | 0.200 | 0.200012 |  | MATCH |
| table1 (.01,1.97) AB fitted gap | Table 1 | 19.79 | 19.7922 |  | MATCH |
| table1 (.01,1.97) AB match | Table 1 | 2.187 | 2.18664 |  | MATCH |
| table1 (.01,1.97) AB cost | Table 1 | 0.010 | 0.00997497 |  | MATCH |
| table1 (.01,1.97) AB welfare | Table 1 | 2.177 | 2.17667 |  | MATCH |
| table1 (.01,1.97) BA P(A) | Table 1 | 0.135 | 0.134509 |  | MATCH |
| table1 (.01,1.97) BA P(B) | Table 1 | 0.433 | 0.432696 |  | MATCH |
| table1 (.01,1.97) BA P(0) | Table 1 | 0.433 | 0.432795 |  | MATCH |
| table1 (.01,1.97) BA fitted gap | Table 1 | -1.17 | -1.1684 |  | MATCH |
| table1 (.01,1.97) BA match | Table 1 | 1.585 | 1.5851 |  | MATCH |
| table1 (.01,1.97) BA cost | Table 1 | 0.276 | 0.276144 |  | MATCH |
| table1 (.01,1.97) BA welfare | Table 1 | 1.309 | 1.30895 |  | MATCH |
| intro P_BA(A) % | Sec. 1 | 13.5 | 13.4509 |  | MATCH |
| intro P_BA(B) % | Sec. 1 | 43.3 | 43.2696 |  | MATCH |
| main cost c2 = Ein(4) | Eq. (6) | 1.97 | 1.96729 |  | MATCH |
| main cost c2 (Sec. 6.2) | Sec. 6.2 | 1.9673 | 1.96729 |  | MATCH |
| fitted gap log(a/b) | Sec. 4 | -1.17 | -1.1684 |  | MATCH |
| true gap log 4 | Sec. 4 | 1.39 | 1.38629 |  | MATCH |
| match gain M(AB)-M(BA) | Eq. (8) | .602 | 0.601544 |  | MATCH |
| cost saving K(BA)-K(AB) | Eq. (8) | .266 | 0.266169 |  | MATCH |
| welfare gap Delta | Eq. (8) | .868 | 0.867713 |  | MATCH |
| share of loss from match % | Sec. 4 | 69.3 | 69.3252 |  | MATCH |
| kappa (B priority lock-in) | Sec. 4 | .689 | 0.689137 |  | MATCH |
| kappa/2 (neutral) | Sec. 4 | .345 | 0.344569 |  | MATCH |
| lower bound slope, B priority | Sec. 4 | .598 | 0.597973 |  | MATCH |
| lower bound slope, neutral | Sec. 4 | .299 | 0.298987 |  | MATCH |
| conversion AB | Sec. 5 | .800 | 0.799988 |  | MATCH |
| conversion BA | Sec. 5 | .567 | 0.567205 |  | MATCH |
| c2=.30 conversion BA % | Sec. 5 | 82.3 | 82.2625 |  | MATCH |
| c2=.30 conversion AB % | Sec. 5 | 81.6 | 81.5682 |  | MATCH |
| c2=.30 welfare advantage of AB | Sec. 5 | .126 | 0.126036 |  | MATCH |
| c2=.30 added inspection cost of BA | Sec. 5 | .196 | 0.19578 |  | MATCH |
| c2=.30 match gain of BA | Sec. 5 | .070 | 0.0697439 |  | MATCH |
| Hellinger affinity rho | Prop. 1 | .883 | 0.882581 |  | MATCH |
| search-aware regret bound | Prop. 1 | 7.39 | 7.38989 |  | MATCH |
| AB exposure threshold alpha | Sec. 5 | .272 | 0.27153 |  | MATCH |
| AB exposure threshold alpha | App. B | .27153 | 0.27153 |  | MATCH |
| min. count drift, eps=.6 | App. B | .0313 | 0.0312656 |  | MATCH |
| inspection-order switch Ein(4x) | App. A | .0397 | 0.0397018 |  | MATCH |
| reversal threshold | App. A | 1.36817 | 1.36817 |  | MATCH |
| reversal threshold | Sec. 6 | 1.37 | 1.36817 |  | MATCH |
| fresh-coin P_bad(1/2) | App. B | .242 | 0.241901 |  | MATCH |
| P(inspect B | AB), main cost | Sec. 6.1 | 2.06e-9 | 2.06115e-09 |  | MATCH |
| prediction-regret bound log C(T+2,2) | Sec. 6 | 19.1 | 19.114 |  | MATCH |
| wrong-first-item welfare gap, n=2 | App. E | .867713 | 0.867713 |  | MATCH |
| wrong-first-item welfare gap, n=4 | App. E | .867713 | 0.867713 |  | MATCH |
| wrong-first-item welfare gap, n=8 | App. E | .867713 | 0.867713 |  | MATCH |
| wrong-first-item welfare gap, n=16 | App. E | .867713 | 0.867713 |  | MATCH |
| wrong-first-item welfare gap, n=32 | App. E | .867713 | 0.867713 |  | MATCH |
| wrong-first-item welfare gap, n=64 | App. E | .867713 | 0.867713 |  | MATCH |
| neutral MNL wrong order % | Sec. 6 | 36.6 | 36.6 | 1.52 | MATCH |
| neutral MNL wrong order SE % | Sec. 6 | 1.52 | 1.52406 |  | MATCH |
| neutral MNL regret | Sec. 6 | 6350 | 6352.13 | 264 | MATCH |
| neutral MNL regret SE | Sec. 6 | 264 | 264.478 |  | MATCH |
| B-priority MNL wrong order % | Sec. 6 | 70.9 | 70.9 | 1.44 | MATCH |
| A-priority MNL wrong order % | Sec. 6 | 0 | 0 | 0 | MATCH |
| B-priority prediction regret (nats) | Sec. 6 | 10.6 | 10.5671 | 0.0676 | MATCH |
| conversion UCB1 regret | Sec. 6 | 245 | 244.673 | 1.77 | MATCH |
| conversion UCB1 regret SE | Sec. 6 | 1.77 | 1.76546 |  | MATCH |
| search-aware MLE regret | Sec. 6 | 2.58 | 2.58231 | 0.1 | MATCH |
| search-aware MLE regret SE | Sec. 6 | .10 | 0.0999818 |  | MATCH |
| forced-random regret | Sec. 6 | 5220 | 5215.53 | 2.14 | MATCH |
| forced-random regret SE | Sec. 6 | 2.14 | 2.14078 |  | MATCH |
| forced-random wrong order % | Sec. 6 | 0 | 0 | 0 | MATCH |
| fresh-coin wrong order % (macro) | tex macro | 23.3 | 23.3 | 1.34 | MATCH |
| fresh-coin never left BA % (macro) | tex macro | 19.4 | 19.4 | 1.25 | MATCH |
| A-priority fitted gap (macro) | tex macro | 9.68 | 9.68025 | 0.000117 | MATCH |
| Fig. 2a B priority, t=T | Fig. 2a | 12305.10688 | 12305.1 | 249 | MATCH |
| Fig. 2a neutral priority, t=T | Fig. 2a | 6352.131313 | 6352.13 | 264 | MATCH |
| Fig. 2a conversion UCB1, t=T | Fig. 2a | 244.6733443 | 244.673 | 1.77 | MATCH |
| Fig. 2a search-aware MLE, t=T | Fig. 2a | 2.582313583 | 2.58231 | 0.1 | MATCH |
| Fig. 2a oracle, t=T | Fig. 2a | 0 | 0 | 0 | MATCH |
| Fig. 2b main-example dot | Fig. 2b | -1.168403434 | -1.1684 |  | MATCH |
| table2 main mnl_neutral_priority | Table 2 | 6265 | 6265.31 | 264 | MATCH |
| table2 main mnl_neutral_priority SE | Table 2 | 264 | 263.7 |  | MATCH |
| table2 main conversion_ucb1 | Table 2 | 247 | 246.707 | 1.75 | MATCH |
| table2 main conversion_ucb1 SE | Table 2 | 1.75 | 1.74532 |  | MATCH |
| table2 main uniform_rank | Table 2 | 8678 | 8678.1 | 1.93 | MATCH |
| table2 main uniform_rank SE | Table 2 | 1.93 | 1.93382 |  | MATCH |
| table2 main aware_finite_ml | Table 2 | 2.63 | 2.6257 | 0.102 | MATCH |
| table2 main aware_finite_ml SE | Table 2 | 0.10 | 0.101626 |  | MATCH |
| table2 main search_aware_grid | Table 2 | 3.45 | 3.45003 | 0.137 | MATCH |
| table2 main search_aware_grid SE | Table 2 | 0.14 | 0.13688 |  | MATCH |
| table2 moderate mnl_neutral_priority | Table 2 | 0.16 | 0.161704 | 0.00857 | MATCH |
| table2 moderate mnl_neutral_priority SE | Table 2 | 0.01 | 0.00857186 |  | MATCH |
| table2 moderate conversion_ucb1 | Table 2 | 1454 | 1454.44 | 4.72 | MATCH |
| table2 moderate conversion_ucb1 SE | Table 2 | 4.72 | 4.71903 |  | MATCH |
| table2 moderate uniform_rank | Table 2 | 1260 | 1260.45 | 0.276 | MATCH |
| table2 moderate uniform_rank SE | Table 2 | 0.28 | 0.275625 |  | MATCH |
| table2 moderate aware_finite_ml | Table 2 | 0.23 | 0.227747 | 0.00591 | MATCH |
| table2 moderate aware_finite_ml SE | Table 2 | 0.01 | 0.00590885 |  | MATCH |
| table2 moderate search_aware_grid | Table 2 | 0.23 | 0.230015 | 0.00635 | MATCH |
| table2 moderate search_aware_grid SE | Table 2 | 0.01 | 0.00635065 |  | MATCH |
| grid theta_A mean, main | Sec. 6.1 | 1.40 | 1.3985 | 0.000385 | MATCH |
| grid theta_B mean, main | Sec. 6.1 | -0.62 | -0.6223 | 0.0235 | MATCH |
| grid theta_A mean, moderate | Sec. 6.1 | 1.40 | 1.399 | 0.000345 | MATCH |
| grid theta_B mean, moderate | Sec. 6.1 | 0.00 | -0.0007 | 0.00036 | MATCH |
| ends wrong % main mnl_neutral_priority (macro) | tex macro | 36.1 | 36.1 | 1.52 | MATCH |
| ends wrong % main conversion_ucb1 (macro) | tex macro | 0.0 | 0 | 0 | MATCH |
| ends wrong % main uniform_rank (macro) | tex macro | 51.6 | 51.6 | 1.58 | MATCH |
| ends wrong % main aware_finite_ml (macro) | tex macro | 0.0 | 0 | 0 | MATCH |
| ends wrong % main search_aware_grid (macro) | tex macro | 0.0 | 0 | 0 | MATCH |
| ends wrong % moderate mnl_neutral_priority (macro) | tex macro | 0.0 | 0 | 0 | MATCH |
| ends wrong % moderate conversion_ucb1 (macro) | tex macro | 72.8 | 72.8 | 1.41 | MATCH |
| ends wrong % moderate uniform_rank (macro) | tex macro | 47.7 | 47.7 | 1.58 | MATCH |
| ends wrong % moderate aware_finite_ml (macro) | tex macro | 0.0 | 0 | 0 | MATCH |
| ends wrong % moderate search_aware_grid (macro) | tex macro | 0.0 | 0 | 0 | MATCH |
| many fixed_gap n=2 Static | Sec. 6.2 / macro Many fixed_gap n=2 Static | 0.868 | 0.868159 | 0.00203 | MATCH |
| many fixed_gap n=2 StaticSE | Sec. 6.2 / macro Many fixed_gap n=2 StaticSE | 0.0020 | 0.00202794 |  | MATCH |
| many fixed_gap n=2 ConversionGap | Sec. 6.2 / macro Many fixed_gap n=2 ConversionGap | 0.233 | 0.232783 |  | MATCH |
| many fixed_gap n=2 MNLRegret | Sec. 6.2 / macro Many fixed_gap n=2 MNLRegret | 5675 | 5675.33 | 258 | MATCH |
| many fixed_gap n=2 MNLAverage | Sec. 6.2 / macro Many fixed_gap n=2 MNLAverage | 0.284 | 0.283767 | 0.0129 | MATCH |
| many fixed_gap n=2 MNLWrong | Sec. 6.2 / macro Many fixed_gap n=2 MNLWrong | 32.7 | 32.7 | 1.48 | MATCH |
| many fixed_gap n=2 ForcedRegret | Sec. 6.2 / macro Many fixed_gap n=2 ForcedRegret | 5214 | 5214.26 | 2.11 | MATCH |
| many fixed_gap n=2 ForcedAverage | Sec. 6.2 / macro Many fixed_gap n=2 ForcedAverage | 0.261 | 0.260713 | 0.000106 | MATCH |
| many fixed_gap n=2 ForcedWrong | Sec. 6.2 / macro Many fixed_gap n=2 ForcedWrong | 0.0 | 0 | 0 | MATCH |
| many fixed_gap n=2 UCBRegret | Sec. 6.2 / macro Many fixed_gap n=2 UCBRegret | 244 | 243.884 | 1.75 | MATCH |
| many fixed_gap n=2 UCBAverage | Sec. 6.2 / macro Many fixed_gap n=2 UCBAverage | 0.012 | 0.0121942 | 8.74e-05 | MATCH |
| many fixed_gap n=2 AwareRegret | Sec. 6.2 / macro Many fixed_gap n=2 AwareRegret | 1.75 | 1.75191 | 0.0829 | MATCH |
| many fixed_gap n=2 AwareAverage | Sec. 6.2 / macro Many fixed_gap n=2 AwareAverage | 0.000 | 8.75956e-05 | 4.15e-06 | MATCH |
| many fixed_gap n=2 AwareWrong | Sec. 6.2 / macro Many fixed_gap n=2 AwareWrong | 0.0 | 0 | 0 | MATCH |
| many fixed_gap n=64 Static | Sec. 6.2 / macro Many fixed_gap n=64 Static | 0.867 | 0.866865 | 0.00203 | MATCH |
| many fixed_gap n=64 StaticSE | Sec. 6.2 / macro Many fixed_gap n=64 StaticSE | 0.0020 | 0.00203297 |  | MATCH |
| many fixed_gap n=64 ConversionGap | Sec. 6.2 / macro Many fixed_gap n=64 ConversionGap | 0.233 | 0.232783 |  | MATCH |
| many fixed_gap n=64 MNLRegret | Sec. 6.2 / macro Many fixed_gap n=64 MNLRegret | 11750 | 11749.9 | 257 | MATCH |
| many fixed_gap n=64 MNLAverage | Sec. 6.2 / macro Many fixed_gap n=64 MNLAverage | 0.587 | 0.587493 | 0.0128 | MATCH |
| many fixed_gap n=64 MNLWrong | Sec. 6.2 / macro Many fixed_gap n=64 MNLWrong | 67.7 | 67.7 | 1.48 | MATCH |
| many fixed_gap n=64 ForcedRegret | Sec. 6.2 / macro Many fixed_gap n=64 ForcedRegret | 12042 | 12041.9 | 95.8 | MATCH |
| many fixed_gap n=64 ForcedAverage | Sec. 6.2 / macro Many fixed_gap n=64 ForcedAverage | 0.602 | 0.602095 | 0.00479 | MATCH |
| many fixed_gap n=64 ForcedWrong | Sec. 6.2 / macro Many fixed_gap n=64 ForcedWrong | 25.7 | 25.7 | 1.38 | MATCH |
| many fixed_gap n=64 UCBRegret | Sec. 6.2 / macro Many fixed_gap n=64 UCBRegret | 12602 | 12602.4 | 12 | MATCH |
| many fixed_gap n=64 UCBAverage | Sec. 6.2 / macro Many fixed_gap n=64 UCBAverage | 0.630 | 0.63012 | 0.000598 | MATCH |
| many fixed_gap n=64 AwareRegret | Sec. 6.2 / macro Many fixed_gap n=64 AwareRegret | 6.12 | 6.11738 | 0.177 | MATCH |
| many fixed_gap n=64 AwareAverage | Sec. 6.2 / macro Many fixed_gap n=64 AwareAverage | 0.000 | 0.000305869 | 8.84e-06 | MATCH |
| many fixed_gap n=64 AwareWrong | Sec. 6.2 / macro Many fixed_gap n=64 AwareWrong | 0.0 | 0 | 0 | MATCH |
| many fixed_share n=2 Static | Sec. 6.2 / macro Many fixed_share n=2 Static | 0.870 | 0.870289 | 0.00203 | MATCH |
| many fixed_share n=2 StaticSE | Sec. 6.2 / macro Many fixed_share n=2 StaticSE | 0.0020 | 0.0020344 |  | MATCH |
| many fixed_share n=2 ConversionGap | Sec. 6.2 / macro Many fixed_share n=2 ConversionGap | 0.233 | 0.232783 |  | MATCH |
| many fixed_share n=2 MNLRegret | Sec. 6.2 / macro Many fixed_share n=2 MNLRegret | 5970 | 5970.38 | 261 | MATCH |
| many fixed_share n=2 MNLAverage | Sec. 6.2 / macro Many fixed_share n=2 MNLAverage | 0.299 | 0.298519 | 0.013 | MATCH |
| many fixed_share n=2 MNLWrong | Sec. 6.2 / macro Many fixed_share n=2 MNLWrong | 34.4 | 34.4 | 1.5 | MATCH |
| many fixed_share n=2 ForcedRegret | Sec. 6.2 / macro Many fixed_share n=2 ForcedRegret | 5213 | 5213.43 | 2.16 | MATCH |
| many fixed_share n=2 ForcedAverage | Sec. 6.2 / macro Many fixed_share n=2 ForcedAverage | 0.261 | 0.260672 | 0.000108 | MATCH |
| many fixed_share n=2 ForcedWrong | Sec. 6.2 / macro Many fixed_share n=2 ForcedWrong | 0.0 | 0 | 0 | MATCH |
| many fixed_share n=2 UCBRegret | Sec. 6.2 / macro Many fixed_share n=2 UCBRegret | 246 | 245.756 | 1.72 | MATCH |
| many fixed_share n=2 UCBAverage | Sec. 6.2 / macro Many fixed_share n=2 UCBAverage | 0.012 | 0.0122878 | 8.62e-05 | MATCH |
| many fixed_share n=2 AwareRegret | Sec. 6.2 / macro Many fixed_share n=2 AwareRegret | 2.11 | 2.10941 | 0.111 | MATCH |
| many fixed_share n=2 AwareAverage | Sec. 6.2 / macro Many fixed_share n=2 AwareAverage | 0.000 | 0.000105471 | 5.57e-06 | MATCH |
| many fixed_share n=2 AwareWrong | Sec. 6.2 / macro Many fixed_share n=2 AwareWrong | 0.0 | 0 | 0 | MATCH |
| many fixed_share n=64 Static | Sec. 6.2 / macro Many fixed_share n=64 Static | 1.913 | 1.91271 | 0.00059 | MATCH |
| many fixed_share n=64 StaticSE | Sec. 6.2 / macro Many fixed_share n=64 StaticSE | 0.0006 | 0.000589551 |  | MATCH |
| many fixed_share n=64 ConversionGap | Sec. 6.2 / macro Many fixed_share n=64 ConversionGap | 0.023 | 0.0227232 |  | MATCH |
| many fixed_share n=64 MNLRegret | Sec. 6.2 / macro Many fixed_share n=64 MNLRegret | 2.06 | 2.05861 | 0.0292 | MATCH |
| many fixed_share n=64 MNLAverage | Sec. 6.2 / macro Many fixed_share n=64 MNLAverage | 0.000 | 0.000102931 | 1.46e-06 | MATCH |
| many fixed_share n=64 MNLWrong | Sec. 6.2 / macro Many fixed_share n=64 MNLWrong | 0.0 | 0 | 0 | MATCH |
| many fixed_share n=64 ForcedRegret | Sec. 6.2 / macro Many fixed_share n=64 ForcedRegret | 22605 | 22605.2 | 4.51 | MATCH |
| many fixed_share n=64 ForcedAverage | Sec. 6.2 / macro Many fixed_share n=64 ForcedAverage | 1.130 | 1.13026 | 0.000225 | MATCH |
| many fixed_share n=64 ForcedWrong | Sec. 6.2 / macro Many fixed_share n=64 ForcedWrong | 0.0 | 0 | 0 | MATCH |
| many fixed_share n=64 UCBRegret | Sec. 6.2 / macro Many fixed_share n=64 UCBRegret | 37545 | 37545.2 | 0.896 | MATCH |
| many fixed_share n=64 UCBAverage | Sec. 6.2 / macro Many fixed_share n=64 UCBAverage | 1.877 | 1.87726 | 4.48e-05 | MATCH |
| many fixed_share n=64 AwareRegret | Sec. 6.2 / macro Many fixed_share n=64 AwareRegret | 1.99 | 1.98974 | 0.0169 | MATCH |
| many fixed_share n=64 AwareAverage | Sec. 6.2 / macro Many fixed_share n=64 AwareAverage | 0.000 | 9.94869e-05 | 8.47e-07 | MATCH |
| many fixed_share n=64 AwareWrong | Sec. 6.2 / macro Many fixed_share n=64 AwareWrong | 0.0 | 0 | 0 | MATCH |
| Fig. 3a fixed_gap n=2 | Fig. 3a | 0.8681593261 | 0.868159 | 0.00203 | MATCH |
| Fig. 3a fixed_gap n=4 | Fig. 3a | 0.8701912107 | 0.870191 | 0.00203 | MATCH |
| Fig. 3a fixed_gap n=8 | Fig. 3a | 0.8681206332 | 0.868121 | 0.00203 | MATCH |
| Fig. 3a fixed_gap n=16 | Fig. 3a | 0.8699031692 | 0.869903 | 0.00203 | MATCH |
| Fig. 3a fixed_gap n=32 | Fig. 3a | 0.8706403622 | 0.87064 | 0.00203 | MATCH |
| Fig. 3a fixed_gap n=64 | Fig. 3a | 0.8668654142 | 0.866865 | 0.00203 | MATCH |
| Fig. 3a fixed_share n=2 | Fig. 3a | 0.8702894792 | 0.870289 | 0.00203 | MATCH |
| Fig. 3a fixed_share n=4 | Fig. 3a | 1.28610373 | 1.2861 | 0.00182 | MATCH |
| Fig. 3a fixed_share n=8 | Fig. 3a | 1.583984752 | 1.58398 | 0.00147 | MATCH |
| Fig. 3a fixed_share n=16 | Fig. 3a | 1.762208759 | 1.76221 | 0.00112 | MATCH |
| Fig. 3a fixed_share n=32 | Fig. 3a | 1.860297285 | 1.8603 | 0.000821 | MATCH |
| Fig. 3a fixed_share n=64 | Fig. 3a | 1.912706713 | 1.91271 | 0.00059 | MATCH |
| Fig. 3b mnl_neutral n=2 | Fig. 3b | 0.2837666304 | 0.283767 | 0.0129 | MATCH |
| Fig. 3b mnl_neutral n=4 | Fig. 3b | 0.4781448187 | 0.478145 | 0.0137 | MATCH |
| Fig. 3b mnl_neutral n=8 | Fig. 3b | 0.5345497581 | 0.53455 | 0.0134 | MATCH |
| Fig. 3b mnl_neutral n=16 | Fig. 3b | 0.5857414783 | 0.585741 | 0.0129 | MATCH |
| Fig. 3b mnl_neutral n=32 | Fig. 3b | 0.5831503141 | 0.58315 | 0.0129 | MATCH |
| Fig. 3b mnl_neutral n=64 | Fig. 3b | 0.5874926965 | 0.587493 | 0.0128 | MATCH |
| Fig. 3b mnl_forced_06 n=2 | Fig. 3b | 0.2607128436 | 0.260713 | 0.000106 | MATCH |
| Fig. 3b mnl_forced_06 n=4 | Fig. 3b | 0.4014699326 | 0.40147 | 0.00171 | MATCH |
| Fig. 3b mnl_forced_06 n=8 | Fig. 3b | 0.5029581103 | 0.502958 | 0.00372 | MATCH |
| Fig. 3b mnl_forced_06 n=16 | Fig. 3b | 0.5615182316 | 0.561518 | 0.00447 | MATCH |
| Fig. 3b mnl_forced_06 n=32 | Fig. 3b | 0.5885159903 | 0.588516 | 0.00469 | MATCH |
| Fig. 3b mnl_forced_06 n=64 | Fig. 3b | 0.6020950898 | 0.602095 | 0.00479 | MATCH |
| Fig. 3b conversion_ucb1 n=2 | Fig. 3b | 0.01219418628 | 0.0121942 | 8.74e-05 | MATCH |
| Fig. 3b conversion_ucb1 n=4 | Fig. 3b | 0.03659574807 | 0.0365957 | 0.000147 | MATCH |
| Fig. 3b conversion_ucb1 n=8 | Fig. 3b | 0.08490804985 | 0.084908 | 0.000236 | MATCH |
| Fig. 3b conversion_ucb1 n=16 | Fig. 3b | 0.178869469 | 0.178869 | 0.000336 | MATCH |
| Fig. 3b conversion_ucb1 n=32 | Fig. 3b | 0.3545498327 | 0.35455 | 0.000494 | MATCH |
| Fig. 3b conversion_ucb1 n=64 | Fig. 3b | 0.630120264 | 0.63012 | 0.000598 | MATCH |
| Fig. 3b search_aware_mle n=2 | Fig. 3b | 8.7595617e-05 | 8.75956e-05 | 4.15e-06 | MATCH |
| Fig. 3b search_aware_mle n=4 | Fig. 3b | 0.0001947147742 | 0.000194715 | 6.72e-06 | MATCH |
| Fig. 3b search_aware_mle n=8 | Fig. 3b | 0.0002630037792 | 0.000263004 | 8.39e-06 | MATCH |
| Fig. 3b search_aware_mle n=16 | Fig. 3b | 0.000295282699 | 0.000295283 | 8.64e-06 | MATCH |
| Fig. 3b search_aware_mle n=32 | Fig. 3b | 0.0003106412173 | 0.000310641 | 9.18e-06 | MATCH |
| Fig. 3b search_aware_mle n=64 | Fig. 3b | 0.0003058687964 | 0.000305869 | 8.84e-06 | MATCH |
