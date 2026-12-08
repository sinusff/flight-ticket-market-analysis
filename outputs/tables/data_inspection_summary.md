# Initial Dataset Inspection Report

- **File Path:** `data\raw\Data(5).xlsx`
- **Sheet Names Found:** `['Tickets']`
- **Inspected Sheet:** `Tickets`
- **Total Rows:** `22,722`
- **Total Columns:** `13`
- **Exact Duplicate Rows:** `0`

## 1. Column Comparison
- **Actual Columns:** `['flight_date', 'dep_time', 'arr_time', 'flight_Num', 'id', 'crawled_at', 'Agancy', 'origin', 'dest', 'price', 'cabin', 'aircraft', 'Airline_Code']`
- **Missing Expected Columns:** `[]`
- **Extra / Differently Named Columns:** `[]`

## 2. Schema, Missing Values & Uniqueness
| Column | Data Type | Non-Null Count | Missing Count | Missing % | Unique Values |
| :--- | :--- | ---: | ---: | ---: | ---: |
| `flight_date` | `datetime64[us]` | 22,722 | 0 | 0.00% | 21 |
| `dep_time` | `object` | 22,722 | 0 | 0.00% | 286 |
| `arr_time` | `object` | 22,722 | 0 | 0.00% | 328 |
| `flight_Num` | `float64` | 22,630 | 92 | 0.40% | 2,203 |
| `id` | `int64` | 22,722 | 0 | 0.00% | 22,722 |
| `crawled_at` | `datetime64[us]` | 22,722 | 0 | 0.00% | 3,196 |
| `Agancy` | `str` | 22,722 | 0 | 0.00% | 5 |
| `origin` | `str` | 22,722 | 0 | 0.00% | 139 |
| `dest` | `str` | 22,722 | 0 | 0.00% | 140 |
| `price` | `int64` | 22,722 | 0 | 0.00% | 5,693 |
| `cabin` | `str` | 22,722 | 0 | 0.00% | 7 |
| `aircraft` | `str` | 20,044 | 2,678 | 11.79% | 204 |
| `Airline_Code` | `int64` | 22,722 | 0 | 0.00% | 45 |

## 3. First 5 Sample Rows
```text
  flight_date  dep_time  arr_time  flight_Num       id          crawled_at Agancy origin dest      price     cabin     aircraft  Airline_Code
0  2026-11-16  08:55:00  10:20:00        25.0  6594957 2026-11-15 22:50:27     al    MHD  THR   88000000   Economy   Boeing 737             1
1  2026-11-16  08:20:00  10:00:00      4311.0  6968129 2026-11-16 06:22:04     al    MHD  THR   95000000   Economy   Boeing 737             2
2  2026-11-16  19:40:00  21:40:00       974.0  6004373 2026-11-15 12:34:19     al    THR  ZAH   89003300   Economy  Airbus A320             3
3  2026-11-16  04:50:00  06:35:00      8670.0  6373567 2026-11-15 19:44:40     al    THR  ZAH   95161000   Economy  Embraer 145             4
4  2026-11-16  19:40:00  21:40:00       974.0  6004376 2026-11-15 12:34:19     al    THR  ZAH  125000600  Business  Airbus A320             3
```

## 4. Numeric Columns Summary
```text
          flight_Num            id         price  Airline_Code
count   22630.000000  2.272200e+04  2.272200e+04  22722.000000
mean     4840.374503  5.936499e+06  3.295860e+08     14.017208
std      8503.525641  2.932976e+06  6.744684e+08      9.704603
min         1.000000  1.000000e+00  2.000000e+07      1.000000
25%      1101.000000  3.809867e+06  1.000000e+08      7.000000
50%      3737.000000  6.279402e+06  1.405000e+08     13.000000
75%      6101.000000  8.786386e+06  2.315400e+08     21.000000
max    322112.000000  9.117983e+06  1.408755e+10     45.000000
```
- `flight_Num` values <= 0: `0`
- `id` values <= 0: `0`
- `price` values <= 0: `0`
- `Airline_Code` values <= 0: `0`

## 5. Column Value Overviews (Top Values & Ranges)
### `flight_date`
- Min: `2026-11-02 00:00:00` | Max: `2026-11-25 00:00:00`

### `dep_time`
```text
dep_time
19:00:00    468
09:00:00    410
07:00:00    356
06:00:00    353
13:00:00    353
16:00:00    347
11:00:00    331
08:00:00    318
18:00:00    316
12:00:00    316
22:00:00    308
15:30:00    299
06:30:00    288
15:00:00    281
20:30:00    273
```

### `arr_time`
```text
arr_time
20:30:00    329
18:30:00    291
17:00:00    291
23:30:00    250
19:00:00    247
20:00:00    247
22:00:00    241
18:00:00    234
07:30:00    231
23:00:00    223
16:30:00    220
08:50:00    218
19:20:00    215
13:30:00    212
14:00:00    209
```

### `flight_Num`
```text
flight_Num
47.0      137
46.0      124
937.0      92
NaN        92
975.0      91
1052.0     90
1055.0     87
936.0      86
974.0      84
900.0      79
1037.0     77
1094.0     74
1051.0     74
1054.0     74
1095.0     73
```

### `id`
```text
id
6594957    1
6968129    1
6004373    1
6373567    1
6004376    1
6004202    1
6136051    1
5704023    1
5217544    1
5217547    1
5348674    1
5935154    1
4726003    1
4976216    1
4838492    1
```

### `crawled_at`
- Min: `2026-11-02 17:26:32` | Max: `2026-11-18 17:00:57`

### `Agancy`
```text
Agancy
se    12118
fl     7054
al     3531
sn       13
ti        6
```

### `origin`
```text
origin
THR    5847
MHD    2912
IST    1642
SYZ    1128
IKA     916
AWZ     863
KIH     771
TBZ     769
IFN     463
ABD     419
NJF     416
BND     407
KER     405
ZAH     345
PGU     309
```

### `dest`
```text
dest
THR    6048
MHD    2867
IST    1377
SYZ    1118
IKA     887
AWZ     856
TBZ     764
KIH     755
IFN     481
ABD     414
BND     396
NJF     395
KER     391
ZAH     339
DXB     302
```

### `price`
```text
price
100000000    752
90000000     234
164140000    200
80000000     199
140000000    198
110000000    184
120000000    174
150000000    160
198030000    148
130000000    140
160000000    131
200000000    130
70000000     129
158248000    127
171510000    125
```

### `cabin`
```text
cabin
Economy           18723
Business           3936
PremiumEconomy       39
ECONOMY              11
economy               9
business              2
BUSINESS              2
```

### `aircraft`
```text
aircraft
Boeing 737        2780
NaN               2678
بوئينگ 737        2671
اِيرباس 320        905
Fokker 100         764
DEF                622
Boeing 737-500     582
Airbus A320        554
بوئينگ اِم دي      500
ايرباس321 نئو      451
فوکر 100           391
اِمبرائر           390
اِيرباس 321        344
BAe 146-300        338
BOEING 737         335
```

### `Airline_Code`
```text
Airline_Code
7     2397
16    1920
3     1310
1     1301
6      954
12     937
14     897
5      888
9      798
24     730
2      715
17     715
8      680
15     675
13     565
```

## 6. Persian Text Detection (For English Translation Mapping)
### Column `aircraft` (7,329 rows contain Persian/Arabic text)
- Unique Persian/Arabic values count: `26`
```text
aircraft
بوئينگ 737         2671
اِيرباس 320         905
بوئينگ اِم دي       500
ايرباس321 نئو       451
فوکر 100            391
اِمبرائر            390
اِيرباس 321         344
بوئينگ 735          321
اِيرباس 310         235
بُمباردير           217
اِيرباس 300-600     188
بوئينگ              171
بوئينگ 733          167
اِيرباس 330         161
اِيرباس 319         106
بي اِي اي 146        51
بوئينگ737-           17
بوئينگ 737-800       16
بويينگ 737-300        8
بوئينگ 737-900        5
اِيرباس 300           4
بوئينگ 734            4
بويينگ 737            2
بوئينگ 777            2
بوئينگ 707            1
امبرائر               1
```
