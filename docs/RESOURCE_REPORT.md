# Resource and performance report

Observed environment: Windows, Python 3.13.13, 8,166,712 KB total visible physical memory (about 7.8 GiB). At the initial setup check, 1,112,968 KB was free (about 1.06 GiB). D: had 161,346,109,440 bytes free. No peak process RSS measurement was captured, so this report does not claim one.

| Item | Observed |
|---|---:|
| Raw orders CSV | 36,922,116 bytes; 340,249 rows |
| All nine supplied files | 39,363,199 bytes combined |
| DuckDB configuration | 512 MB memory limit; one thread; temp under `.tmp` |
| Pipeline elapsed time | 8.66 seconds on the final run |
| Final delivered-order Parquet | 10,197,200 bytes (about 10.2 MB) |
| All processed Parquet and schema manifest | 10,301,181 bytes |
| `.tmp` contents | 35,862 bytes at measurement, including run log output |
| Determinism | Re-run produced the same Parquet SHA-256: `DEF2688805A44958CC2029EAB2EB3EA410E7BAE7B807240A3921C768FF195177` |

`requirements.txt` and `requirements-lock.txt` capture installed dependencies: DuckDB 2.0.1, PyArrow 27.0.0, pytest 9.2.0 and tzdata 2026.6 (plus pytest dependencies). Pandas, Spark, Docker, GPU and local AI tools were not used.


## Phases 3-4 final observed run

No additional dependencies installed. Available RAM at start: 999,976 KiB. D: free space observed during work: 161,094,295,552 bytes. DuckDB remains 512 MB / one thread; Python verification uses 4,096-row Arrow batches and disk-backed SQLite uniqueness.

Final end-to-end rerun: cleaning+foundation validation 15.682 seconds; financial engine+independent answers 28.251 seconds. The separate earlier rerun took 38.274 and 27.217 seconds respectively; timings vary with laptop load. All 21 checked Parquet/answer artifacts reproduced byte-for-byte. Processed output size: 16,468,029 bytes; temporary directory at measurement: 144,110 bytes. Peak process RAM was not measured and is not estimated.

Final gates: 24 foundation checks, 148 financial checks, 15 pytest tests (1.23 seconds). Maximum absolute independent numerical difference: 2.75060083251E-14; recorded ratio/financial tolerance is 0.000001, with exact checks for calendar cost sums and integer populations.
