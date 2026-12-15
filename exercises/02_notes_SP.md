# Exercises

## Exercise 1 - Tidy data and parallel MCMC
- First, created fork and cloned repo locally.
- Download data using Makefile:
  ```bash
  make -C data check
  ```

### 1.1 Establish a baseline
- make the script executable:
  ```bash
  chmod u+x analysis/compare_dependency.py
  ```
- run it.
  ```bash
  python3 -m pip install --user numpy pymc matplotlib  # once, works locally not on the server
  cd analysis
  ./compare_dependency.py
  ```
  Thanks to the shebang (`#!/usr/bin/env python3`) the console knows to invoke the
  script using the python3 interpreter. Doing this via the `env` command is not strictly
  necessary, but improves robustness when working with environment variables. `#!python3`
  would work as well.
- Same for the plot.
  ```bash
  # cd analysis
  chmod u+x plot_dependency.py
  ./plot_dependency.py
  ```
### 1.2 Rewrite the comparison with pandas or dplyr
See code changes in PR. I notice the numerical results are not quite the same but am not sure why that is the case. We have the same numbers of LUAD and cohort rows and values are not far off. Maybe different row order changes the interaction with random state?

### 1.3 Run one MCMC fit per worker
First, measuring the runtime before introducing parallelization using `time.perf_counter`: Locally, it takes 1.98 seconds.

After introducing dask, with only 2 genes to calculate, there is no speedup.
Repeated runs last between 1.7 and 2.4 seconds with 2 workers. Speedup is
more notable with more genes selected.

### 1.4 Submit the comparison and its plot
See the launcher script. sacct is not available on the test cluster. But the
PDF plot is produced as expected.
