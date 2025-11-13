#!/bin/bash
#SBATCH --job-name=ridc_dryrun_staged
#SBATCH --output=ridc_dryrun_staged_%j.out
#SBATCH --time=00:30:00
#SBATCH --nodes=4
#SBATCH --ntasks-per-node=36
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
mkdir -p $RUN_DIR
cd $RUN_DIR

# # Shared cache
# export PYOP2_CACHE_DIR=$RUN_DIR/pyop2_cache_global
# mkdir -p $PYOP2_CACHE_DIR
# export PYOP2_ALWAYS_RECOMPILE=0

PYTHON_SCRIPT=/home/u35z/alexbrown.u35z/dc_isambard/ridc/compressible_euler/dry_baroclinic_sphere.py
''
#
# --- Helper functions ---
function check_exit {
    if [ $1 -ne 0 ]; then
        echo "ERROR: Previous stage failed. Exiting."
        exit 1
    fi
}

function check_cache {
    num_so=$(find $PYOP2_CACHE_DIR -type f -name '*.so' | wc -l)
    if [ $num_so -eq 0 ]; then
        echo "ERROR: No compiled kernels found in cache ($PYOP2_CACHE_DIR). Exiting."
        exit 1
    fi
    echo "[Cache check] Compiled kernels: $num_so"
}

function run_with_monitor {
    local stage_name=$1
    shift
    local cmd=("$@")

    echo "=== Running $stage_name ==="
    date
    #check_cache

    # Start the job in the background
    "${cmd[@]}" &
    job_pid=$!
    stage_timeout=900   # 15 minutes in seconds
    interval=30         # check every 30 seconds
    elapsed=0
    stuck_threshold=5   # 5% CPU average considered stuck

    while kill -0 $job_pid 2>/dev/null; do
        sleep $interval
        elapsed=$((elapsed + interval))

        # Get CPU usage (avg over tasks in job)
        avg_cpu=$(ps -o %cpu= -p $job_pid | awk '{sum+=$1} END {if(NR>0) print sum/NR; else print 0}')
        avg_cpu=${avg_cpu%.*}  # integer

        if [ "$avg_cpu" -lt "$stuck_threshold" ] && [ $elapsed -ge $stage_timeout ]; then
            echo "ERROR: $stage_name appears stuck (CPU < $stuck_threshold% for $stage_timeout s). Killing job."
            kill -9 $job_pid
            wait $job_pid 2>/dev/null
            exit 1
        fi
    done

    wait $job_pid
    check_exit $?
}

# --- Stage 1: Warmup (low-res) ---
STAGE1_DIR=$RUN_DIR/ridc_dryrun_stage1
rm -rf $STAGE1_DIR*
run_with_monitor "Stage 1: Warmup (low-res)" \
    srun --nodes=2 --ntasks-per-node=8 \
         --hint=nomultithread --cpu_bind=cores \
         python3 $PYTHON_SCRIPT \
             --ncell_per_edge 8 \
             --nlayers 3 \
             --dt 600 \
             --tmax 3600 \
             --dumpfreq 1 \
             --time_ranks 2 \
             --dirname $STAGE1_DIR \
             --flush_freq 1

# --- Stage 2: Intermediate (medium-res) ---
STAGE2_DIR=$RUN_DIR/ridc_dryrun_stage2
rm -rf $STAGE2_DIR*
run_with_monitor "Stage 2: Intermediate (medium-res)" \
    srun --nodes=2 --ntasks-per-node=18 \
         --hint=nomultithread --cpu_bind=cores \
         python3 $PYTHON_SCRIPT \
             --ncell_per_edge 12 \
             --nlayers 5 \
             --dt 600 \
             --tmax 3600 \
             --dumpfreq 5 \
             --time_ranks 2 \
             --dirname $STAGE2_DIR \
             --flush_freq 1

# --- Stage 3: Safe dryrun (higher-res) ---
STAGE3_DIR=$RUN_DIR/ridc_dryrun_stage3
rm -rf $STAGE3_DIR*
run_with_monitor "Stage 3: Safe dryrun (higher-res)" \
    srun --nodes=4 --ntasks-per-node=36 \
         --hint=nomultithread --cpu_bind=cores \
         python3 $PYTHON_SCRIPT \
             --ncell_per_edge 24 \
             --nlayers 8 \
             --dt 900 \
             --tmax 9000 \
             --dumpfreq 10 \
             --time_ranks 2 \
             --dirname $STAGE3_DIR \
             --flush_freq 5

# --- Stage 4: Full dryrun (final) ---
STAGE4_DIR=$RUN_DIR/ridc_dryrun_stage4
rm -rf $STAGE4_DIR*
run_with_monitor "Stage 4: Full dryrun" \
    srun --nodes=4 --ntasks-per-node=36 \
         --hint=nomultithread --cpu_bind=cores \
         python3 $PYTHON_SCRIPT \
             --ncell_per_edge 48 \
             --nlayers 8 \
             --dt 900 \
             --tmax 9000 \
             --dumpfreq 10 \
             --time_ranks 2 \
             --dirname $STAGE4_DIR \
             --flush_freq 5


echo "All staged dryrun stages completed successfully."
date

