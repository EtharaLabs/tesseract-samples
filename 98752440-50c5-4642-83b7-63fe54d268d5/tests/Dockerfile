# syntax=docker/dockerfile:1.20@sha256:26147acbda4f14c5add9946e2fd2ed543fc402884fd75146bd342a7f6271dc1d

FROM --platform=$BUILDPLATFORM rust:1.95.0-bookworm@sha256:6258907abe69656e41cd992e0b705cdcfabcbbe3db374f92ed2d47121282d4a1 AS fetch
ARG REPOSITORY=https://github.com/storytold/gridcraft.git
ARG BASE_COMMIT=178f3eb745a589c63b61ef97dd7b6b2d6fd48515
SHELL ["/bin/bash", "-o", "pipefail", "-c"]
ENV CARGO_HOME=/cargo
WORKDIR /fetch
RUN git init -q repo \
 && git -C repo fetch -q --depth 1 "$REPOSITORY" "$BASE_COMMIT" \
 && test "$(git -C repo rev-parse FETCH_HEAD)" = "$BASE_COMMIT" \
 && mkdir -p /src/base \
 && git -C repo archive --format=tar FETCH_HEAD | tar -x -C /src/base \
 && rm -rf repo
COPY graded-tests.patch /fetch/graded-tests.patch
RUN cp -a /src/base /src/app \
 && git -C /src/app apply --verbose /fetch/graded-tests.patch
WORKDIR /src/app
RUN cargo fetch --locked && mkdir -p /cargo/git

FROM rust:1.95.0-bookworm@sha256:6258907abe69656e41cd992e0b705cdcfabcbbe3db374f92ed2d47121282d4a1 AS runtime
SHELL ["/bin/bash", "-o", "pipefail", "-c"]
COPY debian-snapshot.sources /etc/apt/sources.list.d/debian.sources
RUN rm -f /etc/apt/sources.list.d/debian.sources.dpkg-dist \
 && apt-get -o Acquire::Check-Valid-Until=false update \
 && apt-get install -y --no-install-recommends \
      python3=3.11.2-1+b1 \
      pkg-config=1.8.1-1 \
      libxkbcommon-dev=1.5.0-1 \
      libgtk-3-dev=3.24.38-2~deb12u3 \
      libwayland-dev=1.21.0-1 libx11-dev=2:1.8.4-2+deb12u2 libxcursor-dev=1:1.2.1-1 libxrandr-dev=2:1.5.2-2+b1 libxi-dev=2:1.8-1+b1 \
      libfontconfig1-dev=2.14.1-4 libfreetype-dev=2.12.1+dfsg-5+deb12u4 mesa-vulkan-drivers=22.3.6-1+deb12u2 \
 && rm -rf /var/lib/apt/lists/* \
 && groupadd --gid 10001 verifier \
 && useradd --uid 10001 --gid 10001 --create-home --shell /bin/bash verifier \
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
COPY --from=fetch --chown=10001:10001 /cargo/registry /home/verifier/.cargo/registry
COPY --from=fetch --chown=10001:10001 /cargo/git /home/verifier/.cargo/git
COPY --from=fetch --chown=10001:10001 /src/base /verify/base
COPY --from=fetch --chown=10001:10001 /src/app /verify/app
COPY judge.toml rubric-reference.md scoring.json groups.json reference-trajectory.sha256 /tests/
COPY judge/prompt.md judge/stages.json /tests/judge/
COPY judge-controls.json cheat-checks.json /tests/
COPY --chmod=0755 combine.py /tests/combine.py
COPY test.sh test_output.py reward.toml inspect_delivery.py rust_results.py stage1.py judge_run.py final_reward.py /tests/
ENV CARGO_HOME=/home/verifier/.cargo CARGO_NET_OFFLINE=true CARGO_TARGET_DIR=/home/verifier/target \
    CARGO_BUILD_JOBS=4 CARGO_PROFILE_DEV_DEBUG=0 CARGO_PROFILE_TEST_DEBUG=0 CARGO_INCREMENTAL=0 CARGO_TERM_COLOR=never
LABEL org.opencontainers.image.source="https://github.com/storytold/gridcraft" \
      org.opencontainers.image.revision="178f3eb745a589c63b61ef97dd7b6b2d6fd48515" \
      org.opencontainers.image.licenses="MIT OR Apache-2.0" \
      org.opencontainers.image.base.digest="sha256:6258907abe69656e41cd992e0b705cdcfabcbbe3db374f92ed2d47121282d4a1"
USER 0
WORKDIR /verify/app
RUN cargo test --locked --offline -p gridcraft-ui-egui --test it --no-run > /dev/null 2>&1
CMD ["bash", "/tests/test.sh"]
