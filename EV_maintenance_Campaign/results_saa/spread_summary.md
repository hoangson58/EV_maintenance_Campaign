# Rolling EXP anti-overlap study

1190 instance-weeks across 17 test weeks.
SEP slot mismatches were 0 of 1190. Costs use rolling SEP even for ties.
Interaction masses use the re-solved SEP schedule.

Savings (%) = 100 × Σ(baseline cost − policy cost) / Σ(baseline cost).
A win means lower total oracle cost that week. week_p is the unadjusted two-sided
Wilcoxon signed-rank p-value on weekly differences.

Gain is rolling SEP minus policy oracle cost. rho denotes Spearman correlation.
share_le_bound counts the fraction of instance-weeks with gain at most max(g_test, 0).
This is an empirical check on held-out oracle costs. Tied masses may reduce the number
of quintiles. Only populated groups appear. NaN means unavailable.

## Pooled oracle savings

| baseline   | policy     |   saving_pct |   weeks_won |   weeks |      week_p |
|:-----------|:-----------|-------------:|------------:|--------:|------------:|
| SEP_EXP    | PAIR_EXP   |      8.51251 |          16 |      17 | 0.000656128 |
| SEP_EXP    | HALF_EXP   |      9.9415  |          17 |      17 | 1.52588e-05 |
| SEP_EXP    | NOOVL_EXP  |      7.89672 |          16 |      17 | 0.00038147  |
| SEP_EXP    | UNIF_EXP   |      8.79012 |          16 |      17 | 0.000289917 |
| SEP_EXP    | PCONST_EXP |     10.4574  |          16 |      17 | 0.000839233 |
| NOOVL_EXP  | HALF_EXP   |      2.2201  |          10 |      17 | 0.145432    |
| UNIF_EXP   | HALF_EXP   |      1.26234 |           9 |      17 | 0.403763    |
| PCONST_EXP | HALF_EXP   |     -0.57615 |          13 |      17 | 0.159378    |

## Oracle savings by cell

| pattern   |   J |   B | baseline   | policy     |   saving_pct |
|:----------|----:|----:|:-----------|:-----------|-------------:|
| clustered |  20 |   4 | SEP_EXP    | PAIR_EXP   |  12.7408     |
| clustered |  20 |   4 | SEP_EXP    | HALF_EXP   |  12.9545     |
| clustered |  20 |   4 | SEP_EXP    | NOOVL_EXP  |  10.2336     |
| clustered |  20 |   4 | SEP_EXP    | UNIF_EXP   |  14.5534     |
| clustered |  20 |   4 | SEP_EXP    | PCONST_EXP |  14.4907     |
| clustered |  20 |   4 | NOOVL_EXP  | HALF_EXP   |   3.03105    |
| clustered |  20 |   4 | UNIF_EXP   | HALF_EXP   |  -1.87123    |
| clustered |  20 |   4 | PCONST_EXP | HALF_EXP   |  -1.79656    |
| clustered |  40 |   4 | SEP_EXP    | PAIR_EXP   |   8.60397    |
| clustered |  40 |   4 | SEP_EXP    | HALF_EXP   |   8.83538    |
| clustered |  40 |   4 | SEP_EXP    | NOOVL_EXP  |   7.59073    |
| clustered |  40 |   4 | SEP_EXP    | UNIF_EXP   |   8.0833     |
| clustered |  40 |   4 | SEP_EXP    | PCONST_EXP |  12.0989     |
| clustered |  40 |   4 | NOOVL_EXP  | HALF_EXP   |   1.34689    |
| clustered |  40 |   4 | UNIF_EXP   | HALF_EXP   |   0.818218   |
| clustered |  40 |   4 | PCONST_EXP | HALF_EXP   |  -3.71268    |
| clustered |  80 |   4 | SEP_EXP    | PAIR_EXP   |  10.089      |
| clustered |  80 |   4 | SEP_EXP    | HALF_EXP   |  10.5291     |
| clustered |  80 |   4 | SEP_EXP    | NOOVL_EXP  |  10.1541     |
| clustered |  80 |   4 | SEP_EXP    | UNIF_EXP   |   9.88799    |
| clustered |  80 |   4 | SEP_EXP    | PCONST_EXP |  12.2267     |
| clustered |  80 |   4 | NOOVL_EXP  | HALF_EXP   |   0.41738    |
| clustered |  80 |   4 | UNIF_EXP   | HALF_EXP   |   0.711416   |
| clustered |  80 |   4 | PCONST_EXP | HALF_EXP   |  -1.93411    |
| clustered |  80 |   8 | SEP_EXP    | PAIR_EXP   |  15.3524     |
| clustered |  80 |   8 | SEP_EXP    | HALF_EXP   |  15.1456     |
| clustered |  80 |   8 | SEP_EXP    | NOOVL_EXP  |  15.1379     |
| clustered |  80 |   8 | SEP_EXP    | UNIF_EXP   |  14.4901     |
| clustered |  80 |   8 | SEP_EXP    | PCONST_EXP |  19.2013     |
| clustered |  80 |   8 | NOOVL_EXP  | HALF_EXP   |   0.00909273 |
| clustered |  80 |   8 | UNIF_EXP   | HALF_EXP   |   0.766512   |
| clustered |  80 |   8 | PCONST_EXP | HALF_EXP   |  -5.01959    |
| clustered | 160 |   8 | SEP_EXP    | PAIR_EXP   |  10.4527     |
| clustered | 160 |   8 | SEP_EXP    | HALF_EXP   |  12.15       |
| clustered | 160 |   8 | SEP_EXP    | NOOVL_EXP  |  10.4615     |
| clustered | 160 |   8 | SEP_EXP    | UNIF_EXP   |  10.9874     |
| clustered | 160 |   8 | SEP_EXP    | PCONST_EXP |  12.9928     |
| clustered | 160 |   8 | NOOVL_EXP  | HALF_EXP   |   1.88579    |
| clustered | 160 |   8 | UNIF_EXP   | HALF_EXP   |   1.30614    |
| clustered | 160 |   8 | PCONST_EXP | HALF_EXP   |  -0.968636   |
| dispersed |  80 |   8 | SEP_EXP    | PAIR_EXP   |   2.8866     |
| dispersed |  80 |   8 | SEP_EXP    | HALF_EXP   |   2.57834    |
| dispersed |  80 |   8 | SEP_EXP    | NOOVL_EXP  |  -0.339503   |
| dispersed |  80 |   8 | SEP_EXP    | UNIF_EXP   |  -0.572241   |
| dispersed |  80 |   8 | SEP_EXP    | PCONST_EXP |   2.7744     |
| dispersed |  80 |   8 | NOOVL_EXP  | HALF_EXP   |   2.90797    |
| dispersed |  80 |   8 | UNIF_EXP   | HALF_EXP   |   3.13265    |
| dispersed |  80 |   8 | PCONST_EXP | HALF_EXP   |  -0.201664   |
| dispersed | 160 |   8 | SEP_EXP    | PAIR_EXP   |   3.96282    |
| dispersed | 160 |   8 | SEP_EXP    | HALF_EXP   |   7.90611    |
| dispersed | 160 |   8 | SEP_EXP    | NOOVL_EXP  |   3.70502    |
| dispersed | 160 |   8 | SEP_EXP    | UNIF_EXP   |   6.8076     |
| dispersed | 160 |   8 | SEP_EXP    | PCONST_EXP |   4.72237    |
| dispersed | 160 |   8 | NOOVL_EXP  | HALF_EXP   |   4.36273    |
| dispersed | 160 |   8 | UNIF_EXP   | HALF_EXP   |   1.17876    |
| dispersed | 160 |   8 | PCONST_EXP | HALF_EXP   |   3.34154    |

## Mean linked overlaps by cell

| pattern   |   J |   B |   SEP_EXP |   PAIR_EXP |   HALF_EXP |   NOOVL_EXP |   UNIF_EXP |   PCONST_EXP |
|:----------|----:|----:|----------:|-----------:|-----------:|------------:|-----------:|-------------:|
| clustered |  20 |   4 |   6.08235 |    3.02353 |    3.19412 |           0 |          0 |      1.53529 |
| clustered |  40 |   4 |  10.5176  |    4.99412 |    5.41176 |           0 |          0 |      3.12941 |
| clustered |  80 |   4 |  19.3529  |    9.79412 |   10.2235  |           0 |          0 |      4.14118 |
| clustered |  80 |   8 |  27.6471  |   16.2294  |   12.9647  |           0 |          0 |      6.72353 |
| clustered | 160 |   8 |  52.9059  |   32.6824  |   27.6235  |           0 |          0 |     16.0529  |
| dispersed |  80 |   8 |  12.6353  |    5.42941 |    5.69412 |           0 |          0 |      4.76471 |
| dispersed | 160 |   8 |  39.0412  |   38.2824  |   20.8765  |           0 |          0 |     14.2353  |

## Proposition 1 diagnostics

| policy   |    n |   share_le_bound |   rho_g_test |   rho_g_train |   rho_sep_overlap |
|:---------|-----:|-----------------:|-------------:|--------------:|------------------:|
| PAIR_EXP | 1190 |         0.472269 |     0.722028 |      0.603855 |          0.541171 |
| HALF_EXP | 1190 |         0.473109 |     0.770507 |      0.649457 |          0.574639 |

## Mean oracle gain (RMB) by training mass quintile

|   quintile |   n |   PAIR_EXP |   HALF_EXP |   g_train |
|-----------:|----:|-----------:|-----------:|----------:|
|          1 | 238 |    76.0704 |    73.7498 |   77.4638 |
|          2 | 239 |   139.582  |   131.877  |  226.735  |
|          3 | 237 |   702.704  |   817.272  |  499.161  |
|          4 | 238 |   856.86   |   908.98   |  862.035  |
|          5 | 238 |  1338.32   |  1704.44   | 1431.3    |
