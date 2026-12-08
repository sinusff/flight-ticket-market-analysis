# Ticket Price Trend Analysis Summary (Part 4)

## 1. Scope & Lead-Time Coverage
- **Total Dataset Rows:** `22,722`
- **Valid Pre-Departure Rows (`hours_to_flight >= 0`):** `21,840` (`96.12%`)
- **Excluded Negative Lead-Time Rows (`hours_to_flight < 0`):** `882` (`3.88%`)
- **Max Pre-Departure Lead Time:** `189.0` hours (`7.9` days)
- **Selected 3 Routes for Deep Dive:** `['MHD-THR', 'SYZ-THR', 'IST-IKA']`

## 2. Market-Wide Spearman Correlations (Hours-to-Flight vs. Price)
*(Negative correlation means prices rise as hours-to-flight drops toward 0.)*
- **Economy — Raw Price vs. `hours_to_flight`:** `0.2041`
- **Economy — Route-Normalized Price Index vs. `hours_to_flight`:** `0.0831`
- **Business — Route-Normalized Price Index vs. `hours_to_flight`:** `0.0278`

## 3. Market-Wide Lead-Time Table (Economy)
```text
lead_bucket    n  raw_median_m  raw_p25_m  raw_p75_m  norm_median  norm_mean  norm_p90
        >7d  598       130.007    105.947    200.000        1.041      1.104     1.416
       5-7d 2423       131.070    103.431    200.000        1.004      1.069     1.416
       3-5d 2410       130.936    100.000    223.364        1.000      1.041     1.418
       2-3d 1136       134.140     97.802    198.522        1.000      1.038     1.441
       1-2d 1943       137.620    100.000    210.640        1.000      1.047     1.459
     12-24h 1989       141.962    100.000    220.000        1.000      1.056     1.516
      6-12h 1554       140.405     96.912    200.000        1.000      1.052     1.530
       0-6h 5902       111.520     83.398    155.300        0.992      1.025     1.513
```

## 4. Market-Wide Lead-Time Table (Business)
```text
lead_bucket    n  raw_median_m  norm_median
        >7d  166       267.401          1.0
       5-7d  569       300.000          1.0
       3-5d  506       290.025          1.0
       2-3d  258       269.950          1.0
       1-2d  451       267.452          1.0
     12-24h  417       274.201          1.0
      6-12h  327       267.350          1.0
       0-6h 1153       212.328          1.0
```

## 5. Same-Flight Multi-Snapshot Tracking (Same Flight + Cabin, Span >= 2h)
- **Tracked Flight-Cabin Units:** `5,351` (covering `12,856` total observations)
- **Share Observed Across >= 2 Agencies:** `100.0%`
```text
                   count    pct
direction                      
Stable (±1%)        1897  35.45
Increased (> +1%)   1886  35.25
Decreased (< -1%)   1568  29.30
```
- **Mean Total Price Change (Earliest -> Latest Crawl):** `3.63%` | **Median:** `0.00%`

## 6. Top 12 Routes Overview (Economy)
```text
  route  offers  distinct_flights  median_price_m   p25_m   p75_m  spearman_hours_vs_price
MHD-THR     991                49         107.260  85.000 138.930                    0.122
THR-MHD     972                45         100.780  75.000 140.099                    0.020
SYZ-THR     563                29          99.185  82.455 144.910                    0.054
THR-SYZ     524                28          96.041  79.697 158.241                    0.160
AWZ-THR     485                27          97.998  81.000 121.308                    0.133
THR-AWZ     474                26          94.834  81.000 118.119                    0.025
TBZ-THR     340                18          94.508  79.842 136.408                    0.329
THR-TBZ     330                17         100.000  80.909 127.265                    0.238
KIH-THR     311                16          96.480  70.000 130.000                    0.249
THR-KIH     305                19         120.000 100.000 177.300                   -0.277
KER-THR     220                17         124.575 100.000 158.431                   -0.072
THR-KER     213                15         119.217 100.000 145.361                    0.002
```

## 7. Selected 3 Routes — Bucket Breakdown (Economy)
### Route `MHD-THR` (Economy n=`991`, Spearman rho=`0.1223`)
```text
lead_bucket   n  median_m  p25_m  p75_m  p90_m
        >7d  33    110.00 100.00 140.00 164.14
       5-7d 105    105.00  92.02 125.24 164.14
       3-5d 115    118.20 103.78 138.47 164.12
       2-3d  50    127.81  98.07 159.25 164.14
       1-2d 118    103.75  77.75 138.26 164.14
     12-24h  76    103.23  82.14 128.23 164.14
      6-12h 117     93.57  75.00 130.00 164.14
       0-6h 377    102.41  79.00 141.70 164.14
```

### Route `SYZ-THR` (Economy n=`563`, Spearman rho=`0.0537`)
```text
lead_bucket   n  median_m  p25_m  p75_m  p90_m
        >7d  17    107.00  97.00 130.49 142.86
       5-7d  67    105.36  95.27 149.12 158.25
       3-5d  59     98.30  88.58 122.77 158.25
       2-3d  31     90.69  81.00 151.39 158.25
       1-2d  55     85.00  78.67 103.85 158.24
     12-24h  29     86.28  81.15 100.00 111.78
      6-12h  68    131.30  85.44 158.06 158.25
       0-6h 237     98.59  79.99 156.02 158.25
```

### Route `IST-IKA` (Economy n=`160`, Spearman rho=`-0.0061`)
```text
lead_bucket  n  median_m  p25_m  p75_m  p90_m
        >7d 10    245.93 209.58 287.50 295.64
       5-7d 25    231.85 198.13 280.00 290.00
       3-5d 24    250.00 196.10 277.50 344.00
       2-3d 16    247.13 197.96 308.63 390.00
       1-2d 22    275.99 182.17 342.50 410.18
     12-24h 19    250.00 197.56 330.93 350.00
      6-12h 27    228.38 167.93 299.29 384.60
       0-6h 17    250.00 190.00 290.00 313.94
```
