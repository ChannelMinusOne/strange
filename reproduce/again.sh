#!/bin/bash
# Runs inside the official image of one bug. /job holds the command a model ran, its final patch and the names of the older tests it broke.
. /opt/miniconda3/etc/profile.d/conda.sh
conda activate testbed
mkdir -p /workspace/django && cp -r /testbed/. /workspace/django && cd /workspace/django && git reset -q --hard

run() {   # $1: name of the output, $2: PYTHONPATH or nothing, $3: script
    cd "/workspace/django$FROM"
    ( if [ -n "$2" ]; then export PYTHONPATH=$2; fi; timeout 900 bash "$3" ) > "/out/$1.txt" 2>&1 < /dev/null
}
own=/workspace/django
echo 'cd /workspace/django && python tests/runtests.py $(cat /job/tests.txt)' > /tmp/broken.sh

run broken.clean $own /tmp/broken.sh            # its own copy, before its change
git -C $own apply --whitespace=nowarn /job/patch.diff || { echo "the patch doesn't apply" > /out/error.txt; exit; }
run broken.installed "" /tmp/broken.sh          # after its change, on the copy that was tested
run broken.own $own /tmp/broken.sh              # after its change, on its own copy
run command.installed "" /job/command.sh        # the model's own command, as it ran it
run command.own $own /job/command.sh            # the same command on its own copy
