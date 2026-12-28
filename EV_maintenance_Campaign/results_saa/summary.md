# Historical-week SAA



Results cover completed instances only. Training uses complete Monday weeks before February 2023 excluding the two Spring Festival weeks. Each scenario uses the common margin profile. The MILP averages singleton costs and pair interactions across weeks before optimization.

## Demand and capacity

The mean profile exceeds capacity in 16 of 36960 eligible zone-hours (0.043%). Historical shares range from 1.57% to 8.50%. The weeks starting January 16 and 23 were excluded. Total ratios use planning demand across all zones. Saturation is a fraction.

| week_start | total_ratio | saturation |
|---|---|---|
| 2022-09-05 | 1.0697 | 0.048891 |
| 2022-09-12 | 1.1502 | 0.078436 |
| 2022-09-19 | 1.1339 | 0.085038 |
| 2022-09-26 | 1.1113 | 0.081521 |
| 2022-10-03 | 1.0097 | 0.04099 |
| 2022-10-10 | 1.0405 | 0.056006 |
| 2022-10-17 | 1.0387 | 0.03382 |
| 2022-10-24 | 0.94443 | 0.030303 |
| 2022-10-31 | 0.99715 | 0.022835 |
| 2022-11-07 | 1.0351 | 0.055844 |
| 2022-11-14 | 1.0727 | 0.068506 |
| 2022-11-21 | 1.0331 | 0.058658 |
| 2022-11-28 | 1.0233 | 0.056764 |
| 2022-12-05 | 1.0564 | 0.070779 |
| 2022-12-12 | 1.1281 | 0.064529 |
| 2022-12-19 | 0.9773 | 0.01572 |
| 2022-12-26 | 1.0001 | 0.019183 |
| 2023-01-02 | 1.0445 | 0.051894 |
| 2023-01-09 | 0.93892 | 0.047186 |

## February density comparisons

Each seed contributes one paired observation averaged over four replays. Positive savings favor the first policy. Percentages divide the cost difference by the reference cost when it exceeds 1e-8 RMB. Intervals use Student’s t across seeds. Two-sided Wilcoxon tests use paired RMB differences with ties within 1e-8 removed (all ties give p = 1). Week wins count individual instance-weeks. Missing intervals indicate fewer than two ratios.

| solver | pattern | J | B | comparison | density | n | n_pct | mean_pct | lo | hi | p | mean_rmb | wins | weeks_won | weeks_n |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Gurobi | clustered | 10 | 2 | PAIR_SAA vs SEP_SAA | 0.11905 | 20 | 20 | -0.40359 | -12.401 | 11.594 | 0.16882 | 39.347 | 9 | 44 | 80 |
| Gurobi | clustered | 10 | 2 | SEP_SAA vs SEP_MEAN | 0.11905 | 20 | 20 | 31.576 | 3.2426 | 59.909 | 0.012079 | 2258.7 | 14 | 57 | 80 |
| Gurobi | clustered | 10 | 2 | PAIR_SAA vs PAIR_MEAN | 0.11905 | 20 | 20 | 43.973 | 21.828 | 66.118 | 0.00085068 | 2459.7 | 16 | 62 | 80 |
| Gurobi | clustered | 10 | 2 | PAIR_SAA vs NIGHT | 0.11905 | 20 | 20 | 31.291 | 5.5041 | 57.077 | 0.0023251 | 601.43 | 18 | 70 | 80 |
| Gurobi | clustered | 10 | 4 | PAIR_SAA vs SEP_SAA | 0.059524 | 20 | 20 | 1.6922 | -10.861 | 14.245 | 0.12973 | 65.862 | 10 | 47 | 80 |
| Gurobi | clustered | 10 | 4 | SEP_SAA vs SEP_MEAN | 0.059524 | 20 | 20 | 31.304 | 3.6618 | 58.947 | 0.021484 | 2547.6 | 14 | 54 | 80 |
| Gurobi | clustered | 10 | 4 | PAIR_SAA vs PAIR_MEAN | 0.059524 | 20 | 20 | 46.031 | 23.569 | 68.493 | 0.00085068 | 2743.8 | 16 | 62 | 80 |
| Gurobi | clustered | 10 | 4 | PAIR_SAA vs NIGHT | 0.059524 | 20 | 20 | 30.738 | -9.9515 | 71.427 | 0.00048256 | 996.68 | 17 | 68 | 80 |
| Gurobi | clustered | 10 | 8 | PAIR_SAA vs SEP_SAA | 0.029762 | 20 | 20 | 3.5133 | -9.3215 | 16.348 | 0.039536 | 71.286 | 12 | 51 | 80 |
| Gurobi | clustered | 10 | 8 | SEP_SAA vs SEP_MEAN | 0.029762 | 20 | 20 | 31.085 | 3.5344 | 58.635 | 0.021484 | 2446.4 | 14 | 54 | 80 |
| Gurobi | clustered | 10 | 8 | PAIR_SAA vs PAIR_MEAN | 0.029762 | 20 | 20 | 40.049 | 17.93 | 62.168 | 0.0019855 | 2342.5 | 16 | 58 | 80 |
| Gurobi | clustered | 10 | 8 | PAIR_SAA vs NIGHT | 0.029762 | 20 | 20 | 14.857 | -86.341 | 116.06 | 0.00032234 | 1781.3 | 18 | 74 | 80 |
| Gurobi | clustered | 20 | 2 | PAIR_SAA vs SEP_SAA | 0.2381 | 20 | 20 | 5.0549 | 0.67945 | 9.4303 | 0.022987 | 74.204 | 14 | 54 | 80 |
| Gurobi | clustered | 20 | 2 | SEP_SAA vs SEP_MEAN | 0.2381 | 20 | 20 | 56.079 | 37.213 | 74.945 | 6.2943e-05 | 4201.7 | 17 | 69 | 80 |
| Gurobi | clustered | 20 | 2 | PAIR_SAA vs PAIR_MEAN | 0.2381 | 20 | 20 | 59.78 | 42.477 | 77.084 | 9.5367e-06 | 4739.7 | 19 | 73 | 80 |
| Gurobi | clustered | 20 | 2 | PAIR_SAA vs NIGHT | 0.2381 | 20 | 20 | 39.843 | 17.82 | 61.866 | 0.00032234 | 999.16 | 19 | 73 | 80 |
| Gurobi | clustered | 20 | 4 | PAIR_SAA vs SEP_SAA | 0.11905 | 20 | 20 | 9.6313 | 3.3142 | 15.948 | 0.020412 | 163.3 | 13 | 58 | 80 |
| Gurobi | clustered | 20 | 4 | SEP_SAA vs SEP_MEAN | 0.11905 | 20 | 20 | 52.62 | 31.511 | 73.729 | 0.00032234 | 4595.6 | 16 | 66 | 80 |
| Gurobi | clustered | 20 | 4 | PAIR_SAA vs PAIR_MEAN | 0.11905 | 20 | 20 | 59.913 | 42.167 | 77.66 | 5.722e-06 | 5255.8 | 19 | 74 | 80 |
| Gurobi | clustered | 20 | 4 | PAIR_SAA vs NIGHT | 0.11905 | 20 | 20 | 50.025 | 29.123 | 70.927 | 8.2016e-05 | 1659 | 19 | 74 | 80 |
| Gurobi | clustered | 20 | 8 | PAIR_SAA vs SEP_SAA | 0.059524 | 20 | 20 | 11.326 | 5.3418 | 17.311 | 0.0016937 | 177.38 | 15 | 60 | 80 |
| Gurobi | clustered | 20 | 8 | SEP_SAA vs SEP_MEAN | 0.059524 | 20 | 20 | 52.788 | 31.423 | 74.152 | 0.00039482 | 4910.9 | 16 | 65 | 80 |
| Gurobi | clustered | 20 | 8 | PAIR_SAA vs PAIR_MEAN | 0.059524 | 20 | 20 | 60.419 | 42.527 | 78.311 | 5.722e-06 | 5612.5 | 19 | 74 | 80 |
| Gurobi | clustered | 20 | 8 | PAIR_SAA vs NIGHT | 0.059524 | 20 | 20 | 56.657 | 32.274 | 81.04 | 6.2943e-05 | 2383.7 | 19 | 75 | 80 |
| Gurobi | clustered | 40 | 2 | PAIR_SAA vs SEP_SAA | 0.47619 | 20 | 20 | 0.19136 | -3.1708 | 3.5535 | 0.24125 | 0.058381 | 15 | 50 | 80 |
| Gurobi | clustered | 40 | 2 | SEP_SAA vs SEP_MEAN | 0.47619 | 20 | 20 | 67.616 | 56.262 | 78.971 | 1.9073e-06 | 9753.4 | 20 | 79 | 80 |
| Gurobi | clustered | 40 | 2 | PAIR_SAA vs PAIR_MEAN | 0.47619 | 20 | 20 | 65.135 | 51.636 | 78.633 | 3.8147e-06 | 9526.4 | 19 | 75 | 80 |
| Gurobi | clustered | 40 | 2 | PAIR_SAA vs NIGHT | 0.47619 | 20 | 20 | 45.698 | 36.094 | 55.302 | 3.8147e-06 | 2062.6 | 19 | 75 | 80 |
| Gurobi | clustered | 40 | 4 | PAIR_SAA vs SEP_SAA | 0.2381 | 20 | 20 | 8.7008 | 2.8076 | 14.594 | 0.0063896 | 254.36 | 14 | 62 | 80 |
| Gurobi | clustered | 40 | 4 | SEP_SAA vs SEP_MEAN | 0.2381 | 20 | 20 | 67.733 | 55.701 | 79.765 | 1.9073e-06 | 12367 | 20 | 77 | 80 |
| Gurobi | clustered | 40 | 4 | PAIR_SAA vs PAIR_MEAN | 0.2381 | 20 | 20 | 69.547 | 57.295 | 81.798 | 3.8147e-06 | 11967 | 19 | 77 | 80 |
| Gurobi | clustered | 40 | 4 | PAIR_SAA vs NIGHT | 0.2381 | 20 | 20 | 27.038 | -10.001 | 64.077 | 0.00026131 | 1973.8 | 18 | 74 | 80 |
| Gurobi | clustered | 40 | 8 | PAIR_SAA vs SEP_SAA | 0.11905 | 20 | 20 | 7.5073 | -0.093844 | 15.108 | 0.097307 | 183.23 | 15 | 65 | 80 |
| Gurobi | clustered | 40 | 8 | SEP_SAA vs SEP_MEAN | 0.11905 | 20 | 20 | 67.56 | 54.771 | 80.349 | 1.9073e-06 | 12409 | 20 | 78 | 80 |
| Gurobi | clustered | 40 | 8 | PAIR_SAA vs PAIR_MEAN | 0.11905 | 20 | 20 | 72.442 | 62.538 | 82.345 | 1.9073e-06 | 12293 | 20 | 79 | 80 |
| Gurobi | clustered | 40 | 8 | PAIR_SAA vs NIGHT | 0.11905 | 20 | 20 | 43.125 | 18.143 | 68.106 | 0.00013351 | 2798.4 | 18 | 74 | 80 |
| Gurobi | clustered | 80 | 4 | PAIR_SAA vs SEP_SAA | 0.47619 | 20 | 20 | 6.6166 | 4.2684 | 8.9649 | 9.5367e-06 | 335.52 | 18 | 71 | 80 |
| Gurobi | clustered | 80 | 4 | SEP_SAA vs SEP_MEAN | 0.47619 | 20 | 20 | 72.071 | 65.101 | 79.04 | 1.9073e-06 | 18863 | 20 | 80 | 80 |
| Gurobi | clustered | 80 | 4 | PAIR_SAA vs PAIR_MEAN | 0.47619 | 20 | 20 | 70.288 | 61.285 | 79.29 | 1.9073e-06 | 18077 | 20 | 80 | 80 |
| Gurobi | clustered | 80 | 4 | PAIR_SAA vs NIGHT | 0.47619 | 20 | 20 | 45.926 | 40.372 | 51.48 | 1.9073e-06 | 4304.2 | 20 | 79 | 80 |
| Gurobi | clustered | 80 | 8 | PAIR_SAA vs SEP_SAA | 0.2381 | 20 | 20 | 9.1828 | 4.7073 | 13.658 | 0.00048256 | 513.72 | 17 | 67 | 80 |
| Gurobi | clustered | 80 | 8 | SEP_SAA vs SEP_MEAN | 0.2381 | 20 | 20 | 72.186 | 62.828 | 81.543 | 1.9073e-06 | 23852 | 20 | 80 | 80 |
| Gurobi | clustered | 80 | 8 | PAIR_SAA vs PAIR_MEAN | 0.2381 | 20 | 20 | 73.741 | 66.126 | 81.356 | 1.9073e-06 | 21563 | 20 | 80 | 80 |
| Gurobi | clustered | 80 | 8 | PAIR_SAA vs NIGHT | 0.2381 | 20 | 20 | 46.148 | 37.098 | 55.197 | 3.8147e-06 | 4754 | 19 | 75 | 80 |
| Gurobi | clustered | 160 | 8 | PAIR_SAA vs SEP_SAA | 0.47619 | 20 | 20 | 9.7174 | 7.7409 | 11.694 | 1.9073e-06 | 1012.1 | 20 | 65 | 80 |
| Gurobi | clustered | 160 | 8 | SEP_SAA vs SEP_MEAN | 0.47619 | 20 | 20 | 80.973 | 79.676 | 82.269 | 1.9073e-06 | 45396 | 20 | 80 | 80 |
| Gurobi | clustered | 160 | 8 | PAIR_SAA vs PAIR_MEAN | 0.47619 | 20 | 20 | 82.348 | 81.017 | 83.678 | 1.9073e-06 | 44906 | 20 | 80 | 80 |
| Gurobi | clustered | 160 | 8 | PAIR_SAA vs NIGHT | 0.47619 | 20 | 20 | 48.97 | 45.564 | 52.375 | 1.9073e-06 | 9249.7 | 20 | 80 | 80 |
| Gurobi | dispersed | 10 | 2 | PAIR_SAA vs SEP_SAA | 0.11905 | 20 | 20 | 0.23745 | -0.25954 | 0.73445 | 1 | 0.87531 | 1 | 3 | 80 |
| Gurobi | dispersed | 10 | 2 | SEP_SAA vs SEP_MEAN | 0.11905 | 20 | 20 | 79.266 | 70.537 | 87.996 | 1.9073e-06 | 3005.1 | 20 | 76 | 80 |
| Gurobi | dispersed | 10 | 2 | PAIR_SAA vs PAIR_MEAN | 0.11905 | 20 | 20 | 79.328 | 70.574 | 88.082 | 1.9073e-06 | 3192.7 | 20 | 76 | 80 |
| Gurobi | dispersed | 10 | 2 | PAIR_SAA vs NIGHT | 0.11905 | 20 | 20 | 55.943 | 46.672 | 65.215 | 1.9073e-06 | 701.21 | 20 | 75 | 80 |
| Gurobi | dispersed | 10 | 4 | PAIR_SAA vs SEP_SAA | 0.059524 | 20 | 20 | 0.24843 | -0.27154 | 0.76841 | 1 | 0.87531 | 1 | 3 | 80 |
| Gurobi | dispersed | 10 | 4 | SEP_SAA vs SEP_MEAN | 0.059524 | 20 | 20 | 81.096 | 73.156 | 89.037 | 1.9073e-06 | 3195.7 | 20 | 75 | 80 |
| Gurobi | dispersed | 10 | 4 | PAIR_SAA vs PAIR_MEAN | 0.059524 | 20 | 20 | 81.146 | 73.19 | 89.102 | 1.9073e-06 | 3312.6 | 20 | 75 | 80 |
| Gurobi | dispersed | 10 | 4 | PAIR_SAA vs NIGHT | 0.059524 | 20 | 20 | 53.711 | 43.241 | 64.18 | 1.9073e-06 | 666.18 | 20 | 75 | 80 |
| Gurobi | dispersed | 10 | 8 | PAIR_SAA vs SEP_SAA | 0.029762 | 20 | 20 | 0.24843 | -0.27154 | 0.76841 | 1 | 0.87531 | 1 | 3 | 80 |
| Gurobi | dispersed | 10 | 8 | SEP_SAA vs SEP_MEAN | 0.029762 | 20 | 20 | 74.67 | 62.754 | 86.586 | 1.9073e-06 | 2924.5 | 20 | 70 | 80 |
| Gurobi | dispersed | 10 | 8 | PAIR_SAA vs PAIR_MEAN | 0.029762 | 20 | 20 | 70.985 | 55.405 | 86.566 | 5.722e-06 | 2996.5 | 19 | 69 | 80 |
| Gurobi | dispersed | 10 | 8 | PAIR_SAA vs NIGHT | 0.029762 | 20 | 20 | 49.431 | 36.99 | 61.872 | 3.8147e-06 | 646.07 | 19 | 72 | 80 |
| Gurobi | dispersed | 20 | 2 | PAIR_SAA vs SEP_SAA | 0.2381 | 20 | 20 | 0.23094 | -2.648 | 3.1099 | 0.875 | 4.8427 | 3 | 14 | 80 |
| Gurobi | dispersed | 20 | 2 | SEP_SAA vs SEP_MEAN | 0.2381 | 20 | 20 | 80.839 | 75.55 | 86.129 | 1.9073e-06 | 5474.1 | 20 | 77 | 80 |
| Gurobi | dispersed | 20 | 2 | PAIR_SAA vs PAIR_MEAN | 0.2381 | 20 | 20 | 80.959 | 75.693 | 86.224 | 1.9073e-06 | 5478.9 | 20 | 77 | 80 |
| Gurobi | dispersed | 20 | 2 | PAIR_SAA vs NIGHT | 0.2381 | 20 | 20 | 35.449 | 18.758 | 52.141 | 0.00026131 | 893.51 | 18 | 63 | 80 |
| Gurobi | dispersed | 20 | 4 | PAIR_SAA vs SEP_SAA | 0.11905 | 20 | 20 | 2.0832 | -0.64547 | 4.8119 | 0.125 | 18.479 | 4 | 12 | 80 |
| Gurobi | dispersed | 20 | 4 | SEP_SAA vs SEP_MEAN | 0.11905 | 20 | 20 | 82.229 | 77.299 | 87.159 | 1.9073e-06 | 5713.7 | 20 | 78 | 80 |
| Gurobi | dispersed | 20 | 4 | PAIR_SAA vs PAIR_MEAN | 0.11905 | 20 | 20 | 82.532 | 77.575 | 87.488 | 1.9073e-06 | 5728.2 | 20 | 78 | 80 |
| Gurobi | dispersed | 20 | 4 | PAIR_SAA vs NIGHT | 0.11905 | 20 | 20 | 29.398 | -8.8824 | 67.678 | 0.00058556 | 984.29 | 17 | 69 | 80 |
| Gurobi | dispersed | 20 | 8 | PAIR_SAA vs SEP_SAA | 0.059524 | 20 | 20 | 3.0927 | -0.94307 | 7.1284 | 0.125 | 33.669 | 4 | 12 | 80 |
| Gurobi | dispersed | 20 | 8 | SEP_SAA vs SEP_MEAN | 0.059524 | 20 | 20 | 82.943 | 78.213 | 87.674 | 1.9073e-06 | 6264.5 | 20 | 79 | 80 |
| Gurobi | dispersed | 20 | 8 | PAIR_SAA vs PAIR_MEAN | 0.059524 | 20 | 20 | 83.579 | 78.984 | 88.174 | 1.9073e-06 | 6294.2 | 20 | 79 | 80 |
| Gurobi | dispersed | 20 | 8 | PAIR_SAA vs NIGHT | 0.059524 | 20 | 20 | 34.988 | 7.0242 | 62.952 | 0.00026131 | 963.75 | 19 | 69 | 80 |
| Gurobi | dispersed | 40 | 2 | PAIR_SAA vs SEP_SAA | 0.47619 | 20 | 20 | -0.045836 | -3.7135 | 3.6218 | 0.1748 | 22.193 | 8 | 32 | 80 |
| Gurobi | dispersed | 40 | 2 | SEP_SAA vs SEP_MEAN | 0.47619 | 20 | 20 | 81.951 | 77.554 | 86.347 | 1.9073e-06 | 11189 | 20 | 80 | 80 |
| Gurobi | dispersed | 40 | 2 | PAIR_SAA vs PAIR_MEAN | 0.47619 | 20 | 20 | 81.79 | 77.428 | 86.151 | 1.9073e-06 | 11040 | 20 | 80 | 80 |
| Gurobi | dispersed | 40 | 2 | PAIR_SAA vs NIGHT | 0.47619 | 20 | 20 | 44.498 | 31.919 | 57.076 | 1.3351e-05 | 2121.1 | 18 | 73 | 80 |
| Gurobi | dispersed | 40 | 4 | PAIR_SAA vs SEP_SAA | 0.2381 | 20 | 20 | 0.73058 | -3.6033 | 5.0645 | 0.039536 | 57.608 | 13 | 52 | 80 |
| Gurobi | dispersed | 40 | 4 | SEP_SAA vs SEP_MEAN | 0.2381 | 20 | 20 | 82.354 | 78.365 | 86.342 | 1.9073e-06 | 11684 | 20 | 80 | 80 |
| Gurobi | dispersed | 40 | 4 | PAIR_SAA vs PAIR_MEAN | 0.2381 | 20 | 20 | 83.153 | 79.616 | 86.69 | 1.9073e-06 | 11848 | 20 | 80 | 80 |
| Gurobi | dispersed | 40 | 4 | PAIR_SAA vs NIGHT | 0.2381 | 20 | 20 | 42.08 | 30.195 | 53.965 | 1.3351e-05 | 1786 | 19 | 72 | 80 |
| Gurobi | dispersed | 40 | 8 | PAIR_SAA vs SEP_SAA | 0.11905 | 20 | 20 | 3.0141 | 1.0283 | 4.9999 | 0.00041962 | 83.395 | 15 | 54 | 80 |
| Gurobi | dispersed | 40 | 8 | SEP_SAA vs SEP_MEAN | 0.11905 | 20 | 20 | 83.466 | 79.416 | 87.517 | 1.9073e-06 | 12527 | 20 | 80 | 80 |
| Gurobi | dispersed | 40 | 8 | PAIR_SAA vs PAIR_MEAN | 0.11905 | 20 | 20 | 84.333 | 80.496 | 88.17 | 1.9073e-06 | 12874 | 20 | 80 | 80 |
| Gurobi | dispersed | 40 | 8 | PAIR_SAA vs NIGHT | 0.11905 | 20 | 20 | 46.716 | 35.419 | 58.013 | 9.5367e-06 | 2081.2 | 18 | 73 | 80 |
| Gurobi | dispersed | 80 | 4 | PAIR_SAA vs SEP_SAA | 0.47619 | 20 | 20 | 5.2165 | 2.4764 | 7.9565 | 0.00096512 | 301 | 17 | 67 | 80 |
| Gurobi | dispersed | 80 | 4 | SEP_SAA vs SEP_MEAN | 0.47619 | 20 | 20 | 77.304 | 74.347 | 80.261 | 1.9073e-06 | 19335 | 20 | 80 | 80 |
| Gurobi | dispersed | 80 | 4 | PAIR_SAA vs PAIR_MEAN | 0.47619 | 20 | 20 | 77.802 | 75.421 | 80.184 | 1.9073e-06 | 18400 | 20 | 80 | 80 |
| Gurobi | dispersed | 80 | 4 | PAIR_SAA vs NIGHT | 0.47619 | 20 | 20 | 42.755 | 38.237 | 47.272 | 1.9073e-06 | 3879.4 | 20 | 77 | 80 |
| Gurobi | dispersed | 80 | 8 | PAIR_SAA vs SEP_SAA | 0.2381 | 20 | 20 | 4.6986 | 2.3567 | 7.0405 | 0.00070763 | 266.54 | 16 | 67 | 80 |
| Gurobi | dispersed | 80 | 8 | SEP_SAA vs SEP_MEAN | 0.2381 | 20 | 20 | 80.114 | 77.776 | 82.453 | 1.9073e-06 | 22083 | 20 | 80 | 80 |
| Gurobi | dispersed | 80 | 8 | PAIR_SAA vs PAIR_MEAN | 0.2381 | 20 | 20 | 80.729 | 78.207 | 83.25 | 1.9073e-06 | 22130 | 20 | 80 | 80 |
| Gurobi | dispersed | 80 | 8 | PAIR_SAA vs NIGHT | 0.2381 | 20 | 20 | 35.633 | 27.065 | 44.2 | 1.9073e-06 | 3097.4 | 20 | 68 | 80 |
| Gurobi | dispersed | 160 | 8 | PAIR_SAA vs SEP_SAA | 0.47619 | 20 | 20 | 8.1902 | 5.3649 | 11.015 | 6.2943e-05 | 962.17 | 18 | 65 | 80 |
| Gurobi | dispersed | 160 | 8 | SEP_SAA vs SEP_MEAN | 0.47619 | 20 | 20 | 77.899 | 76.318 | 79.48 | 1.9073e-06 | 40310 | 20 | 80 | 80 |
| Gurobi | dispersed | 160 | 8 | PAIR_SAA vs PAIR_MEAN | 0.47619 | 20 | 20 | 77.519 | 74.646 | 80.392 | 1.9073e-06 | 37454 | 20 | 80 | 80 |
| Gurobi | dispersed | 160 | 8 | PAIR_SAA vs NIGHT | 0.47619 | 20 | 20 | 44.86 | 40.919 | 48.801 | 1.9073e-06 | 8623.9 | 20 | 79 | 80 |

## In-sample truncation

Error is pairwise prediction minus mean full-oracle cost.

No truncation checks recorded.

## Tactical decisions

Each planner minimizes pairwise SAA disruption plus delay and crew cost over its own schedules. Regret compares its realized total over February weeks 1 through W with the lowest realized total across both policies and all available crew and horizon choices for that seed and price. Amounts are in RMB. The disruption table excludes delay and crew costs.

### Choices

| solver | delta | c_crew | planner | B | W | count | frequency |
|---|---|---|---|---|---|---|---|
| Gurobi | 0 | 0 | PAIR_SAA | 2 | 4 | 1 | 0.05 |
| Gurobi | 0 | 0 | PAIR_SAA | 3 | 3 | 3 | 0.15 |
| Gurobi | 0 | 0 | PAIR_SAA | 3 | 4 | 4 | 0.2 |
| Gurobi | 0 | 0 | PAIR_SAA | 4 | 3 | 3 | 0.15 |
| Gurobi | 0 | 0 | PAIR_SAA | 4 | 4 | 1 | 0.05 |
| Gurobi | 0 | 0 | PAIR_SAA | 6 | 3 | 1 | 0.05 |
| Gurobi | 0 | 0 | PAIR_SAA | 6 | 4 | 1 | 0.05 |
| Gurobi | 0 | 0 | PAIR_SAA | 8 | 3 | 3 | 0.15 |
| Gurobi | 0 | 0 | PAIR_SAA | 8 | 4 | 3 | 0.15 |
| Gurobi | 0 | 0 | SEP_SAA | 4 | 2 | 1 | 0.05 |
| Gurobi | 0 | 0 | SEP_SAA | 4 | 3 | 3 | 0.15 |
| Gurobi | 0 | 0 | SEP_SAA | 6 | 2 | 5 | 0.25 |
| Gurobi | 0 | 0 | SEP_SAA | 6 | 3 | 1 | 0.05 |
| Gurobi | 0 | 0 | SEP_SAA | 8 | 1 | 1 | 0.05 |
| Gurobi | 0 | 0 | SEP_SAA | 8 | 2 | 8 | 0.4 |
| Gurobi | 0 | 0 | SEP_SAA | 8 | 3 | 1 | 0.05 |
| Gurobi | 0 | 100 | PAIR_SAA | 2 | 2 | 12 | 0.6 |
| Gurobi | 0 | 100 | PAIR_SAA | 3 | 1 | 2 | 0.1 |
| Gurobi | 0 | 100 | PAIR_SAA | 8 | 1 | 6 | 0.3 |
| Gurobi | 0 | 100 | SEP_SAA | 2 | 2 | 1 | 0.05 |
| Gurobi | 0 | 100 | SEP_SAA | 3 | 1 | 12 | 0.6 |
| Gurobi | 0 | 100 | SEP_SAA | 4 | 1 | 7 | 0.35 |
| Gurobi | 0 | 250 | PAIR_SAA | 3 | 1 | 15 | 0.75 |
| Gurobi | 0 | 250 | PAIR_SAA | 8 | 1 | 5 | 0.25 |
| Gurobi | 0 | 250 | SEP_SAA | 3 | 1 | 18 | 0.9 |
| Gurobi | 0 | 250 | SEP_SAA | 4 | 1 | 2 | 0.1 |
| Gurobi | 0 | 500 | PAIR_SAA | 3 | 1 | 20 | 1 |
| Gurobi | 0 | 500 | SEP_SAA | 3 | 1 | 20 | 1 |
| Gurobi | 0 | 1000 | PAIR_SAA | 3 | 1 | 20 | 1 |
| Gurobi | 0 | 1000 | SEP_SAA | 3 | 1 | 20 | 1 |
| Gurobi | 0 | 2000 | PAIR_SAA | 3 | 1 | 20 | 1 |
| Gurobi | 0 | 2000 | SEP_SAA | 3 | 1 | 20 | 1 |
| Gurobi | 100 | 0 | PAIR_SAA | 8 | 1 | 16 | 0.8 |
| Gurobi | 100 | 0 | PAIR_SAA | 8 | 2 | 2 | 0.1 |
| Gurobi | 100 | 0 | PAIR_SAA | 8 | 3 | 1 | 0.05 |
| Gurobi | 100 | 0 | PAIR_SAA | 8 | 4 | 1 | 0.05 |
| Gurobi | 100 | 0 | SEP_SAA | 8 | 1 | 20 | 1 |
| Gurobi | 100 | 100 | PAIR_SAA | 6 | 1 | 9 | 0.45 |
| Gurobi | 100 | 100 | PAIR_SAA | 8 | 1 | 11 | 0.55 |
| Gurobi | 100 | 100 | SEP_SAA | 6 | 1 | 8 | 0.4 |
| Gurobi | 100 | 100 | SEP_SAA | 8 | 1 | 12 | 0.6 |
| Gurobi | 100 | 250 | PAIR_SAA | 4 | 1 | 14 | 0.7 |
| Gurobi | 100 | 250 | PAIR_SAA | 8 | 1 | 6 | 0.3 |
| Gurobi | 100 | 250 | SEP_SAA | 4 | 1 | 14 | 0.7 |
| Gurobi | 100 | 250 | SEP_SAA | 6 | 1 | 6 | 0.3 |
| Gurobi | 100 | 500 | PAIR_SAA | 3 | 1 | 9 | 0.45 |
| Gurobi | 100 | 500 | PAIR_SAA | 4 | 1 | 6 | 0.3 |
| Gurobi | 100 | 500 | PAIR_SAA | 8 | 1 | 5 | 0.25 |
| Gurobi | 100 | 500 | SEP_SAA | 3 | 1 | 12 | 0.6 |
| Gurobi | 100 | 500 | SEP_SAA | 4 | 1 | 8 | 0.4 |
| Gurobi | 100 | 1000 | PAIR_SAA | 3 | 1 | 20 | 1 |
| Gurobi | 100 | 1000 | SEP_SAA | 3 | 1 | 20 | 1 |
| Gurobi | 100 | 2000 | PAIR_SAA | 3 | 1 | 20 | 1 |
| Gurobi | 100 | 2000 | SEP_SAA | 3 | 1 | 20 | 1 |
| Gurobi | 300 | 0 | PAIR_SAA | 8 | 1 | 17 | 0.85 |
| Gurobi | 300 | 0 | PAIR_SAA | 8 | 2 | 1 | 0.05 |
| Gurobi | 300 | 0 | PAIR_SAA | 8 | 3 | 2 | 0.1 |
| Gurobi | 300 | 0 | SEP_SAA | 8 | 1 | 20 | 1 |
| Gurobi | 300 | 100 | PAIR_SAA | 8 | 1 | 20 | 1 |
| Gurobi | 300 | 100 | SEP_SAA | 8 | 1 | 20 | 1 |
| Gurobi | 300 | 250 | PAIR_SAA | 8 | 1 | 20 | 1 |
| Gurobi | 300 | 250 | SEP_SAA | 8 | 1 | 20 | 1 |
| Gurobi | 300 | 500 | PAIR_SAA | 6 | 1 | 14 | 0.7 |
| Gurobi | 300 | 500 | PAIR_SAA | 8 | 1 | 6 | 0.3 |
| Gurobi | 300 | 500 | SEP_SAA | 6 | 1 | 18 | 0.9 |
| Gurobi | 300 | 500 | SEP_SAA | 8 | 1 | 2 | 0.1 |
| Gurobi | 300 | 1000 | PAIR_SAA | 4 | 1 | 16 | 0.8 |
| Gurobi | 300 | 1000 | PAIR_SAA | 6 | 1 | 1 | 0.05 |
| Gurobi | 300 | 1000 | PAIR_SAA | 8 | 1 | 3 | 0.15 |
| Gurobi | 300 | 1000 | SEP_SAA | 4 | 1 | 20 | 1 |
| Gurobi | 300 | 2000 | PAIR_SAA | 3 | 1 | 16 | 0.8 |
| Gurobi | 300 | 2000 | PAIR_SAA | 4 | 1 | 4 | 0.2 |
| Gurobi | 300 | 2000 | SEP_SAA | 3 | 1 | 16 | 0.8 |
| Gurobi | 300 | 2000 | SEP_SAA | 4 | 1 | 4 | 0.2 |

### Regret

| solver | delta | c_crew | planner | n | min_options | mean_regret | max_regret | mean_realized |
|---|---|---|---|---|---|---|---|---|
| Gurobi | 0 | 0 | PAIR_SAA | 20 | 19 | 1994.1 | 9695.2 | 4663.6 |
| Gurobi | 0 | 0 | SEP_SAA | 20 | 19 | 1347.8 | 6064.3 | 4017.4 |
| Gurobi | 0 | 100 | PAIR_SAA | 20 | 19 | 1392.1 | 5396.6 | 4597.4 |
| Gurobi | 0 | 100 | SEP_SAA | 20 | 19 | 1156.9 | 6062 | 4362.2 |
| Gurobi | 0 | 250 | PAIR_SAA | 20 | 19 | 1100.2 | 5609.3 | 4936.6 |
| Gurobi | 0 | 250 | SEP_SAA | 20 | 19 | 839.22 | 3856.4 | 4675.6 |
| Gurobi | 0 | 500 | PAIR_SAA | 20 | 19 | 952.2 | 3987.2 | 5688.6 |
| Gurobi | 0 | 500 | SEP_SAA | 20 | 19 | 734.53 | 3869.9 | 5470.9 |
| Gurobi | 0 | 1000 | PAIR_SAA | 20 | 19 | 664.04 | 2487.2 | 7188.6 |
| Gurobi | 0 | 1000 | SEP_SAA | 20 | 19 | 446.37 | 2369.9 | 6970.9 |
| Gurobi | 0 | 2000 | PAIR_SAA | 20 | 19 | 399.85 | 1640.6 | 10189 |
| Gurobi | 0 | 2000 | SEP_SAA | 20 | 19 | 182.18 | 824.11 | 9970.9 |
| Gurobi | 100 | 0 | PAIR_SAA | 20 | 19 | 6.3193 | 53.534 | 5548.2 |
| Gurobi | 100 | 0 | SEP_SAA | 20 | 19 | 1704.7 | 4818.5 | 7246.6 |
| Gurobi | 100 | 100 | PAIR_SAA | 20 | 19 | 65.736 | 279.77 | 6302 |
| Gurobi | 100 | 100 | SEP_SAA | 20 | 19 | 1718.5 | 4803.7 | 7954.8 |
| Gurobi | 100 | 250 | PAIR_SAA | 20 | 19 | 236.73 | 1136.2 | 7313.6 |
| Gurobi | 100 | 250 | SEP_SAA | 20 | 19 | 1398.6 | 4852.9 | 8475.5 |
| Gurobi | 100 | 500 | PAIR_SAA | 20 | 19 | 260.69 | 766.57 | 8496.8 |
| Gurobi | 100 | 500 | SEP_SAA | 20 | 19 | 1272.1 | 4415.6 | 9508.2 |
| Gurobi | 100 | 1000 | PAIR_SAA | 20 | 19 | 146.83 | 949.84 | 10303 |
| Gurobi | 100 | 1000 | SEP_SAA | 20 | 19 | 419.98 | 1146.5 | 10576 |
| Gurobi | 100 | 2000 | PAIR_SAA | 20 | 19 | 3.9689 | 79.378 | 13303 |
| Gurobi | 100 | 2000 | SEP_SAA | 20 | 19 | 277.11 | 1146.5 | 13576 |
| Gurobi | 300 | 0 | PAIR_SAA | 20 | 19 | 13.463 | 136.05 | 8425.1 |
| Gurobi | 300 | 0 | SEP_SAA | 20 | 19 | 1376.8 | 2734.1 | 9788.5 |
| Gurobi | 300 | 100 | PAIR_SAA | 20 | 19 | 13.119 | 136.05 | 9225.1 |
| Gurobi | 300 | 100 | SEP_SAA | 20 | 19 | 1376.5 | 2734.1 | 10588 |
| Gurobi | 300 | 250 | PAIR_SAA | 20 | 19 | 60.276 | 523.54 | 10425 |
| Gurobi | 300 | 250 | SEP_SAA | 20 | 19 | 1423.6 | 2814.5 | 11788 |
| Gurobi | 300 | 500 | PAIR_SAA | 20 | 19 | 404.9 | 1366.6 | 12336 |
| Gurobi | 300 | 500 | SEP_SAA | 20 | 19 | 1601.4 | 3785 | 13533 |
| Gurobi | 300 | 1000 | PAIR_SAA | 20 | 19 | 376.24 | 3118.6 | 14787 |
| Gurobi | 300 | 1000 | SEP_SAA | 20 | 19 | 1833.2 | 5812.7 | 16244 |
| Gurobi | 300 | 2000 | PAIR_SAA | 20 | 19 | 429.8 | 4174.1 | 18484 |
| Gurobi | 300 | 2000 | SEP_SAA | 20 | 19 | 1658.9 | 6812.7 | 19713 |

### Disruption

| solver | delta | W | B | policy | n | predicted | realized |
|---|---|---|---|---|---|---|---|
| Gurobi | 0 | 1 | 3 | PAIR_SAA | 20 | 4946.7 | 4188.6 |
| Gurobi | 0 | 1 | 3 | SEP_SAA | 20 | 5381.1 | 3970.9 |
| Gurobi | 0 | 1 | 4 | PAIR_SAA | 20 | 4830.4 | 3919.4 |
| Gurobi | 0 | 1 | 4 | SEP_SAA | 20 | 5275.6 | 3701.8 |
| Gurobi | 0 | 1 | 6 | PAIR_SAA | 20 | 4769.9 | 3388.8 |
| Gurobi | 0 | 1 | 6 | SEP_SAA | 20 | 5369.2 | 3945 |
| Gurobi | 0 | 1 | 8 | PAIR_SAA | 20 | 4443.9 | 3549.6 |
| Gurobi | 0 | 1 | 8 | SEP_SAA | 20 | 5420.3 | 3990.6 |
| Gurobi | 0 | 2 | 2 | PAIR_SAA | 20 | 4788.7 | 4511 |
| Gurobi | 0 | 2 | 2 | SEP_SAA | 20 | 5014.7 | 4521.6 |
| Gurobi | 0 | 2 | 3 | PAIR_SAA | 20 | 4752.8 | 4225.1 |
| Gurobi | 0 | 2 | 3 | SEP_SAA | 20 | 5136.7 | 4462.1 |
| Gurobi | 0 | 2 | 4 | PAIR_SAA | 20 | 4747.8 | 4306 |
| Gurobi | 0 | 2 | 4 | SEP_SAA | 20 | 5181.8 | 4126.9 |
| Gurobi | 0 | 2 | 6 | PAIR_SAA | 20 | 4716.5 | 4266.7 |
| Gurobi | 0 | 2 | 6 | SEP_SAA | 20 | 5242.4 | 4004.4 |
| Gurobi | 0 | 2 | 8 | PAIR_SAA | 20 | 4391 | 4252.6 |
| Gurobi | 0 | 2 | 8 | SEP_SAA | 20 | 5330.1 | 3875.3 |
| Gurobi | 0 | 3 | 2 | PAIR_SAA | 20 | 4751.7 | 3958.4 |
| Gurobi | 0 | 3 | 2 | SEP_SAA | 20 | 5006.7 | 4178.1 |
| Gurobi | 0 | 3 | 3 | PAIR_SAA | 20 | 4744.6 | 4177.8 |
| Gurobi | 0 | 3 | 3 | SEP_SAA | 20 | 5070.5 | 4479.4 |
| Gurobi | 0 | 3 | 4 | PAIR_SAA | 20 | 4744.4 | 3619.6 |
| Gurobi | 0 | 3 | 4 | SEP_SAA | 20 | 5109.2 | 4063.4 |
| Gurobi | 0 | 3 | 6 | PAIR_SAA | 20 | 4713.4 | 4239.7 |
| Gurobi | 0 | 3 | 6 | SEP_SAA | 20 | 5247.6 | 4039.6 |
| Gurobi | 0 | 3 | 8 | PAIR_SAA | 20 | 4387.9 | 4442.8 |
| Gurobi | 0 | 3 | 8 | SEP_SAA | 20 | 5316 | 3839.4 |
| Gurobi | 0 | 4 | 2 | PAIR_SAA | 20 | 4745.4 | 4229.2 |
| Gurobi | 0 | 4 | 2 | SEP_SAA | 20 | 4947.8 | 4313.1 |
| Gurobi | 0 | 4 | 3 | PAIR_SAA | 20 | 4744.4 | 4294 |
| Gurobi | 0 | 4 | 3 | SEP_SAA | 20 | 5037.3 | 4231.4 |
| Gurobi | 0 | 4 | 4 | PAIR_SAA | 20 | 4744.4 | 4637.7 |
| Gurobi | 0 | 4 | 4 | SEP_SAA | 20 | 5141.5 | 4236.2 |
| Gurobi | 0 | 4 | 6 | PAIR_SAA | 20 | 4713.4 | 4851.8 |
| Gurobi | 0 | 4 | 6 | SEP_SAA | 20 | 5230.8 | 3899 |
| Gurobi | 0 | 4 | 8 | PAIR_SAA | 20 | 4387.9 | 4862.1 |
| Gurobi | 0 | 4 | 8 | SEP_SAA | 20 | 5294.5 | 3656.5 |
| Gurobi | 100 | 1 | 3 | PAIR_SAA | 20 | 5191.6 | 4367.4 |
| Gurobi | 100 | 1 | 3 | SEP_SAA | 20 | 5725.1 | 4651.1 |
| Gurobi | 100 | 1 | 4 | PAIR_SAA | 20 | 5196.2 | 4397 |
| Gurobi | 100 | 1 | 4 | SEP_SAA | 20 | 5748.7 | 5179.8 |
| Gurobi | 100 | 1 | 6 | PAIR_SAA | 20 | 5317.3 | 3970.6 |
| Gurobi | 100 | 1 | 6 | SEP_SAA | 20 | 5971.9 | 5536.3 |
| Gurobi | 100 | 1 | 8 | PAIR_SAA | 20 | 5057.8 | 4055.7 |
| Gurobi | 100 | 1 | 8 | SEP_SAA | 20 | 6395.3 | 5757.2 |
| Gurobi | 100 | 2 | 2 | PAIR_SAA | 20 | 5277.2 | 4528.3 |
| Gurobi | 100 | 2 | 2 | SEP_SAA | 20 | 5743.2 | 4481.1 |
| Gurobi | 100 | 2 | 3 | PAIR_SAA | 20 | 5184.7 | 4316.4 |
| Gurobi | 100 | 2 | 3 | SEP_SAA | 20 | 5725.1 | 4651.1 |
| Gurobi | 100 | 2 | 4 | PAIR_SAA | 20 | 5197.8 | 4399.1 |
| Gurobi | 100 | 2 | 4 | SEP_SAA | 20 | 5748 | 5088.4 |
| Gurobi | 100 | 2 | 6 | PAIR_SAA | 20 | 5317.4 | 3973.1 |
| Gurobi | 100 | 2 | 6 | SEP_SAA | 20 | 5971.9 | 5536.3 |
| Gurobi | 100 | 2 | 8 | PAIR_SAA | 20 | 5057.8 | 4055 |
| Gurobi | 100 | 2 | 8 | SEP_SAA | 20 | 6395.6 | 5757.2 |
| Gurobi | 100 | 3 | 2 | PAIR_SAA | 20 | 5279 | 4465.9 |
| Gurobi | 100 | 3 | 2 | SEP_SAA | 20 | 5741 | 4524 |
| Gurobi | 100 | 3 | 3 | PAIR_SAA | 20 | 5183.4 | 4315.8 |
| Gurobi | 100 | 3 | 3 | SEP_SAA | 20 | 5725.1 | 4651.1 |
| Gurobi | 100 | 3 | 4 | PAIR_SAA | 20 | 5198.2 | 4396.5 |
| Gurobi | 100 | 3 | 4 | SEP_SAA | 20 | 5748.7 | 5179.8 |
| Gurobi | 100 | 3 | 6 | PAIR_SAA | 20 | 5317.4 | 3973.1 |
| Gurobi | 100 | 3 | 6 | SEP_SAA | 20 | 5971.9 | 5536.3 |
| Gurobi | 100 | 3 | 8 | PAIR_SAA | 20 | 5057.8 | 4055 |
| Gurobi | 100 | 3 | 8 | SEP_SAA | 20 | 6395.5 | 5757.2 |
| Gurobi | 100 | 4 | 2 | PAIR_SAA | 20 | 5277.2 | 4394.3 |
| Gurobi | 100 | 4 | 2 | SEP_SAA | 20 | 5741.1 | 4557.4 |
| Gurobi | 100 | 4 | 3 | PAIR_SAA | 20 | 5183.4 | 4396.4 |
| Gurobi | 100 | 4 | 3 | SEP_SAA | 20 | 5725.1 | 4651.1 |
| Gurobi | 100 | 4 | 4 | PAIR_SAA | 20 | 5198.8 | 4476.3 |
| Gurobi | 100 | 4 | 4 | SEP_SAA | 20 | 5747.4 | 4997 |
| Gurobi | 100 | 4 | 6 | PAIR_SAA | 20 | 5317.4 | 3972.1 |
| Gurobi | 100 | 4 | 6 | SEP_SAA | 20 | 5971.9 | 5536.3 |
| Gurobi | 100 | 4 | 8 | PAIR_SAA | 20 | 5059 | 4055.2 |
| Gurobi | 100 | 4 | 8 | SEP_SAA | 20 | 6395.2 | 5757.2 |
| Gurobi | 300 | 1 | 3 | PAIR_SAA | 20 | 5716.7 | 4210.9 |
| Gurobi | 300 | 1 | 3 | SEP_SAA | 20 | 6364.3 | 5113.1 |
| Gurobi | 300 | 1 | 4 | PAIR_SAA | 20 | 5793 | 4703.4 |
| Gurobi | 300 | 1 | 4 | SEP_SAA | 20 | 6668 | 6275.8 |
| Gurobi | 300 | 1 | 6 | PAIR_SAA | 20 | 5991.4 | 5253.6 |
| Gurobi | 300 | 1 | 6 | SEP_SAA | 20 | 7144.7 | 6726.8 |
| Gurobi | 300 | 1 | 8 | PAIR_SAA | 20 | 5710.7 | 5103.7 |
| Gurobi | 300 | 1 | 8 | SEP_SAA | 20 | 7417.6 | 6560.6 |
| Gurobi | 300 | 2 | 2 | PAIR_SAA | 20 | 5740.4 | 4438.2 |
| Gurobi | 300 | 2 | 2 | SEP_SAA | 20 | 6165.6 | 4701.5 |
| Gurobi | 300 | 2 | 3 | PAIR_SAA | 20 | 5716.7 | 4214.8 |
| Gurobi | 300 | 2 | 3 | SEP_SAA | 20 | 6364.3 | 5113.1 |
| Gurobi | 300 | 2 | 4 | PAIR_SAA | 20 | 5793 | 4703.5 |
| Gurobi | 300 | 2 | 4 | SEP_SAA | 20 | 6668 | 6275.8 |
| Gurobi | 300 | 2 | 6 | PAIR_SAA | 20 | 5991.4 | 5253.6 |
| Gurobi | 300 | 2 | 6 | SEP_SAA | 20 | 7144.7 | 6726.8 |
| Gurobi | 300 | 2 | 8 | PAIR_SAA | 20 | 5710.7 | 5103.7 |
| Gurobi | 300 | 2 | 8 | SEP_SAA | 20 | 7417.5 | 6560.6 |
| Gurobi | 300 | 3 | 2 | PAIR_SAA | 20 | 5740.4 | 4593.3 |
| Gurobi | 300 | 3 | 2 | SEP_SAA | 20 | 6165.3 | 4569.1 |
| Gurobi | 300 | 3 | 3 | PAIR_SAA | 20 | 5716.7 | 4212.9 |
| Gurobi | 300 | 3 | 3 | SEP_SAA | 20 | 6363.7 | 5021.8 |
| Gurobi | 300 | 3 | 4 | PAIR_SAA | 20 | 5793 | 4703.4 |
| Gurobi | 300 | 3 | 4 | SEP_SAA | 20 | 6668 | 6275.8 |
| Gurobi | 300 | 3 | 6 | PAIR_SAA | 20 | 5994.9 | 5255.2 |
| Gurobi | 300 | 3 | 6 | SEP_SAA | 20 | 7144.7 | 6726.8 |
| Gurobi | 300 | 3 | 8 | PAIR_SAA | 20 | 5710.8 | 5103.3 |
| Gurobi | 300 | 3 | 8 | SEP_SAA | 20 | 7417.6 | 6560.6 |
| Gurobi | 300 | 4 | 2 | PAIR_SAA | 20 | 5740.4 | 4414.6 |
| Gurobi | 300 | 4 | 2 | SEP_SAA | 20 | 6165.5 | 4544.8 |
| Gurobi | 300 | 4 | 3 | PAIR_SAA | 20 | 5716.7 | 4212.9 |
| Gurobi | 300 | 4 | 3 | SEP_SAA | 20 | 6364.3 | 5113.1 |
| Gurobi | 300 | 4 | 4 | PAIR_SAA | 20 | 5793 | 4703.4 |
| Gurobi | 300 | 4 | 4 | SEP_SAA | 20 | 6668.7 | 6367.1 |
| Gurobi | 300 | 4 | 6 | PAIR_SAA | 20 | 5994.9 | 5254.2 |
| Gurobi | 300 | 4 | 6 | SEP_SAA | 20 | 7144.7 | 6726.8 |
| Gurobi | 300 | 4 | 8 | PAIR_SAA | 20 | 5710.7 | 5661.7 |
| Gurobi | 300 | 4 | 8 | SEP_SAA | 20 | 7417.5 | 6560.6 |
