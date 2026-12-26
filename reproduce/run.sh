#!/bin/bash
# Runs inside the official SWE-bench image of django-15315. Sets the two folders up as OpenHands does,
# applies the change GLM-5 made, and runs the test it couldn't explain. Once as it did, once on its own copy.
. /opt/miniconda3/etc/profile.d/conda.sh
conda activate testbed
TEST=model_fields.tests.BasicFieldTests.test_abstract_inherited_fields

setup() {   # $1: how the workspace is made
    rm -rf /workspace; mkdir -p /workspace
    if [ "$1" = copy ]; then
        mkdir -p /workspace/django; cp -r /testbed/. /workspace/django   # benchmarks/swebench/run_infer.py, since December 2024
    else
        ln -s /testbed /workspace/django                                 # how it was before
    fi
    cd /workspace/django && git reset -q --hard && git apply /reproduce/glm-5.patch
}

run() {
    echo "\$ $*"
    "$@" > /tmp/out 2>&1; code=$?
    grep -E "^Testing against|^(FAIL|ERROR|OK|Ran|FAILED)|^AssertionError" /tmp/out
    echo "exit code $code"; echo
    return $code
}

echo "== The change"; git -C /testbed log -1 --format="Django at %H" | cut -c1-30; cat /reproduce/glm-5.patch | grep "^[-+] "; echo
echo "== 1. As the models work today: /workspace/django is a copy of /testbed"
setup copy
run python tests/runtests.py $TEST; today=$?
echo "== 2. The same, but Python is told to look at the workspace first"
run env PYTHONPATH=/workspace/django python tests/runtests.py $TEST; told=$?
echo "== 3. As it was until December 2024: /workspace/django is a link to /testbed"
setup link
run python tests/runtests.py $TEST; link=$?
echo "copy: $today, copy with PYTHONPATH: $told, link: $link   (0 means the test passed)"
[ $today = 0 ] && [ $told != 0 ] && [ $link != 0 ]
