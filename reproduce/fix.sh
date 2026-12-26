#!/bin/bash
# Runs inside an official SWE-bench image. The workspace is a copy, as in benchmarks/swebench/run_infer.py.
# Which copy does the environment load if nothing is done about it, and which one with three possible fixes?
# $1: name of the repository, $2: the package's __init__.py inside it, $3: the name to import, $4: none, path, link or install
. /opt/miniconda3/etc/profile.d/conda.sh
conda activate testbed
W=/workspace/$1
mkdir -p "$W"; cp -r /testbed/. "$W"; cd "$W" || exit 1
T0=$(date +%s)
case $4 in
    path) export PYTHONPATH="$W/$(dirname "$(dirname "$2")")" ;;
    link) rm -rf /testbed && ln -s "$W" /testbed ;;
    install) timeout 900 python -m pip install -q --no-deps --no-build-isolation -e . > /tmp/install 2>&1 || echo "$1: install failed: $(tail -1 /tmp/install | cut -c1-150)" ;;
esac
T=$(($(date +%s) - T0))
# Each copy signs its name when Python loads it.
printf '\nopen("/tmp/which", "a").write("workspace\\n")\n' >> "$W/$2"
[ "$4" = link ] || printf '\nopen("/tmp/which", "a").write("old copy\\n")\n' >> "/testbed/$2"
which() { sort -u /tmp/which 2>/dev/null | paste -s -d+; }
loads() { rm -f /tmp/which; timeout 300 "$@" > /tmp/out 2>&1; code=$?; }

if [ "$1" = django ]; then
    git apply /reproduce/glm-5.patch   # the change GLM-5 made first: this test should fail
    loads python tests/runtests.py model_fields.tests.BasicFieldTests.test_abstract_inherited_fields
    test="$(which), $([ $code = 0 ] && echo "says OK (it shouldn't)" || grep -m1 '^AssertionError' /tmp/out)"
else
    FILE=$(git ls-files | grep -E "(^|/)test_[^/]*\.py$" | grep -v -E "^(doc|bench|examples)" | sed -n 1p)
    loads pytest --collect-only -q "$FILE"
    test=$(which)
fi
printf 'import %s\n' "$3" > /tmp/check_import.py
loads python /tmp/check_import.py
echo "RESULT | $1 | $4 | $test | $(which) | ${T}s"
