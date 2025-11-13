#!/bin/bash
#SBATCH --job-name=gusto_precompile_parallel_safe
#SBATCH --output=gusto_precompile_parallel_safe.out
#SBATCH --time=00:45:00
#SBATCH --nodes=4
#SBATCH --ntasks-per-node=18
#SBATCH --mem=220G
#SBATCH --exclusive
#SBATCH --distribution=block:block

module purge
module load PrgEnv-gnu
module load cray-python

export OMP_NUM_THREADS=1
export GUSTO_ENV=/home/u35z/alexbrown.u35z/venv-gusto
source $GUSTO_ENV/bin/activate

RUN_DIR=/scratch/u35z/alexbrown.u35z/gusto_runs
cd $RUN_DIR
export PYOP2_CACHE_DIR=$RUN_DIR/pyop2_cache_global
mkdir -p $PYOP2_CACHE_DIR
chmod -R u+rwX $PYOP2_CACHE_DIR

PYTHON_SCRIPT=/home/u35z/alexbrown.u35z/dc_isambard/ridc/compressible_euler/dry_baroclinic_sphere.py
PRE_B_DIR=$RUN_DIR/precompile_B_safe
rm -rf $PRE_B_DIR
mkdir -p $PRE_B_DIR

echo "=== Starting safe parallel precompile ==="
date

# Use a single srun line (no stray backslash issues)
srun -N4 -n72 --ntasks-per-node=18 --hint=nomultithread \
     python3 $PYTHON_SCRIPT \
         --ncell_per_edge 12 \
         --nlayers 3 \
         --time_ranks 2 \
         --tmax 1800 \
         --dt 300 \
         --dumpfreq 1 \
         --dirname $PRE_B_DIR

echo "=== Parallel precompile finished ==="
date

echo "Cache object count:"
find $PYOP2_CACHE_DIR -type f \( -name '*.so' -o -name '*.c' \) | wc -l
