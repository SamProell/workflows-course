## Exercise 2 - Workflows

### 2.1 Connect the scripts
The Snakefile is filled with everything hardcoded (see commit a624c29b855c764a4db44cfab457fb6a4b43fff3).

### 2.2 Preview and run locally
The dry run lists missing output files for the `compare_dependency` and `plot_dependency` rules.
For the `all` rule, it states: 

> "reason: Input files updated by another job: plot_dependency-BRCA.pdf".

3 jobs are listed total.

The output files (tsv and pdf) are created as expected when executing for the first time.
When running again, it says:

> Nothing to be done (all requested files are present and up to date).

### 2.3a Explore dependencies
When the PDF is missing, running only executes the plotting script, because the tsv
is still present and unchanged.

Changing the code and re-running revealed that the plotting script was missing in the
rule inputs. After adding (commit 7c7b9b1db1dc1bbd7f25b4b1b0d30202ef560ec4), it behaves as expected. With the script itself
as an input to the rule, it is re-executed whenever it changes (even just adding a blank
line is enough).

### 2.3b Failure and recovery
I added `import sys; sys.exit(-1)` in the compare_dependency script. The workflow
stops after the "failing" script with 

> WorkflowError: At least one job did not complete successfully.

After removing the exit line again, both outputs are created as expected. According to
the documentation, if the script were to succeed but not produce the expected output,
The workflow would stop with a `MissingOutputException`. Logical or data-related errors
can of course not be caught with snakemake (unless specifically tested for in the code).

### 2.4 Use blocking sbatch inside the rules
_(Note: to actually run this on the test cluster, I had to `export PYTENSOR_FLAGS="cxx="`, because pymc failed with a CompileError.)_

Added the sbatch handover in the Snakefile (see commit 3b5c9bedb8a281ed29c94b2ac432f8558814b33e).
Without further specification, `sbatch` will return immediately and just kick off the job
in the background. Without `--wait`, we would likely get a missing output exception as
the result would not be done that quickly.

In principal, using snakemake like this is very similar to the initial script file with
`afterok` submission from exercise 1. In both cases, the second script is only started
after the first one finishes successfully. Snakemake makes this more explicit and
allows us to skip the first step if the respective files did not change since the last
execution.

Running snakemake with more cores will not change the behavior since all the execution
of the scripts must be done in sequence and no two tasks can be done in parallel.
The cores setting also only affects snakemake itself, it is not passed down to the sbatch
commands, which specify their resource requirements in their rules.

### 2.5a Add downloading as a module.
Added the Snakefile in the data directory (see commit 630aca50c15934fa3f095947232ff4bd62d916cb). The check rule is placed
at the top of the file and executed every time
("reason: Rules with a run or shell declaration but no output are always executed.").
Standalone, this worked, but had issues after integrating in the analysis workflow,
as the md5sum command failed because of a path mismatch.

### 2.5b When are checksums checked?
As stated above, md5 sums are checked every time, which is also not ideal.
After testing the various checksum options, I ended up using Snakemake's `ensure`
as hinted in the exercise (commit 33b81eb5367ed2c2297095da80ff210f6a65ff5d).

### 2.5c Should downloading be a Slurm job?
The biggest consideration here is probably file size. Smaller files can be downloaded quickly
without much burden on the head node. Going through Slurm can add significant overhead.
The course cluster probably has little restrictions on what can be done on the head node,
in larger systems, this may be not so easy. If rules are stricter, downloads may be
required to run through the compute nodes (?).

### 2.6 Use the Slurm executor.
Installed the plugin with:
```bash
pip3 install --user snakemake-executor-plugin-slurm
```

Updated the Snakefile (commit dd41fa81ac5add0e22b5051932cd7fe446e460f7):
- remove sbatch --wait inside the commands.
- add resources

Ran the command:
```bash
snakemake --executor slurm --jobs 1 --default-resources slurm_account=course2 slurm_partition=standard
```

I only here noticed that the order of the rules matters. If the data rules are at the
top as in the earlier commit, they are the default target and the actual "all" rule is
ignored. I added the data rules at the bottom to make it work as expected.

A clear advantage using the plugin over the `sbatch --wait` is that the rules are much
cleaner to read and understand. In addition, we now have the easy option to run this
without Slurm.

Using more jobs would not change the execution order as plotting depends on the comparison
script output and cannot start before it finishes.

### 2.7a Create and use a profile.
Created the profile:
```yaml
executor: slurm
jobs: 1

default-resources:
  mem_mb: 1024
  runtime: 60
  slurm_account: course2
  slurm_partition: standard
```

Also added the set-resources and set-threads and removed the corresponding setting from
the Snakefile again (commit a2661b326c2e79e6793493dccfb09d5d06c498c2).
`sacct --user course2` confirms the jobs ran:
```
758          ee7ed13c-+   standard    course2          1  COMPLETED      0:0 
758.batch         batch               course2          1  COMPLETED      0:0 
758.extern       extern               course2          1  COMPLETED      0:0 
758.0        python3.14               course2          1  COMPLETED      0:0 
759          ee7ed13c-+   standard    course2          1  COMPLETED      0:0 
759.batch         batch               course2          1  COMPLETED      0:0 
759.extern       extern               course2          1  COMPLETED      0:0 
759.0        python3.14               course2          1  COMPLETED      0:0
```

### 2.7b What belongs in the profile, and what belongs in a rule?
In same cases, there is probably no right or wrong. Generally, infrastructure-related
settings should go into the profile. Task specific resource requirements might
be better to track close to the rule definition. 

Calculation and plotting can have different resource requirements. Calculation can benefit
from more cores to speed up calculation. In our case, plotting is working with such a
small results table, that it's resource requirements are much lower. The number of required
threads may even be computed using snakemake based on the number of inputs for example.

I would move the set-resources and set-threads back to the snakefile as they are more
closely linked to runtime requirements. The infrastructure specific settings should
stay in the profile. Another user on a different system would then only need to adapt
the profile accordingly and leave the Snakefile untouched.

### 2.8 Run two contrasts with wildcards.
Updated the Snakefile to use wildcards for two cohorts. Also moved set-threads back again
and reduced the wait time for slurm job status updates with `slurm-init-seconds-before-status-checks: 10` (commit 18da0699dac44550d888a917a887767b80d25463).

Running the workflow now with runs the two cohorts in parallel, the comparison script
uses 2 threads/workers on the compute node to run both gene fits.

```bash
snakemake --profile profiles/slurm --jobs 2
```
