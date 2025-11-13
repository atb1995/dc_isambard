#!/bin/bash
#SBATCH --job-name=gusto_precompile
#SBATCH --output=gusto_precompile.out
#SBATCH --time=00:30:00
#SBATCH --nodes=1
#SBATCH --ntasks-per-node=1
#SBATCH --mem=16G
#SBATCH --exclusive

module purge
module load PrgEnv-gnu
module load cray-python

export OMP_NUM_THREADS=1
export GUSTO_ENV=/home/u35z/alexbrown.u35z/venv-gusto
source $GUSTO_ENV/bin/activate

RUN_DIR=/scratch/u35z/alexbrown.u35z/gusto_runs
mkdir -p $RUN_DIR
cd $RUN_DIR

# Shared cache for all runs
export PYOP2_CACHE_DIR=/scratch/u35z/alexbrown.u35z/pyop2_cache_global
mkdir -p $PYOP2_CACHE_DIR

PYTHON_SCRIPT=/home/u35z/alexbrown.u35z/dc_isambard/ridc/compressible_euler/dry_baroclinic_sphere.py
PRECOMPILE_DIR=$RUN_DIR/precompile_C8

mkdir -p $PRECOMPILE_DIR

echo "=== [Starting precompile phase] ==="
date

python3 $PYTHON_SCRIPT \
    --ncell_per_edge 8 \
    --tmax 450 \
    --dt 450 \
    --dumpfreq 1 \
    --time_ranks 1 \
    --nlayers 5 \
    --dirname $PRECOMPILE_DIR \
    --precompile_only True

echo "=== [Precompile complete — cache at $PYOP2_CACHE_DIR] ==="
date

ls -lh /scratch/u35z/alexbrown.u35z/pyop2_cache_global | head

