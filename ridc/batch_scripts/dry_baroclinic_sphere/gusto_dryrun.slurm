#!/bin/bash
#SBATCH --job-name=gusto_dryrun_C48_safe
#SBATCH --output=gusto_dryrun_C48_safe.out
#SBATCH --time=08:00:00
#SBATCH --nodes=8
#SBATCH --ntasks-per-node=18      # fewer tasks per node
#SBATCH --mem=220G
#SBATCH --exclusive
#SBATCH --distribution=block:block

# Load modules
module purge
module load PrgEnv-gnu
module load cray-python

export OMP_NUM_THREADS=1
export GUSTO_ENV=/home/u35z/alexbrown.u35z/venv-gusto
source $GUSTO_ENV/bin/activate

# Define directories
RUN_DIR=/scratch/u35z/alexbrown.u35z/gusto_runs
DRYRUN_DIR=$RUN_DIR/dryrun_C48_safe
mkdir -p $DRYRUN_DIR

# Node-local PYOP2 cache to avoid Lustre I/O contention
export PYOP2_CACHE_DIR=/tmp/pyop2_cache_${SLURM_JOB_ID}
mkdir -p $PYOP2_CACHE_DIR
cp -r $RUN_DIR/pyop2_cache_global/* $PYOP2_CACHE_DIR/
export PYOP2_ALWAYS_RECOMPILE=0

PYTHON_SCRIPT=/home/u35z/alexbrown.u35z/dc_isambard/ridc/compressible_euler/dry_baroclinic_sphere.py

# Status info before launch
echo "=== Starting safe dryrun ==="
date
echo "[Cache status before run]"
echo "Cache dir: $PYOP2_CACHE_DIR"
echo "Top-level dirs: $(ls -1 $PYOP2_CACHE_DIR | wc -l)"
echo "Compiled kernels: $(find $PYOP2_CACHE_DIR -type f -name '*.so' | wc -l)"
du -sh $PYOP2_CACHE_DIR

# Launch
echo "[Launching Gusto dryrun job]"
srun --hint=nomultithread \
     --cpu_bind=cores \
     python3 $PYTHON_SCRIPT \
         --ncell_per_edge 48 \
         --tmax 4500 \
         --dt 450 \
         --dumpfreq 10 \
         --time_ranks 4 \
         --nlayers 10 \
         --dirname $DRYRUN_DIR

# Finish
echo "=== [Dryrun complete] ==="
date
