#!/bin/bash
# Runs inside an official SWE-bench image. Which copy of the package do the usual commands load, /testbed or /workspace?
# $1: name of the repository, $2: the package's __init__.py inside it, $3: the name to import
. /opt/miniconda3/etc/profile.d/conda.sh
conda activate testbed
W=/workspace/$1
mkdir -p "$W"; cp -r /testbed/. "$W"; cd "$W" || exit 1   # benchmarks/swebench/run_infer.py
for copy in /testbed "$W"; do
    printf '\nopen("/tmp/which", "a").write("%s\\n")\n' "$copy" >> "$copy/$2"
done
TEST=$(git ls-files | grep -E "(^|/)test_[^/]*\.py$" | grep -v -E "^(doc|bench|examples)" | sed -n "${4:-1}p")
printf 'import %s\n' "$3" | tee check_import.py > /workspace/check_import.py
cp check_import.py /tmp/check_import.py
loads() {
    rm -f /tmp/which
    timeout 300 "$@" > /tmp/out 2>&1
    printf '%-12s %-62s %s\n' "$1x" "$(echo "$*" | cut -c1-62)" "$(sort -u /tmp/which 2>/dev/null | tr '\n' ' ')" | sed 's/^[^ ]* *//'
}
echo "== $1"
loads python -m pytest --collect-only -q "$TEST"
loads pytest --collect-only -q "$TEST"
[ -x bin/test ] && loads python bin/test "$TEST"
loads python -c "import $3"
loads python check_import.py
loads python /workspace/check_import.py
loads python /tmp/check_import.py
