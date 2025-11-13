#!/bin/bash
#SBATCH --job-name=siqn_prod_C48_15L
#SBATCH --output=siqn_prod_C48_15L.out
#SBATCH --time=02:00:00
#SBATCH --nodes=3
#SBATCH --ntasks-per-node=36
#SBATCH --mem=220G
#SBATCH --exclusive
#SBATCH --distribution=block:block

set -e
module purge
module load PrgEnv-gnu
module load cray-python

export OMP_NUM_THREADS=1
export GUSTO_ENV=/home/u35z/alexbrown.u35z/venv-gusto
source $GUSTO_ENV/bin/activate

RUN_DIR=/scratch/u35z/alexbrown.u35z/gusto_runs
PROD_DIR=$RUN_DIR/siqn_C48_15L
rm -rf $PROD_DIR*
cd $RUN_DIR

# export PYOP2_CACHE_DIR=$RUN_DIR/pyop2_cache_global
# export PYOP2_ALWAYS_RECOMPILE=0

# # Sanity check
# NUM_KERNELS=$(find $PYOP2_CACHE_DIR -type f -name '*.so' | wc -l)
# if [ "$NUM_KERNELS" -lt 1 ]; then
#     echo "ERROR: No compiled kernels found in $PYOP2_CACHE_DIR"
#     exit 1
# fi

echo "=== [Starting production run: C48, 15 layers, 3 nodes] ==="
date

PYTHON_SCRIPT=/home/u35z/alexbrown.u35z/dc_isambard/siqn/compressible_euler/dry_baroclinic_sphere.py

srun --hint=nomultithread \
     --cpu_bind=cores \
     python3 $PYTHON_SCRIPT \
         --ncell_per_edge 48 \
         --nlayers 15 \
         --dt 450 \
         --tmax 4500 \
         --dumpfreq 10 \
         --dirname $PROD_DIR

echo "=== [Production run complete] ==="
date

