#!/bin/bash
#SBATCH --job-name=gusto_precompile_hybrid
#SBATCH --output=gusto_precompile_hybrid.out
#SBATCH --time=01:00:00
#SBATCH --nodes=2
#SBATCH --ntasks-per-node=36
#SBATCH --mem=120G
#SBATCH --exclusive
#SBATCH --distribution=block:block

# ------------------------------
# Environment (must be identical for all runs)
# ------------------------------
module purge
module load PrgEnv-gnu
module load cray-python

export OMP_NUM_THREADS=1
export GUSTO_ENV=/home/u35z/alexbrown.u35z/venv-gusto
source $GUSTO_ENV/bin/activate

RUN_DIR=/scratch/u35z/alexbrown.u35z/gusto_runs
mkdir -p $RUN_DIR
cd $RUN_DIR

# shared persistent cache (same used by dryrun)
export PYOP2_CACHE_DIR=$RUN_DIR/pyop2_cache_global
mkdir -p $PYOP2_CACHE_DIR
chmod -R u+rwX $PYOP2_CACHE_DIR

PYTHON_SCRIPT=/home/u35z/alexbrown.u35z/dc_isambard/ridc/compressible_euler/dry_baroclinic_sphere.py

# ------------------------------
# Phase A: serial precompile (safe, fast)
# ------------------------------
echo "=== [Phase A: serial precompile] ==="
date

PRE_A_DIR=$RUN_DIR/precompile_A
rm -rf $PRE_A_DIR
mkdir -p $PRE_A_DIR

# run single-rank to compile serial kernels and exercise code paths
python3 $PYTHON_SCRIPT \
    --ncell_per_edge 8 \
    --nlayers 3 \
    --time_ranks 1 \
    --tmax 450 \
    --dt 450 \
    --dumpfreq 1 \
    --dirname $PRE_A_DIR \
    --precompile_only True

echo "=== [Phase A complete] ==="
date
ls -l $PYOP2_CACHE_DIR | head -n 40

# sanity check: did we create some .so files?
cache_count=$(find $PYOP2_CACHE_DIR -type f -name '*.so' -o -name '*.c' | wc -l)
echo "cache_count after phase A: $cache_count"

# ------------------------------
# Phase B: small parallel precompile (populate parallel kernels)
# ------------------------------
echo "=== [Phase B: small parallel precompile starting] ==="
date

PRE_B_DIR=$RUN_DIR/precompile_B
rm -rf $PRE_B_DIR
mkdir -p $PRE_B_DIR

# run small parallel precompile using same MPI layout characteristics (but small)
# use 2 nodes x 36 ranks (72 ranks). This is large enough to produce many parallel kernels
srun -N2 -n72 --hint=nomultithread --distribution=block:block \
    python3 $PYTHON_SCRIPT \
        --ncell_per_edge 16 \
        --nlayers 5 \
        --time_ranks 2 \
        --tmax 600 \
        --dt 300 \
        --dumpfreq 1 \
        --dirname $PRE_B_DIR \
        --precompile_only True

echo "=== [Phase B complete] ==="
date
ls -l $PYOP2_CACHE_DIR | head -n 80

cache_count=$(find $PYOP2_CACHE_DIR -type f -name '*.so' -o -name '*.c' | wc -l)
echo "cache_count after phase B: $cache_count"

# quick inspect: ensure perms ok for all nodes
chmod -R u+rwX $PYOP2_CACHE_DIR
echo "Finished hybrid precompile script."

