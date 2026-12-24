# R3 estimator audit: plug-in Rényi-2 vs bias-corrected collision floor

800-fact generator sample (seed 7); offline re-score.

| Contract | distinct | c_hat (plug-in) | H2_hat bits | f_C (unbiased) | H2_deg bits | crossover tau* | c_hat - f_C | (1-f_C)/n |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| cat4 | 48 | 2.238e-02 | 5.481 | 2.116e-02 | 5.562 | 5.562 | 1.224e-03 | 1.224e-03 |
| cat6 | 360 | 3.547e-03 | 8.139 | 2.300e-03 | 8.764 | 8.764 | 1.247e-03 | 1.247e-03 |
| core6 | 191 | 6.394e-03 | 7.289 | 5.150e-03 | 7.601 | 7.601 | 1.244e-03 | 1.244e-03 |
| robust7 | 436 | 2.975e-03 | 8.393 | 1.727e-03 | 9.177 | 9.177 | 1.248e-03 | 1.248e-03 |
| full9 | 748 | 1.425e-03 | 9.455 | 1.752e-04 | 12.479 | 12.479 | 1.250e-03 | 1.250e-03 |

## 95% CI on the observed sample (order-2 U-statistic SE; no naive bootstrap)

| Contract | SE(f_C) | f_C [lo, hi] | H2_deg = tau* [lo, hi] |
|---|---:|---|---|
| cat4 | 4.653e-04 | 2.025e-02--2.207e-02 | 5.50--5.63 |
| cat6 | 1.426e-04 | 2.020e-03--2.579e-03 | 8.60--8.95 |
| core6 | 2.254e-04 | 4.708e-03--5.592e-03 | 7.48--7.73 |
| robust7 | 1.274e-04 | 1.477e-03--1.977e-03 | 8.98--9.40 |
| full9 | 4.149e-05 | 9.389e-05--2.565e-04 | 11.93--13.38 |

## Independent generator replicates (200 draws of n=800 facts)

| Contract | c_hat mean [lo, hi] | f_C mean [lo, hi] | H2_hat mean | H2_deg mean |
|---|---|---|---:|---:|
| cat4 | 2.206e-02 [2.163e-02, 2.257e-02] | 2.083e-02 [2.040e-02, 2.135e-02] | 5.503 | 5.585 |
| cat6 | 3.564e-03 [3.406e-03, 3.769e-03] | 2.316e-03 [2.159e-03, 2.522e-03] | 8.133 | 8.755 |
| core6 | 6.454e-03 [6.225e-03, 6.697e-03] | 5.210e-03 [4.981e-03, 5.454e-03] | 7.276 | 7.585 |
| robust7 | 2.984e-03 [2.847e-03, 3.116e-03] | 1.737e-03 [1.599e-03, 1.868e-03] | 8.389 | 9.171 |
| full9 | 1.396e-03 [1.350e-03, 1.444e-03] | 1.463e-04 [1.001e-04, 1.941e-04] | 9.485 | 12.758 |

## Core6 identity check

* plug-in: c_hat = 6.3938e-03, H2_hat = -log2(c_hat) = 7.289 bits, 2^-H2_hat = 6.3938e-03
* unbiased: f_C = 5.1502e-03, H2_deg = -log2(f_C) = 7.601 bits = crossover tau* = 7.601 bits
* so '5.15e-3 for a 7.29-bit contract' mixed the bias-corrected floor with the plug-in entropy; the consistent pairing is f_C = 5.15e-3 <-> 7.60 bits (crossover), and c_hat = 6.39e-3 <-> 7.29 bits (plug-in).

## Non-uniform contract distributions (Dirichlet probe)

| K | alpha | n | true c | plug-in rel. bias | corrected rel. bias | non-positive share |
|---:|---:|---:|---:|---:|---:|---:|
| 48 | 1.0 | 120 | 0.0409 | +0.205 | +0.010 | 0.000 |
| 48 | 1.0 | 800 | 0.0405 | +0.029 | -0.001 | 0.000 |
| 48 | 0.3 | 120 | 0.0847 | +0.107 | +0.017 | 0.000 |
| 48 | 0.3 | 800 | 0.0861 | +0.015 | +0.002 | 0.000 |
| 48 | 0.1 | 120 | 0.1915 | +0.043 | +0.008 | 0.000 |
| 48 | 0.1 | 800 | 0.1909 | +0.008 | +0.002 | 0.000 |
| 192 | 1.0 | 120 | 0.0103 | +0.822 | +0.024 | 0.000 |
| 192 | 1.0 | 800 | 0.0104 | +0.114 | -0.005 | 0.000 |
| 192 | 0.3 | 120 | 0.0227 | +0.380 | +0.020 | 0.000 |
| 192 | 0.3 | 800 | 0.0222 | +0.060 | +0.005 | 0.000 |
| 192 | 0.1 | 120 | 0.0550 | +0.139 | -0.004 | 0.000 |
| 192 | 0.1 | 800 | 0.0548 | +0.023 | +0.002 | 0.000 |

Dirichlet(alpha,...,alpha) weights over K contract values; gamma draws are normalized. The correction is unbiased in expectation but can be non-positive when f_C <= 1/n (share reported), which is the applicability boundary of Lemma bias.
