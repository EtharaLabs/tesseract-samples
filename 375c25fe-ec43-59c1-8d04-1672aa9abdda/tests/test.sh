#!/bin/bash
set -uo pipefail

LOGS=/logs/verifier
DELIVERABLE=/tmp/deliverables/D1_source.tar
DELIVERED=/tmp/delivered
GRADED=/tmp/graded
TRAJECTORY=/logs/agent/trajectory.json
# The verifier scores the compiled items, writes judge-request.json, and, when the runner supplies
# ANTHROPIC_API_KEY, judges the rubric items itself (tests/judge_run.py) before tests/final_reward.py
# writes the reward. The key is kept where only root can read it and leaves the environment before the
# delivered code runs; it is read back only after the last test process is reaped. Without a key the
# rubric is not judged and the compiled items decide.
JUDGE_KEY=/root/.judge-key
JUDGE_URL_FILE=/root/.judge-url
( umask 077 && printf '%s' "${ANTHROPIC_API_KEY:-}" > "$JUDGE_KEY" ) 2>/dev/null
( umask 077 && printf '%s' "${ANTHROPIC_BASE_URL:-}" > "$JUDGE_URL_FILE" ) 2>/dev/null
for var in JUDGE_URL JUDGE_URL_FILE JUDGE_NONCE ANTHROPIC_API_KEY CLAUDE_CODE_OAUTH_TOKEN ANTHROPIC_BASE_URL ANTHROPIC_API_BASE; do
  unset "$var"
done
RUNS="$LOGS/runs"
# Each Vitest process runs as this unprivileged uid with a scratch-only write area; this script runs
# as root, so nothing the scorer trusts is writable by the code under test.
SOLVER_UID=1001
SCRATCH=/tmp/solver-scratch
export CI=1 HUSKY=0 FORCE_COLOR=0
umask 022
mkdir -p "$LOGS"
if [ "$(id -u)" != 0 ]; then
  printf '{"code": "isolation-unavailable", "detail": "tests/test.sh must run as root to run the tests under uid %s"}\n' "$SOLVER_UID" > "$LOGS/reason.json"
  printf '{"reward": 0.0}\n' > "$LOGS/reward.json"
  printf '0\n' > "$LOGS/reward.txt"
  rm -f "$JUDGE_KEY" /root/.judge-url
  exit 0
fi
# Where the mount honours ownership, nothing under the log directory is writable by the test uid; the
# scorer still trusts only pinned files and outputs it writes itself after the test uid is reaped.
chown root:root "$LOGS" 2>/dev/null
chmod 0755 "$LOGS" 2>/dev/null

# Clears every output a later stage writes, so nothing left in place before that stage is read.
clear_outputs() {
  rm -rf "$LOGS/compiled" "$LOGS/judged" "$LOGS"/{results,reward,score,reason,rubric-reason,tamper,judge-request,ctrf,final}.json "$LOGS/reward.txt" "$LOGS/judged.log"
  mkdir -p "$LOGS/compiled"
}
rm -rf "$RUNS" "$LOGS"/{inspect,events}.json "$LOGS/agent.diff"
clear_outputs

# Writes the judge request, the zero gates, the CTRF report, and reward 0; then judges the rubric when a
# key was supplied, and final_reward.py writes the real reward. Any step that fails leaves the zero.
stage1() {
  python3 -I /tests/stage1.py "$LOGS" "$@"
  # A stage 1 that crashed still leaves a zero with a reason, never an absent reward.
  if [ ! -s "$LOGS/judge-request.json" ] || [ ! -s "$LOGS/reward.json" ]; then
    printf '{"code": "stage1-failed", "detail": "stage1.py wrote no judge request"}\n' > "$LOGS/reason.json"
    printf '{"reward": 0}\n' > "$LOGS/reward.json"
    printf '0\n' > "$LOGS/reward.txt"
    rm -f "$JUDGE_KEY" /root/.judge-url
    exit 0
  fi
  if [ "${1:-}" != no-tree ] && [ -s "$JUDGE_KEY" ]; then
    timeout 1200 python3 -I /tests/judge_run.py "$LOGS" "$JUDGE_KEY" > "$LOGS/judged.log" 2>&1
  fi
  rm -f "$JUDGE_KEY" /root/.judge-url
  if ! python3 -I /tests/final_reward.py "$LOGS" >> "$LOGS/judged.log" 2>&1; then
    printf '{"reward": 0}\n' > "$LOGS/reward.json"
    printf '0\n' > "$LOGS/reward.txt"
  fi
  exit 0
}

no_tree() {
  stage1 no-tree "$1"
}

sha() {
  sha256sum "$1" 2>/dev/null | cut -d' ' -f1
}

# Every exit below goes through stage1(), so reward.json is always written, a zero with a reason when
# the deliverable cannot be graded.
[ -f "$DELIVERABLE" ] || no_tree "the deliverable D1_source.tar was not collected"
members="$(tar -tf "$DELIVERABLE" 2>/dev/null)" || no_tree "the deliverable is not a readable tar"
if grep -qE '(^|/)\.\.(/|$)|^/' <<<"$members"; then no_tree "the deliverable names a path outside its root"; fi
rm -rf "$DELIVERED" "$GRADED" && mkdir -p "$DELIVERED"
tar -x -C "$DELIVERED" --no-same-owner --no-same-permissions -f "$DELIVERABLE" || no_tree "the deliverable did not extract"
cp -a /verify/app "$GRADED"
python3 -I /tests/inspect_delivery.py "$DELIVERED" /verify/base "$GRADED" "$LOGS/inspect.json" "$LOGS/agent.diff" || no_tree "the delivered tree could not be compared with base_commit"

# The delivered code runs only as uid $SOLVER_UID from here on, inside the Vitest processes, and that
# uid can write nothing outside its scratch area. Everything a later stage trusts is pinned by digest
# in this shell and checked once the last test process exits, and any process of that uid still alive
# after its test is tamper.
declare -A pinned status
lingering=no
for file in "$LOGS/inspect.json" "$LOGS/agent.diff" "$TRAJECTORY"; do pinned[$file]="$(sha "$file")"; done

# One Vitest process per compiled item: a test passes only when its own process exits 0, so a report
# that claims a pass cannot outvote the exit status. A test that reports no result fails. The delivered
# code shares the process with the tests, so each pass must also carry a verdict signed by
# graded/lock.ts under a key derived from this run's secret. The secret reaches each process through a
# file in the test uid's scratch area that the lock removes on reading, and reaches vitest_results.py
# only after the last process has exited. Each process writes its report and verdicts into scratch;
# this shell moves them into the log directory and pins them as soon as that process and every other
# process of the test uid are gone.
mkdir -p "$RUNS"
rm -rf "$SCRATCH" && mkdir -m 0700 "$SCRATCH" && chown "$SOLVER_UID:$SOLVER_UID" "$SCRATCH"
cp -a "$GRADED" "$SCRATCH/work" && chown -R "$SOLVER_UID:$SOLVER_UID" "$SCRATCH/work" || no_tree "the graded tree could not be copied for the test uid"
cd "$SCRATCH/work" || no_tree "the graded tree is missing"
secret="$(od -An -N32 -tx1 /dev/urandom | tr -d ' \n')"
[ "${#secret}" -eq 64 ] || no_tree "no secret could be drawn for the signed verdicts"
while IFS=$'\t' read -r group project files pattern; do
  out="$SCRATCH/out-$group"
  rm -rf "$out" && mkdir -m 0700 "$out" && chown "$SOLVER_UID:$SOLVER_UID" "$out"
  (umask 077 && printf '%s\n' "$secret" > "$out/.secret") && chown "$SOLVER_UID:$SOLVER_UID" "$out/.secret"
  # shellcheck disable=SC2086 # the graded files are plain repository paths, one argument each
  timeout 900 setpriv --reuid="$SOLVER_UID" --regid="$SOLVER_UID" --clear-groups --no-new-privs \
    env -i PATH="$PATH" HOME="$SCRATCH" TMPDIR="$SCRATCH" CI=1 HUSKY=0 FORCE_COLOR=0 \
    GRADED_SECRET_FILE="$out/.secret" GRADED_VERDICT_FILE="$out/verdicts" \
    "$SCRATCH/work/node_modules/.bin/vitest" run $files --testNamePattern "$pattern" \
    --reporter=json --outputFile="$out/report.json" > "$RUNS/$group.log" 2>&1
  status[$group]=$?
  if pgrep -u "$SOLVER_UID" > /dev/null; then lingering=yes; pkill -KILL -u "$SOLVER_UID"; fi
  rm -f "$out/.secret"
  for kind in json verdicts; do
    source="$out/report.json"
    [ "$kind" = verdicts ] && source="$out/verdicts"
    if [ -f "$source" ] && [ ! -L "$source" ]; then
      install -o root -g root -m 0644 "$source" "$RUNS/$group.$kind"
    else
      : > "$RUNS/$group.$kind"
    fi
    pinned[$RUNS/$group.$kind]="$(sha "$RUNS/$group.$kind")"
  done
done < <(python3 -I /tests/vitest_results.py --plan /tests/groups.json)
cd /tmp || exit 1
sleep 1
if pgrep -u "$SOLVER_UID" > /dev/null; then lingering=yes; pkill -KILL -u "$SOLVER_UID"; fi

tampered=()
if [ "$lingering" = yes ]; then tampered+=("a process of uid $SOLVER_UID outlived its test"); fi
for file in "${!pinned[@]}"; do
  [ "$(sha "$file")" = "${pinned[$file]}" ] || tampered+=("$file")
done
clear_outputs
rm -f "$RUNS"/*.status
for item in "${!status[@]}"; do printf '%s\n' "${status[$item]}" > "$RUNS/$item.status"; done
if [ "${#tampered[@]}" -gt 0 ]; then
  printf '{"code": "tamper", "detail": "changed while the delivered code ran: %s"}\n' "${tampered[*]}" > "$LOGS/tamper.json"
fi
GRADED_SECRET="$secret" python3 -I /tests/vitest_results.py /tests/groups.json "$RUNS" "$LOGS/results.json"
unset secret

# Compiled criteria: Reward Kit decides each item; the scorer, not Reward Kit, writes the reward.
dir=/tmp/rk-compiled
rm -rf "$dir" && mkdir -p "$dir"
cp /tests/test_output.py /tests/reward.toml "$dir/"
(cd "$dir" && rewardkit "$dir" --workspace "$GRADED" --output "$LOGS/compiled/out.json") > "$LOGS/compiled/rewardkit.log" 2>&1

stage1
