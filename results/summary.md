450 cases, 15 settings, 4 routers on every case. A tie means fidelities within 0.001.

### Headline numbers

- **Small cases where both solver answers are proven (256):** noise-aware had the higher fidelity in 203, tied in 46 and lost in 7. It used the minimum number of SWAPs in 233 of them (91%), and more than the minimum in 23.
- **All small cases, against SABRE:** noise-aware won 231 of 270, tied 25 and lost 14, with a mean gain of +0.032. Median time: 672 ms against 2.0 ms.
- **Large cases (windowed, not proven), against SABRE:** noise-aware won 120 of 180, tied 15 and lost 45, with a mean gain of +0.028. Median time: 3886 ms against 5.2 ms.

### Does the fewest SWAPs give the best result?

Of the 270 small cases, 256 have both solver answers proven optimal. Among those:

| Noise-aware answer used | Cases | Noise-aware wins | Ties | Fewest-SWAPs wins | Mean fidelity gain |
|---|---|---|---|---|---|
| the same number of SWAPs | 233 | 182 | 45 | 6 | +0.028 |
| more SWAPs than the minimum | 23 | 21 | 1 | 1 | +0.060 |

### Noise-aware against Fewest SWAPs: small cases, solved whole

| Setting | Wins | Ties | Losses | Mean gain | 95% interval | Middle half of gains | Worst | Best |
|---|---|---|---|---|---|---|---|---|
| ghz5 on line6 | 10 | 19 | 1 | +0.003 | +0.001 to +0.005 | +0.000 to +0.004 | -0.005 | +0.018 |
| ghz5 on ring6 | 25 | 3 | 2 | +0.020 | +0.014 to +0.025 | +0.006 to +0.030 | -0.002 | +0.053 |
| ghz5 on grid6 | 24 | 5 | 1 | +0.016 | +0.011 to +0.021 | +0.004 to +0.027 | -0.004 | +0.045 |
| qft4 on line6 | 25 | 5 | 0 | +0.052 | +0.030 to +0.077 | +0.005 to +0.075 | +0.000 | +0.213 |
| qft4 on ring6 | 27 | 3 | 0 | +0.076 | +0.051 to +0.102 | +0.019 to +0.118 | -0.000 | +0.236 |
| qft4 on grid6 | 29 | 1 | 0 | +0.079 | +0.062 to +0.096 | +0.043 to +0.107 | -0.000 | +0.188 |
| random5 on line6 | 24 | 5 | 1 | +0.008 | +0.006 to +0.010 | +0.003 to +0.011 | -0.001 | +0.029 |
| random5 on ring6 | 26 | 2 | 2 | +0.012 | +0.008 to +0.018 | +0.006 to +0.017 | -0.005 | +0.069 |
| random5 on grid6 | 26 | 4 | 0 | +0.011 | +0.008 to +0.014 | +0.004 to +0.015 | +0.000 | +0.030 |
| **All** | 216 | 47 | 7 | +0.031 | +0.025 to +0.036 | +0.003 to +0.032 | -0.005 | +0.236 |

### Noise-aware against SABRE: small cases, solved whole

| Setting | Wins | Ties | Losses | Mean gain | 95% interval | Middle half of gains | Worst | Best |
|---|---|---|---|---|---|---|---|---|
| ghz5 on line6 | 14 | 10 | 6 | +0.004 | +0.001 to +0.007 | +0.000 to +0.009 | -0.009 | +0.018 |
| ghz5 on ring6 | 24 | 3 | 3 | +0.018 | +0.013 to +0.024 | +0.005 to +0.028 | -0.003 | +0.048 |
| ghz5 on grid6 | 24 | 3 | 3 | +0.018 | +0.013 to +0.024 | +0.007 to +0.028 | -0.009 | +0.057 |
| qft4 on line6 | 29 | 1 | 0 | +0.067 | +0.047 to +0.090 | +0.014 to +0.119 | +0.001 | +0.219 |
| qft4 on ring6 | 30 | 0 | 0 | +0.076 | +0.058 to +0.095 | +0.032 to +0.110 | +0.004 | +0.230 |
| qft4 on grid6 | 30 | 0 | 0 | +0.076 | +0.058 to +0.096 | +0.040 to +0.106 | +0.003 | +0.215 |
| random5 on line6 | 25 | 4 | 1 | +0.009 | +0.006 to +0.013 | +0.004 to +0.015 | -0.011 | +0.042 |
| random5 on ring6 | 28 | 1 | 1 | +0.012 | +0.009 to +0.015 | +0.006 to +0.016 | -0.004 | +0.044 |
| random5 on grid6 | 27 | 3 | 0 | +0.009 | +0.006 to +0.011 | +0.002 to +0.012 | -0.000 | +0.032 |
| **All** | 231 | 25 | 14 | +0.032 | +0.027 to +0.038 | +0.005 to +0.042 | -0.011 | +0.230 |

### Noise-aware against Fewest SWAPs: large cases, solved in windows

| Setting | Wins | Ties | Losses | Mean gain | 95% interval | Middle half of gains | Worst | Best |
|---|---|---|---|---|---|---|---|---|
| qft6 on line8 | 21 | 1 | 8 | +0.031 | +0.015 to +0.047 | -0.003 to +0.062 | -0.047 | +0.132 |
| qft6 on ring8 | 27 | 0 | 3 | +0.073 | +0.051 to +0.095 | +0.029 to +0.125 | -0.047 | +0.235 |
| qft6 on grid8 | 28 | 0 | 2 | +0.085 | +0.059 to +0.116 | +0.044 to +0.108 | -0.037 | +0.313 |
| random7 on line8 | 23 | 2 | 5 | +0.015 | +0.008 to +0.021 | +0.002 to +0.026 | -0.030 | +0.058 |
| random7 on ring8 | 27 | 2 | 1 | +0.020 | +0.016 to +0.025 | +0.012 to +0.030 | -0.003 | +0.044 |
| random7 on grid8 | 28 | 0 | 2 | +0.018 | +0.013 to +0.022 | +0.011 to +0.026 | -0.012 | +0.041 |
| **All** | 154 | 5 | 21 | +0.040 | +0.033 to +0.048 | +0.011 to +0.057 | -0.047 | +0.313 |

### Noise-aware against SABRE: large cases, solved in windows

| Setting | Wins | Ties | Losses | Mean gain | 95% interval | Middle half of gains | Worst | Best |
|---|---|---|---|---|---|---|---|---|
| qft6 on line8 | 19 | 2 | 9 | +0.019 | +0.003 to +0.035 | -0.015 to +0.053 | -0.074 | +0.127 |
| qft6 on ring8 | 28 | 0 | 2 | +0.065 | +0.050 to +0.082 | +0.036 to +0.092 | -0.031 | +0.184 |
| qft6 on grid8 | 26 | 3 | 1 | +0.074 | +0.051 to +0.097 | +0.024 to +0.110 | -0.004 | +0.223 |
| random7 on line8 | 10 | 3 | 17 | -0.005 | -0.011 to +0.000 | -0.018 to +0.006 | -0.038 | +0.028 |
| random7 on ring8 | 23 | 3 | 4 | +0.012 | +0.007 to +0.017 | +0.003 to +0.021 | -0.024 | +0.051 |
| random7 on grid8 | 14 | 4 | 12 | +0.003 | -0.001 to +0.008 | -0.005 to +0.010 | -0.027 | +0.033 |
| **All** | 120 | 15 | 45 | +0.028 | +0.021 to +0.035 | -0.001 to +0.044 | -0.074 | +0.223 |

### Every router, every setting

Fidelity: 1 is perfect. "Best" is the share of cases where the router had the highest fidelity or tied for it. "Proven" is the share proven optimal within the layer limit; in brackets, proven for any number of SWAPs.

| Setting | Router | Mean SWAPs | Median fidelity | Middle half | Min to max | Best | Median time | Proven |
|---|---|---|---|---|---|---|---|---|
| ghz5 on line6 | Greedy | 0.0 | 0.928 | 0.915 to 0.935 | 0.883 to 0.962 | 57% | 0.2 ms | - |
| ghz5 on line6 | SABRE | 0.0 | 0.927 | 0.911 to 0.942 | 0.881 to 0.962 | 53% | 1.4 ms | - |
| ghz5 on line6 | Fewest SWAPs | 0.0 | 0.928 | 0.915 to 0.935 | 0.883 to 0.962 | 57% | 21.7 ms | 100% (100%) |
| ghz5 on line6 | Noise-aware | 0.0 | 0.928 | 0.915 to 0.944 | 0.890 to 0.962 | 80% | 34.4 ms | 100% (93%) |
| ghz5 on ring6 | Greedy | 0.0 | 0.914 | 0.909 to 0.929 | 0.873 to 0.949 | 17% | 0.2 ms | - |
| ghz5 on ring6 | SABRE | 0.0 | 0.917 | 0.907 to 0.925 | 0.889 to 0.956 | 20% | 2.1 ms | - |
| ghz5 on ring6 | Fewest SWAPs | 0.0 | 0.914 | 0.909 to 0.929 | 0.873 to 0.949 | 17% | 22.4 ms | 100% (100%) |
| ghz5 on ring6 | Noise-aware | 0.0 | 0.935 | 0.927 to 0.943 | 0.908 to 0.958 | 83% | 39.7 ms | 100% (93%) |
| ghz5 on grid6 | Greedy | 2.0 | 0.823 | 0.785 to 0.841 | 0.725 to 0.907 | 0% | 0.2 ms | - |
| ghz5 on grid6 | SABRE | 0.0 | 0.923 | 0.913 to 0.937 | 0.897 to 0.964 | 20% | 1.9 ms | - |
| ghz5 on grid6 | Fewest SWAPs | 0.0 | 0.928 | 0.919 to 0.937 | 0.899 to 0.960 | 17% | 28.2 ms | 100% (100%) |
| ghz5 on grid6 | Noise-aware | 0.0 | 0.944 | 0.935 to 0.954 | 0.912 to 0.966 | 87% | 56.2 ms | 100% (97%) |
| qft4 on line6 | Greedy | 8.0 | 0.447 | 0.395 to 0.541 | 0.306 to 0.712 | 0% | 0.7 ms | - |
| qft4 on line6 | SABRE | 3.0 | 0.614 | 0.577 to 0.666 | 0.471 to 0.786 | 3% | 2.0 ms | - |
| qft4 on line6 | Fewest SWAPs | 3.0 | 0.613 | 0.578 to 0.707 | 0.482 to 0.817 | 17% | 0.1 s | 100% (100%) |
| qft4 on line6 | Noise-aware | 3.0 | 0.688 | 0.633 to 0.747 | 0.495 to 0.852 | 100% | 1.2 s | 100% (37%) |
| qft4 on ring6 | Greedy | 8.0 | 0.530 | 0.454 to 0.553 | 0.355 to 0.708 | 0% | 0.7 ms | - |
| qft4 on ring6 | SABRE | 3.0 | 0.659 | 0.600 to 0.704 | 0.503 to 0.812 | 0% | 2.1 ms | - |
| qft4 on ring6 | Fewest SWAPs | 3.0 | 0.669 | 0.611 to 0.694 | 0.513 to 0.809 | 10% | 0.1 s | 100% (100%) |
| qft4 on ring6 | Noise-aware | 3.1 | 0.732 | 0.693 to 0.771 | 0.588 to 0.903 | 100% | 2.1 s | 93% (43%) |
| qft4 on grid6 | Greedy | 9.0 | 0.406 | 0.365 to 0.471 | 0.301 to 0.643 | 0% | 0.7 ms | - |
| qft4 on grid6 | SABRE | 2.0 | 0.684 | 0.644 to 0.728 | 0.583 to 0.817 | 0% | 2.2 ms | - |
| qft4 on grid6 | Fewest SWAPs | 2.0 | 0.678 | 0.632 to 0.734 | 0.580 to 0.827 | 3% | 0.1 s | 100% (100%) |
| qft4 on grid6 | Noise-aware | 2.3 | 0.762 | 0.721 to 0.815 | 0.651 to 0.857 | 100% | 1.5 s | 97% (67%) |
| random5 on line6 | Greedy | 10.0 | 0.905 | 0.882 to 0.927 | 0.832 to 0.974 | 0% | 0.6 ms | - |
| random5 on line6 | SABRE | 3.6 | 0.959 | 0.949 to 0.968 | 0.903 to 0.988 | 17% | 2.0 ms | - |
| random5 on line6 | Fewest SWAPs | 3.3 | 0.959 | 0.946 to 0.975 | 0.908 to 0.992 | 20% | 0.1 s | 100% (100%) |
| random5 on line6 | Noise-aware | 3.5 | 0.967 | 0.954 to 0.977 | 0.919 to 0.993 | 93% | 1.6 s | 100% (27%) |
| random5 on ring6 | Greedy | 8.5 | 0.930 | 0.903 to 0.944 | 0.840 to 0.970 | 0% | 0.6 ms | - |
| random5 on ring6 | SABRE | 3.5 | 0.959 | 0.944 to 0.970 | 0.907 to 0.988 | 3% | 2.0 ms | - |
| random5 on ring6 | Fewest SWAPs | 3.5 | 0.959 | 0.940 to 0.978 | 0.882 to 0.993 | 13% | 0.2 s | 100% (100%) |
| random5 on ring6 | Noise-aware | 3.8 | 0.965 | 0.955 to 0.986 | 0.937 to 0.991 | 90% | 4.6 s | 73% (30%) |
| random5 on grid6 | Greedy | 5.6 | 0.941 | 0.926 to 0.955 | 0.841 to 0.974 | 0% | 0.6 ms | - |
| random5 on grid6 | SABRE | 1.5 | 0.975 | 0.961 to 0.982 | 0.932 to 0.993 | 10% | 1.8 ms | - |
| random5 on grid6 | Fewest SWAPs | 1.5 | 0.972 | 0.958 to 0.981 | 0.930 to 0.995 | 13% | 0.1 s | 100% (100%) |
| random5 on grid6 | Noise-aware | 1.6 | 0.980 | 0.974 to 0.989 | 0.960 to 0.995 | 100% | 1.0 s | 90% (50%) |
| qft6 on line8 | Greedy | 40.0 | 0.073 | 0.056 to 0.099 | 0.043 to 0.185 | 0% | 1.6 ms | - |
| qft6 on line8 | SABRE | 11.0 | 0.260 | 0.237 to 0.341 | 0.164 to 0.437 | 27% | 5.7 ms | - |
| qft6 on line8 | Fewest SWAPs | 12.8 | 0.247 | 0.209 to 0.334 | 0.104 to 0.411 | 17% | 2.3 s | no (windowed) |
| qft6 on line8 | Noise-aware | 14.4 | 0.298 | 0.260 to 0.352 | 0.145 to 0.468 | 67% | 4.1 s | no (windowed) |
| qft6 on ring8 | Greedy | 34.0 | 0.098 | 0.076 to 0.127 | 0.047 to 0.240 | 0% | 1.6 ms | - |
| qft6 on ring8 | SABRE | 11.9 | 0.277 | 0.241 to 0.321 | 0.178 to 0.486 | 3% | 4.1 ms | - |
| qft6 on ring8 | Fewest SWAPs | 12.7 | 0.271 | 0.214 to 0.309 | 0.132 to 0.450 | 10% | 2.2 s | no (windowed) |
| qft6 on ring8 | Noise-aware | 13.5 | 0.355 | 0.286 to 0.386 | 0.216 to 0.575 | 87% | 4.1 s | no (windowed) |
| qft6 on grid8 | Greedy | 26.0 | 0.131 | 0.094 to 0.161 | 0.065 to 0.350 | 0% | 1.6 ms | - |
| qft6 on grid8 | SABRE | 6.0 | 0.350 | 0.319 to 0.407 | 0.224 to 0.563 | 10% | 7.3 ms | - |
| qft6 on grid8 | Fewest SWAPs | 6.7 | 0.338 | 0.297 to 0.400 | 0.215 to 0.520 | 7% | 1.3 s | no (windowed) |
| qft6 on grid8 | Noise-aware | 8.4 | 0.419 | 0.357 to 0.519 | 0.289 to 0.611 | 90% | 4.1 s | no (windowed) |
| random7 on line8 | Greedy | 24.2 | 0.833 | 0.802 to 0.854 | 0.685 to 0.891 | 0% | 1.0 ms | - |
| random7 on line8 | SABRE | 7.8 | 0.919 | 0.901 to 0.935 | 0.855 to 0.956 | 60% | 4.8 ms | - |
| random7 on line8 | Fewest SWAPs | 9.8 | 0.895 | 0.879 to 0.918 | 0.821 to 0.942 | 10% | 1.0 s | no (windowed) |
| random7 on line8 | Noise-aware | 10.3 | 0.913 | 0.891 to 0.925 | 0.837 to 0.957 | 43% | 3.4 s | no (windowed) |
| random7 on ring8 | Greedy | 19.9 | 0.842 | 0.824 to 0.859 | 0.755 to 0.918 | 0% | 0.9 ms | - |
| random7 on ring8 | SABRE | 7.4 | 0.917 | 0.900 to 0.933 | 0.863 to 0.957 | 20% | 3.4 ms | - |
| random7 on ring8 | Fewest SWAPs | 8.7 | 0.915 | 0.891 to 0.924 | 0.838 to 0.957 | 10% | 0.9 s | no (windowed) |
| random7 on ring8 | Noise-aware | 9.1 | 0.934 | 0.912 to 0.943 | 0.859 to 0.979 | 83% | 3.4 s | no (windowed) |
| random7 on grid8 | Greedy | 11.9 | 0.884 | 0.855 to 0.898 | 0.697 to 0.936 | 0% | 0.9 ms | - |
| random7 on grid8 | SABRE | 2.9 | 0.952 | 0.944 to 0.960 | 0.899 to 0.980 | 53% | 3.7 ms | - |
| random7 on grid8 | Fewest SWAPs | 4.4 | 0.943 | 0.925 to 0.952 | 0.896 to 0.963 | 0% | 0.3 s | no (windowed) |
| random7 on grid8 | Noise-aware | 4.9 | 0.958 | 0.942 to 0.968 | 0.918 to 0.984 | 60% | 3.0 s | no (windowed) |
