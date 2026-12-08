# Violation Detection Summary (Part 2: Suspected Overpricing & Cross-Agency Markup)

## 1. Data Integrity & Diagnostic Checks
- **Total Records Analyzed:** `22,722`
- **Flight Groups with >1 `dep_time_str` (controlled via `dep_time_str` in key):** `945`

## 2. Overall Detection Counts (Primary Check A Window: ±60 min, Exact Departure Time)
- **Comparable Cross-Agency Offers (Competing Agency within ±60 min):** `1,766`
- **Check A Flagged (Cross-Agency Markup >= 20% & >= 10M):** `162`
- **Check B Flagged (Route-Cabin Extreme Overpricing >= 2x Median & > Q3+3*IQR):** `63`
  - *Confirmed even within same `lead_time_bucket` (`n >= 10`):* `33`
- **Flagged by Both Check A & Check B:** `3`
- **Total Unique Flagged Records:** `222` (`0.98%`)

## 3. Check A Time-Window Sensitivity Analysis
| Crawl Comparison Window | Comparable Offers | Flagged Markup Offers | Flagged Rate |
| :--- | ---: | ---: | ---: |
| `±30 min` | 903 | 62 | 6.87% |
| `±60 min` | 1,766 | 162 | 9.17% |
| `±120 min` | 3,966 | 469 | 11.83% |

## 4. Agency Breakdown for Check A (±60 min Cross-Agency Comparison)
```text
Agancy  comparable_offers  flagged_markup_offers  mean_markup_pct  median_markup_pct  max_markup_pct  flagged_rate_pct
    al                672                     96             7.19               0.00          158.74             14.29
    fl                325                     36             3.46               0.00          134.15             11.08
    se                766                     30            -2.64               0.00          236.00              3.92
    sn                  1                      0             0.00               0.00            0.00              0.00
    ti                  2                      0            -2.48              -2.48           -0.57              0.00
```

## 5. Top 10 Sample Cases — Check A (Cross-Agency Same-Flight Markup)
```text
     id flight_date dep_time_str  flight_Num   route   cabin  Airline_Code Agancy     price other_min_agency  other_min_price  markup_pct_vs_other_min  other_time_diff_min       aircraft
1937969  2026-11-11     07:00:00        4608 THR-BUZ Economy            10     se  84000000               al       25000000.0                   236.00                36.70     Boeing 737
3126921  2026-11-11     23:45:00         171 MHD-THR Economy            11     al 161206000               se       62305000.0                   158.74                57.58     Boeing 737
5348754  2026-11-15     15:00:00        2804 THR-MHD Economy            23     al 164136000               se       67450000.0                   143.34                42.52    Airbus A319
4213845  2026-11-12     21:40:00        5630 MHD-THR Economy             9     al 164140000               se       70100000.0                   134.15                52.45 Boeing 737-500
5338854  2026-11-14     18:20:00        5617 THR-MHD Economy             9     fl 164140000               se       70100000.0                   134.15                27.15 Boeing 737-300
8608142  2026-11-17     13:40:00        3851 MHD-SYZ Economy            14     al 192128000               se       83182000.0                   130.97                24.07     Fokker 100
4213844  2026-11-12     21:20:00         615 MHD-THR Economy            14     al 164136000               se       72505000.0                   126.38                52.45            DEF
5223000  2026-11-14     16:20:00        5603 TBZ-THR Economy             9     al 140570000               se       62320000.0                   125.56                28.05 Boeing 737-300
2897564  2026-11-11     20:25:00        3776 SYZ-THR Economy            14     al 158241000               se       71661000.0                   120.82                15.00     Fokker 100
2253193  2026-11-11     07:40:00        5618 MHD-THR Economy             9     al 164140000               se       74540000.0                   120.20                54.38 Boeing 737-500
```

## 6. Top 10 Sample Cases — Check B (Route-Cabin Extreme Peer Overpricing)
```text
     id flight_date dep_time_str  flight_Num   route   cabin  Airline_Code Agancy      price  segment_median  ratio_to_segment_median    lead_time_bucket  confirmed_within_lead_time_bucket       aircraft
1937810  2026-11-10     22:00:00        6951 SVO-LED Economy            33     se 1259700946     150741530.0                     8.36      Negative (<0h)                               True            NaN
1937809  2026-11-10     23:00:00        6184 VKO-LED Economy            33     se 1255318041     196493121.0                     6.39 Last-Minute (0-24h)                               True            NaN
6028541  2026-11-15     20:00:00        6183 LED-VKO Economy            33     se 1256082783     198926660.0                     6.31 Last-Minute (0-24h)                               True            NaN
2129132  2026-11-11     20:00:00        6703 SVO-LED Economy            33     se  751154836     150741530.0                     4.98 Last-Minute (0-24h)                               True            NaN
4233572  2026-11-13     16:10:00        6818 EVN-IKA Economy            17     se  844222000     184000000.0                     4.59 Last-Minute (0-24h)                               True     Boeing 733
6149134  2026-11-15     16:45:00        2424 IST-AYT Economy            16     se 1053313777     269576295.0                     3.91 Last-Minute (0-24h)                               True            NaN
5835390  2026-11-15     14:00:00        2326 IST-ADB Economy            16     se  886873954     239703981.0                     3.70 Last-Minute (0-24h)                               True            R32
5835391  2026-11-15     17:00:00        2332 IST-ADB Economy            16     se  886873954     239703981.0                     3.70 Last-Minute (0-24h)                               True            78D
5835392  2026-11-15     21:00:00        2340 IST-ADB Economy            16     se  886873954     239703981.0                     3.70 Last-Minute (0-24h)                               True    Airbus A321
3671926  2026-11-16     08:10:00        1587 IST-FRA Economy            16     se 3413252826    1021503900.0                     3.34     Mid-Term (3-7d)                               True Airbus A321neo
```

## 7. Top 10 Routes by Check B Flagged Count
```text
  route    cabin  flagged_count  confirmed_lead_time_count  max_price  segment_median
ABD-MHD  Economy              8                          2  220130000     107767500.0
AWZ-MHD Business              6                          0  357150000     109725000.0
IST-ADB  Economy              3                          3  886873954     239703981.0
IKA-NJF Business              3                          1  496803000     245224500.0
IST-MCT  Economy              3                          1 3117308609    1188522772.0
SVO-LED  Economy              3                          3 1259700946     150741530.0
IST-DOH  Economy              2                          2 3486062197    1223451882.0
DUS-IST  Economy              2                          0 2270661800     731159200.0
AWZ-MHD  Economy              2                          2  209775000      92210300.0
VKO-LED  Economy              2                          2 1255318041     196493121.0
```
