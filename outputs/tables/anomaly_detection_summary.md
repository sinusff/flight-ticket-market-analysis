# Anomaly Detection Summary (Part 5: Isolation Forest)

## 1. Model Configuration & Overall Counts
- **Algorithm:** `IsolationForest(n_estimators=300, contamination=0.01, random_state=42)` + `StandardScaler`
- **Input Features (`6`):** `['log_ratio_route_cabin', 'robust_z_route_cabin', 'log_ratio_airline_cabin', 'log_ratio_route_leadtime', 'log_same_flight_ratio', 'hours_to_flight']`
- **Total Records Evaluated:** `22,722`
- **Flagged Anomalies:** `228` (`1.00%`)
- **Decision Score Cutoff:** `0.0000`

## 2. Anomaly Behavior Categories
```text
                                        count    pct
anomaly_category                                    
Extreme High-Price Spike                  137  60.09
Abnormal Low-Price / Underpricing          63  27.63
Multivariate Airline / Peer Divergence     22   9.65
Negative Lead-Time + Price Anomaly          6   2.63
```

## 3. Initial Validity Checks
- **High Peer Support (`route_cabin_count >= 10`):** `208` / `228` (`91.2%`)
- **Sparse Segment Support (`route_cabin_count < 5`):** `6` / `228` (`2.6%`)
- **Overlap with Part 2 Rule-Based Flags (`222` records):** `39` flagged by both ML and Part 2 rules (`189` newly uncovered by ML)

## 4. Breakdown by Cabin Class & Agency
```text
         cabin  total  anomalies  anomaly_rate_pct
      Business   3940         44              1.12
       Economy  18743        184              0.98
PremiumEconomy     39          0              0.00
```
```text
Agancy  total  anomalies  anomaly_rate_pct
    se  12118        137              1.13
    al   3531         39              1.10
    fl   7054         52              0.74
    sn     13          0              0.00
    ti      6          0              0.00
```

## 5. Top 15 Most Severe Anomalies (All Segments)
```text
     id   route    cabin  Airline_Code Agancy  price_m  route_cabin_median_m  ratio_route_cabin  hours_to_flight  route_cabin_count  anomaly_score                   anomaly_category                                                 top_feature_drivers
7429582 IST-AUH  Economy            16     se   6851.7                1216.0               5.63            176.0                  4        -0.1130           Extreme High-Price Spike log_ratio_route_leadtime (+6.3 SD); log_ratio_route_cabin (+6.0 SD)
1937809 VKO-LED  Economy            33     se   1255.3                 196.5               6.39              0.5                 32        -0.0919           Extreme High-Price Spike    robust_z_route_cabin (+15.4 SD); log_ratio_route_cabin (+6.4 SD)
4976100 AWZ-MHD  Economy             8     al    209.8                  92.2               2.27             24.6                138        -0.0917           Extreme High-Price Spike     log_same_flight_ratio (+6.3 SD); robust_z_route_cabin (+5.1 SD)
6028541 LED-VKO  Economy            33     se   1256.1                 198.9               6.31              5.4                 51        -0.0911           Extreme High-Price Spike robust_z_route_cabin (+14.0 SD); log_ratio_route_leadtime (+6.8 SD)
3588868 DUS-IST  Economy            16     se   2270.7                 731.2               3.11            181.6                 27        -0.0906           Extreme High-Price Spike  robust_z_route_cabin (+5.2 SD); log_ratio_route_leadtime (+4.1 SD)
1937810 SVO-LED  Economy            33     se   1259.7                 150.7               8.36             -0.5                 65        -0.0886 Negative Lead-Time + Price Anomaly     robust_z_route_cabin (+9.6 SD); log_ratio_route_cabin (+7.4 SD)
3588867 DUS-IST  Economy            16     se   2255.1                 731.2               3.08            177.3                 27        -0.0880           Extreme High-Price Spike  robust_z_route_cabin (+5.1 SD); log_ratio_route_leadtime (+4.1 SD)
9073282 MHD-AWZ  Economy             8     al    209.8                  98.9               2.12              2.1                138        -0.0829           Extreme High-Price Spike log_same_flight_ratio (+7.6 SD); log_ratio_route_leadtime (+3.2 SD)
8800360 MCT-IST Business            16     se   9675.2                4061.6               2.38            110.2                  5        -0.0808           Extreme High-Price Spike  robust_z_route_cabin (+15.2 SD); log_ratio_airline_cabin (+3.8 SD)
5078740 MCT-DXB Business            29     se   2593.2                1069.1               2.43            135.5                 15        -0.0793           Extreme High-Price Spike robust_z_route_cabin (+15.6 SD); log_ratio_route_leadtime (+3.2 SD)
1063211 IST-MCT Business            16     se   8771.8                3716.8               2.36            108.1                  7        -0.0788           Extreme High-Price Spike  robust_z_route_cabin (+14.9 SD); log_ratio_airline_cabin (+3.6 SD)
4233572 EVN-IKA  Economy            17     se    844.2                 184.0               4.59             23.3                 55        -0.0788           Extreme High-Price Spike  robust_z_route_cabin (+8.1 SD); log_ratio_route_leadtime (+5.9 SD)
3588842 DUS-SAW  Economy            31     se    507.4                 177.0               2.87            179.7                 15        -0.0771           Extreme High-Price Spike     robust_z_route_cabin (+9.5 SD); log_ratio_route_cabin (+3.7 SD)
9113257 AWZ-MHD  Economy            25     fl    205.4                  92.2               2.23             29.0                138        -0.0764           Extreme High-Price Spike     log_same_flight_ratio (+5.3 SD); robust_z_route_cabin (+4.9 SD)
2459144 IST-DXB Business            16     se  14087.5                6680.8               2.11             93.0                 17        -0.0729           Extreme High-Price Spike  robust_z_route_cabin (+12.2 SD); log_ratio_airline_cabin (+4.5 SD)
```

## 6. Top 10 High-Support Anomalies (`route_cabin_count >= 10`)
```text
     id   route    cabin  Airline_Code Agancy  price_m  route_cabin_median_m  ratio_route_cabin  hours_to_flight  route_cabin_count  anomaly_score                   anomaly_category                                                 top_feature_drivers
1937809 VKO-LED  Economy            33     se   1255.3                 196.5               6.39              0.5                 32        -0.0919           Extreme High-Price Spike    robust_z_route_cabin (+15.4 SD); log_ratio_route_cabin (+6.4 SD)
4976100 AWZ-MHD  Economy             8     al    209.8                  92.2               2.27             24.6                138        -0.0917           Extreme High-Price Spike     log_same_flight_ratio (+6.3 SD); robust_z_route_cabin (+5.1 SD)
6028541 LED-VKO  Economy            33     se   1256.1                 198.9               6.31              5.4                 51        -0.0911           Extreme High-Price Spike robust_z_route_cabin (+14.0 SD); log_ratio_route_leadtime (+6.8 SD)
3588868 DUS-IST  Economy            16     se   2270.7                 731.2               3.11            181.6                 27        -0.0906           Extreme High-Price Spike  robust_z_route_cabin (+5.2 SD); log_ratio_route_leadtime (+4.1 SD)
1937810 SVO-LED  Economy            33     se   1259.7                 150.7               8.36             -0.5                 65        -0.0886 Negative Lead-Time + Price Anomaly     robust_z_route_cabin (+9.6 SD); log_ratio_route_cabin (+7.4 SD)
3588867 DUS-IST  Economy            16     se   2255.1                 731.2               3.08            177.3                 27        -0.0880           Extreme High-Price Spike  robust_z_route_cabin (+5.1 SD); log_ratio_route_leadtime (+4.1 SD)
9073282 MHD-AWZ  Economy             8     al    209.8                  98.9               2.12              2.1                138        -0.0829           Extreme High-Price Spike log_same_flight_ratio (+7.6 SD); log_ratio_route_leadtime (+3.2 SD)
5078740 MCT-DXB Business            29     se   2593.2                1069.1               2.43            135.5                 15        -0.0793           Extreme High-Price Spike robust_z_route_cabin (+15.6 SD); log_ratio_route_leadtime (+3.2 SD)
4233572 EVN-IKA  Economy            17     se    844.2                 184.0               4.59             23.3                 55        -0.0788           Extreme High-Price Spike  robust_z_route_cabin (+8.1 SD); log_ratio_route_leadtime (+5.9 SD)
3588842 DUS-SAW  Economy            31     se    507.4                 177.0               2.87            179.7                 15        -0.0771           Extreme High-Price Spike     robust_z_route_cabin (+9.5 SD); log_ratio_route_cabin (+3.7 SD)
```
