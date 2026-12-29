270 cases, 9 settings. Inside a patch, the worst connection has a median of 2.8 times the error of the best one. Error rates over all patches run from 0.10% to 31.9%.

**Where the gain over fewest SWAPs comes from**

| Patch | Cases | Mean gain | Median gain |
|---|---|---|---|
| has a connection above 5% error | 28 | +0.126 | +0.052 |
| all connections at 5% or less | 242 | +0.007 | +0.001 |

**Noise-aware against Fewest SWAPs**

| Setting | Wins | Ties | Losses | Mean gain | 95% interval | Median gain | Best |
|---|---|---|---|---|---|---|---|
| ghz5 on brisbane | 12 | 18 | 0 | +0.004 | +0.001 to +0.008 | +0.000 | +0.051 |
| qft4 on brisbane | 24 | 6 | 0 | +0.067 | +0.033 to +0.108 | +0.028 | +0.477 |
| random5 on brisbane | 21 | 9 | 0 | +0.007 | +0.003 to +0.012 | +0.002 | +0.054 |
| ghz5 on kingston | 4 | 26 | 0 | +0.001 | +0.000 to +0.003 | +0.000 | +0.023 |
| qft4 on kingston | 19 | 11 | 0 | +0.012 | +0.004 to +0.026 | +0.002 | +0.196 |
| random5 on kingston | 7 | 23 | 0 | +0.001 | +0.000 to +0.003 | +0.000 | +0.018 |
| ghz5 on chicago | 18 | 11 | 1 | +0.044 | +0.011 to +0.084 | +0.003 | +0.391 |
| qft4 on chicago | 20 | 10 | 0 | +0.027 | +0.007 to +0.055 | +0.004 | +0.347 |
| random5 on chicago | 8 | 22 | 0 | +0.010 | +0.001 to +0.028 | +0.000 | +0.243 |
| **All** | 133 | 136 | 1 | +0.019 | +0.012 to +0.027 | +0.001 | +0.477 |

**Noise-aware against SABRE**

| Setting | Wins | Ties | Losses | Mean gain | 95% interval | Median gain | Best |
|---|---|---|---|---|---|---|---|
| ghz5 on brisbane | 14 | 16 | 0 | +0.003 | +0.001 to +0.005 | +0.000 | +0.020 |
| qft4 on brisbane | 25 | 5 | 0 | +0.072 | +0.039 to +0.112 | +0.027 | +0.447 |
| random5 on brisbane | 20 | 10 | 0 | +0.008 | +0.003 to +0.015 | +0.002 | +0.076 |
| ghz5 on kingston | 7 | 23 | 0 | +0.002 | +0.000 to +0.004 | +0.000 | +0.030 |
| qft4 on kingston | 20 | 10 | 0 | +0.016 | +0.004 to +0.034 | +0.002 | +0.238 |
| random5 on kingston | 7 | 23 | 0 | +0.003 | +0.000 to +0.006 | +0.000 | +0.038 |
| ghz5 on chicago | 18 | 12 | 0 | +0.038 | +0.009 to +0.075 | +0.001 | +0.391 |
| qft4 on chicago | 20 | 10 | 0 | +0.026 | +0.010 to +0.047 | +0.005 | +0.237 |
| random5 on chicago | 8 | 22 | 0 | +0.004 | +0.000 to +0.009 | +0.000 | +0.065 |
| **All** | 139 | 131 | 0 | +0.019 | +0.013 to +0.026 | +0.001 | +0.447 |

**Mean fidelity**

| Setting | Greedy | SABRE | Fewest SWAPs | Noise-aware | Noise-aware proven |
|---|---|---|---|---|---|
| ghz5 on brisbane | 0.890 | 0.962 | 0.960 | 0.965 | 100% |
| qft4 on brisbane | 0.645 | 0.769 | 0.775 | 0.841 | 100% |
| random5 on brisbane | 0.951 | 0.977 | 0.978 | 0.985 | 100% |
| ghz5 on kingston | 0.972 | 0.988 | 0.989 | 0.990 | 100% |
| qft4 on kingston | 0.897 | 0.942 | 0.945 | 0.958 | 100% |
| random5 on kingston | 0.986 | 0.994 | 0.995 | 0.997 | 100% |
| ghz5 on chicago | 0.939 | 0.943 | 0.938 | 0.981 | 100% |
| qft4 on chicago | 0.885 | 0.917 | 0.917 | 0.943 | 100% |
| random5 on chicago | 0.992 | 0.995 | 0.989 | 0.999 | 100% |
