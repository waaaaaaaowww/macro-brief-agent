# Ledger demo — forecast accountability in 20 lines

```
$ python3 scripts/ledger.py score --date 2026-12-22
2026-12-22 覆盖 3/3 有效 0/3 | AG0:H- W1000 AU0:H- W55 LH0:H- W700
$ python3 scripts/ledger.py report --days 30
近 30 天：asset n 覆盖 有效 宽度% Winkler
AG0      1   1/1     0/1    10.13   1000.0
AU0      1   1/1     0/1     7.07     55.0
LH0      1   1/1     0/1     7.94    700.0
```
