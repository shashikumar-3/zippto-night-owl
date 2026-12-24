# Resource and performance report

Observed environment: Windows, Python 3.13.13, 8,166,712 KB total visible physical memory (about 7.8 GiB). At the initial setup check, 1,112,968 KB was free (about 1.06 GiB). D: had 161,346,109,440 bytes free. No peak process RSS measurement was captured, so this report does not claim one.

| Item | Observed |
|---|---:|
| Raw orders CSV | 36,922,116 bytes; 340,249 rows |
| All nine supplied files | about 38.3 MB combined |
| DuckDB configuration | 512 MB memory limit; one thread; temp under `.tmp` |
| Pipeline elapsed time | 8.66 seconds on the final run |
| Final delivered-order Parquet | 10,197,200 bytes on the run immediately before the final schema additions; approximately 10.2 MB |
| All processed Parquet and schema manifest | 10,301,181 bytes observed |
| `.tmp` contents | 35,862 bytes at measurement, including run log output |
| Determinism | Re-run produced the same Parquet SHA-256: `DEF2688805A44958CC2029EAB2EB3EA410E7BAE7B807240A3921C768FF195177` |

`requirements.txt` and `requirements-lock.txt` capture installed dependencies: DuckDB 2.0.1, PyArrow 27.0.0, pytest 9.2.0 and tzdata 2026.6 (plus pytest dependencies). Pandas, Spark, Docker, GPU and local AI tools were not used.
