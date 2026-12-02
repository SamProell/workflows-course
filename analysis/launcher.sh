#!/bin/bash

jobid=$(sbatch --parsable --cpus-per-task 1 --output %j.log compare_dependency.py --workers=2 BRCA KRAS PIK3CA)
plotid=$(sbatch --parsable --dependency=afterok:$jobid --output %j.log plot_dependency.py BRCA)

sacct -j "$starter_id,$plot_id"
