# syntax=docker/dockerfile:1.20@sha256:26147acbda4f14c5add9946e2fd2ed543fc402884fd75146bd342a7f6271dc1d

FROM --platform=$BUILDPLATFORM golang:1.24.13-bookworm@sha256:1a6d4452c65dea36aac2e2d606b01b4a029ec90cc1ae53890540ce6173ea77ac AS fetch
ARG REPOSITORY=https://github.com/fyne-io/fyne.git
ARG BASE_COMMIT=43ed2dc5a40f476885557e56d081750a3e76f678
SHELL ["/bin/bash", "-o", "pipefail", "-c"]
ENV GOTOOLCHAIN=local GOFLAGS=-mod=mod GOMODCACHE=/gomod
WORKDIR /fetch
RUN git init -q repo \
 && git -C repo fetch -q --depth 1 "$REPOSITORY" "$BASE_COMMIT" \
 && test "$(git -C repo rev-parse FETCH_HEAD)" = "$BASE_COMMIT" \
 && mkdir -p /src/base \
 && git -C repo archive --format=tar FETCH_HEAD | tar -x -C /src/base \
 && rm -rf repo
COPY graded-tests.patch /fetch/graded-tests.patch
COPY richtext_truncate_hidden_test.go /fetch/richtext_truncate_hidden_test.go
RUN cp -a /src/base /src/app \
 && git -C /src/app apply --verbose /fetch/graded-tests.patch \
 && test ! -e /src/app/widget/richtext_truncate_hidden_test.go \
 && cp /fetch/richtext_truncate_hidden_test.go /src/app/widget/
WORKDIR /src/app
COPY gomodproxy.tgz.part-00 /fetch/
# Go modules come from the GOPROXY-format set shipped in this context (no network at build time).
RUN echo "c52b8991025e5c94f6a51367a2ddca94abf226bb8d7e5600706a8721b214d5d4  /fetch/gomodproxy.tgz.part-00" | sha256sum -c --quiet - \
 && mkdir -p /gomodproxy && tar -xzf /fetch/gomodproxy.tgz.part-00 -C /gomodproxy \
 && export GOPROXY=file:///gomodproxy GOSUMDB=off \
 && find /gomodproxy -name '*.zip' -printf '%P\n' | sed -E 's#/@v/#@#; s#\.zip$##; s#!([a-z])#\U\1#g' | sort | xargs -r go mod download \
 && go mod verify \
 && go list -deps -test ./... > /dev/null

FROM golang:1.24.13-bookworm@sha256:1a6d4452c65dea36aac2e2d606b01b4a029ec90cc1ae53890540ce6173ea77ac AS runtime
SHELL ["/bin/bash", "-o", "pipefail", "-c"]
COPY debian-snapshot.sources /etc/apt/sources.list.d/debian.sources
RUN rm -f /etc/apt/sources.list.d/debian.sources.dpkg-dist \
 && apt-get -o Acquire::Check-Valid-Until=false update \
 && apt-get install -y --no-install-recommends \
      python3=3.11.2-1+b1 \
      libgl1-mesa-dev=22.3.6-1+deb12u2 \
      xorg-dev=1:7.7+23 \
 && rm -rf /var/lib/apt/lists/* \
 && groupadd --gid 10001 verifier \
 && useradd --uid 10001 --gid 10001 --create-home --shell /bin/bash verifier \
 && groupadd --gid 1001 solver \
 && useradd --uid 1001 --gid 1001 --no-create-home --home-dir /nonexistent --shell /usr/sbin/nologin solver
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
WORKDIR /go
COPY --from=fetch --chown=10001:10001 /gomod /home/verifier/go/pkg/mod
COPY --from=fetch --chown=10001:10001 /src/base /verify/base
COPY --from=fetch --chown=10001:10001 /src/app /verify/app
COPY judge.toml rubric-reference.md scoring.json groups.json reference-trajectory.sha256 /tests/
COPY judge/prompt.md judge/stages.json /tests/judge/
COPY judge-controls.json cheat-checks.json /tests/
COPY --chmod=0755 combine.py /tests/combine.py
COPY test.sh test_output.py reward.toml inspect_delivery.py go_results.py stage1.py judge_run.py final_reward.py /tests/
ENV GOTOOLCHAIN=local GOFLAGS=-mod=mod GOPROXY=off GOSUMDB=off \
    GOPATH=/home/verifier/go GOMODCACHE=/home/verifier/go/pkg/mod GOCACHE=/home/verifier/.cache/go-build
LABEL org.opencontainers.image.source="https://github.com/fyne-io/fyne" \
      org.opencontainers.image.revision="43ed2dc5a40f476885557e56d081750a3e76f678" \
      org.opencontainers.image.licenses="BSD-3-Clause" \
      org.opencontainers.image.base.digest="sha256:1a6d4452c65dea36aac2e2d606b01b4a029ec90cc1ae53890540ce6173ea77ac"
USER 0
WORKDIR /verify/app
RUN go test -count=1 -run '^$' ./widget > /dev/null
CMD ["bash", "/tests/test.sh"]
