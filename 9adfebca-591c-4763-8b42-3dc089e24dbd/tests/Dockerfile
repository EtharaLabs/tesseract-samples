# syntax=docker/dockerfile:1.20@sha256:26147acbda4f14c5add9946e2fd2ed543fc402884fd75146bd342a7f6271dc1d

FROM node:24.22.1-bookworm@sha256:6449e19d8184d84062525b6a7524def03146c2cb04a7f08b076680d0e8e4240a
RUN groupmod -g 10001 node && usermod -u 10001 -g 10001 node
ARG REPOSITORY=https://github.com/facebook/lexical.git
ARG BASE_COMMIT=b0f5225cb339ea55f77e88e0291c30249a643098
SHELL ["/bin/bash", "-o", "pipefail", "-c"]
COPY debian-snapshot.sources /etc/apt/sources.list.d/debian.sources
RUN rm -f /etc/apt/sources.list.d/debian.sources.dpkg-dist \
 && echo 'Acquire::Check-Valid-Until "false";' > /etc/apt/apt.conf.d/99snapshot \
 && apt-get update \
 && apt-get install -y --no-install-recommends \
      python3=3.11.2-1+b1 \
      patch=2.7.6-7 \
 && rm -rf /var/lib/apt/lists/* \
 && mkdir -p /verify /tests /fetch && chown node:node /verify /fetch \
 && groupadd --gid 1001 solver \
 && useradd --uid 1001 --gid 1001 --no-create-home --home-dir /nonexistent --shell /usr/sbin/nologin solver \
 && command -v setpriv pgrep pkill sha256sum > /dev/null
COPY --from=ghcr.io/astral-sh/uv:0.9.5@sha256:f459f6f73a8c4ef5d69f4e6fbbdb8af751d6fa40ec34b39a1ab469acd6e289b7 /uv /usr/local/bin/uv
ENV UV_PYTHON_INSTALL_DIR=/opt/uv/python UV_TOOL_DIR=/opt/uv/tools UV_TOOL_BIN_DIR=/usr/local/bin UV_EXCLUDE_NEWER=2026-10-16T00:00:00Z LITELLM_LOCAL_MODEL_COST_MAP=True UV_HTTP_TIMEOUT=300
# The judge answers each criterion with its reasoning before its score: the patch reorders the
# response schema and the prompt example of Reward Kit 0.2.1, and changes nothing else.
COPY rewardkit-reasoning-first.patch /tmp/rewardkit-reasoning-first.patch
RUN uv tool install --python 3.12 harbor-rewardkit==0.2.1
WORKDIR /opt/uv/tools/harbor-rewardkit/lib/python3.12/site-packages
RUN echo "7043b7ee79e47fa28499b9b4313082fae296f62da6cd75a10e8f74aa3f4cee6e  rewardkit/judges.py" | sha256sum -c - \
 && git apply --verbose /tmp/rewardkit-reasoning-first.patch \
 && echo "4a9d531ba1592b878d0edd7f62eb126e49d1516e90a57044a56da0f169305cdc  rewardkit/judges.py" | sha256sum -c - \
 && rm -rf rewardkit/__pycache__ /tmp/rewardkit-reasoning-first.patch \
 && rewardkit --help > /dev/null
WORKDIR /
ENV HUSKY=0 CI=1 COREPACK_HOME=/home/node/.cache/corepack PLAYWRIGHT_BROWSERS_PATH=/home/node/.cache/ms-playwright \
    PATH=/home/node/.local/bin:/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin
USER 10001:10001
WORKDIR /fetch
# /verify/base is the untouched revision the delivery is compared with; /verify/app becomes the graded
# tree: the same revision with its dependencies, then the graded and verifier-owned tests, the
# verifier's lock, its config, and the graded files bound to the lock's signed registrar.
RUN git init -q repo \
 && git -C repo fetch -q --depth 1 "$REPOSITORY" "$BASE_COMMIT" \
 && test "$(git -C repo rev-parse FETCH_HEAD)" = "$BASE_COMMIT" \
 && mkdir -p /verify/base /verify/app \
 && git -C repo archive --format=tar FETCH_HEAD | tar -x -C /verify/base \
 && git -C repo archive --format=tar FETCH_HEAD | tar -x -C /verify/app \
 && rm -rf repo
WORKDIR /verify/app
RUN mkdir -p /home/node/.local/bin && corepack enable --install-directory /home/node/.local/bin && corepack prepare pnpm@11.24.0 --activate \
 && pnpm install --frozen-lockfile > /dev/null
USER 0
RUN apt-get update && npx playwright install-deps chromium > /dev/null && rm -rf /var/lib/apt/lists/*
USER 10001:10001
RUN npx playwright install chromium > /dev/null
COPY --chown=10001:10001 graded-tests.patch graded_config.py graded_tests.py groups.json /fetch/
COPY --chown=10001:10001 graded/ /fetch/graded/
RUN patch -p1 -s --forward < /fetch/graded-tests.patch \
 && mkdir -p graded && cp /fetch/graded/lock.ts graded/ \
 && python3 /fetch/graded_config.py vitest.config.mts \
 && python3 /fetch/graded_tests.py /fetch/groups.json
COPY judge.toml rubric-reference.md scoring.json groups.json reference-trajectory.sha256 /tests/
COPY judge/prompt.md judge/stages.json /tests/judge/
COPY judge-controls.json cheat-checks.json /tests/
COPY --chmod=0755 combine.py /tests/combine.py
COPY test.sh test_output.py reward.toml inspect_delivery.py scan_tokens.mjs vitest_results.py stage1.py judge_run.py final_reward.py /tests/
LABEL org.opencontainers.image.source="https://github.com/facebook/lexical" \
      org.opencontainers.image.revision="b0f5225cb339ea55f77e88e0291c30249a643098" \
      org.opencontainers.image.licenses="MIT" \
      org.opencontainers.image.base.digest="sha256:6449e19d8184d84062525b6a7524def03146c2cb04a7f08b076680d0e8e4240a"
# Warm Vite's dependency cache with a test that passes at base_commit, under a throwaway secret.
RUN printf '%s\n' "$(od -An -N32 -tx1 /dev/urandom | tr -d ' \n')" > /tmp/warm.secret \
 && GRADED_SECRET_FILE=/tmp/warm.secret GRADED_VERDICT_FILE=/tmp/warm.verdicts \
    npx vitest run --project browser packages/lexical-selection/src/__tests__/browser/dedupeSelectionRectsUnderpaint.test.ts > /dev/null \
 && test -s /tmp/warm.verdicts \
 && rm -rf /tmp/warm.secret /tmp/warm.verdicts .vitest
USER 0
CMD ["bash", "/tests/test.sh"]
