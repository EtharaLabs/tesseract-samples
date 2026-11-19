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
( umask 077 && printf '%s' "${ANTHROPIC_API_KEY:-}" > "$JUDGE_KEY" ) 2>/dev/null
for var in JUDGE_URL JUDGE_NONCE ANTHROPIC_API_KEY CLAUDE_CODE_OAUTH_TOKEN ANTHROPIC_BASE_URL ANTHROPIC_API_BASE; do
  unset "$var"
done
RUNS="$LOGS/runs"
BINS=/tmp/graded-bin
# Each compiled test runs as this unprivileged uid with a scratch-only write area; this script runs
# as root, so nothing the scorer trusts is writable by the code under test.
SOLVER_UID=1001
SCRATCH=/tmp/solver-scratch
export CARGO_TERM_COLOR=never
umask 022
mkdir -p "$LOGS"
if [ "$(id -u)" != 0 ]; then
  printf '{"code": "isolation-unavailable", "detail": "tests/test.sh must run as root to run the tests under uid %s"}\n' "$SOLVER_UID" > "$LOGS/reason.json"
  printf '{"reward": 0.0}\n' > "$LOGS/reward.json"
  printf '0\n' > "$LOGS/reward.txt"
  rm -f "$JUDGE_KEY"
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
    rm -f "$JUDGE_KEY"
    exit 0
  fi
  if [ "${1:-}" != no-tree ] && [ -s "$JUDGE_KEY" ]; then
    timeout 1200 python3 -I /tests/judge_run.py "$LOGS" "$JUDGE_KEY" > "$LOGS/judged.log" 2>&1
  fi
  rm -f "$JUDGE_KEY"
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

# The delivered code runs only as uid $SOLVER_UID from here on, which can write nothing outside its
# scratch area. Everything a later stage trusts is still pinned by digest in this shell and checked once
# the last test process exits, and any process of that uid still alive after its test is tamper.
declare -A pinned status executables
lingering=no
# A process of the test uid alive after its test is tamper, except a bare sleep(1): fresh-editor's own
# terminal tests leave `sleep 600` children behind, and a sleep can write nothing. The executable is read
# from /proc/<pid>/exe, which a process cannot rename the way it can its argv. Every survivor is killed.
survivors() {
  local pid exe found=no
  for pid in $(pgrep -u "$SOLVER_UID"); do
    exe="$(readlink "/proc/$pid/exe" 2>/dev/null)" || continue
    case "$exe" in /usr/bin/sleep|/bin/sleep) ;; *) found=yes ;; esac
  done
  pkill -KILL -u "$SOLVER_UID" 2>/dev/null
  [ "$found" = yes ]
}
for file in "$LOGS/inspect.json" "$LOGS/agent.diff" "$TRAJECTORY"; do pinned[$file]="$(sha "$file")"; done

# One test process per compiled item: a test passes only when its own process exits 0, so a stream
# that claims a pass cannot outvote the exit status. A test that reports no result fails.
cd "$GRADED" || no_tree "the graded tree is missing"
mkdir -p "$RUNS"
rm -rf "$SCRATCH" "$BINS" && mkdir -m 0700 "$SCRATCH" && chown "$SOLVER_UID:$SOLVER_UID" "$SCRATCH" && mkdir -m 0755 "$BINS"
if timeout 1500 cargo test --locked --offline -p fresh-editor --test all_tests --no-run --message-format=json > "$RUNS/build.json" 2> "$RUNS/build.log"; then
  # Each test executable is copied into a root-owned directory the test uid can read and run but not
  # write, and pinned there; cargo's own target directory is never handed to the test uid.
  while IFS=$'\t' read -r target executable; do
    copy="$BINS/$target"
    install -o root -g root -m 0755 "$executable" "$copy" || continue
    executables[$target]="$copy"
    pinned[$copy]="$(sha "$copy")"
  done < <(python3 -I /tests/rust_results.py --binaries "$RUNS/build.json")
  # Tests run from the test uid's own copy of the graded tree, inside its scratch area, so any test
  # that reads files beside its crate finds them and any write lands in scratch.
  cp -a "$GRADED" "$SCRATCH/work" && chown -R "$SOLVER_UID:$SOLVER_UID" "$SCRATCH/work"
  cd "$SCRATCH/work/crates/fresh-editor" || no_tree "the graded crate is missing"
  while IFS=$'\t' read -r group target names; do
    executable="${executables[$target]:-}"
    if [ -z "$executable" ] || [ "$(sha "$executable")" != "${pinned[$executable]}" ]; then
      status[$group]=99
      continue
    fi
    # The editor's tracing logs go to stdout and can land inside a test's own result line, so the
    # test processes run with logging off.
    # shellcheck disable=SC2086 # the graded names are plain test paths, one filter each
    timeout 600 setpriv --reuid="$SOLVER_UID" --regid="$SOLVER_UID" --clear-groups --no-new-privs \
      env -i PATH="$PATH" HOME="$SCRATCH" TMPDIR="$SCRATCH" CARGO_TERM_COLOR=never RUST_LOG=off \
      "$executable" --exact --test-threads=1 $names > "$RUNS/$group.out" 2>&1
    status[$group]=$?
    if survivors; then lingering=yes; fi
    pinned[$RUNS/$group.out]="$(sha "$RUNS/$group.out")"
  done < <(python3 -I /tests/rust_results.py --plan /tests/groups.json)
fi
cd /tmp || exit 1
sleep 1
if survivors; then lingering=yes; fi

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
python3 -I /tests/rust_results.py /tests/groups.json "$RUNS" "$LOGS/results.json"

# Compiled criteria: Reward Kit decides each item; the scorer, not Reward Kit, writes the reward.
dir=/tmp/rk-compiled
rm -rf "$dir" && mkdir -p "$dir"
cp /tests/test_output.py /tests/reward.toml "$dir/"
(cd "$dir" && rewardkit "$dir" --workspace "$GRADED" --output "$LOGS/compiled/out.json") > "$LOGS/compiled/rewardkit.log" 2>&1

stage1
