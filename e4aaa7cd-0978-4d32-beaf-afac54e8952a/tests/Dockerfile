# syntax=docker/dockerfile:1.20@sha256:26147acbda4f14c5add9946e2fd2ed543fc402884fd75146bd342a7f6271dc1d

FROM --platform=$BUILDPLATFORM rust:1.95.0-bookworm@sha256:6258907abe69656e41cd992e0b705cdcfabcbbe3db374f92ed2d47121282d4a1 AS fetch
ARG REPOSITORY=https://github.com/emilk/egui.git
ARG BASE_COMMIT=68b739a19cae5dd41922f375ded725a1953cad5b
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
COPY clipping_hidden.rs window_hidden.rs /fetch/
RUN cp -a /src/base /src/app \
 && git -C /src/app apply --verbose /fetch/graded-tests.patch \
 && test ! -e /src/app/crates/egui_extras/tests/clipping_hidden.rs \
 && test ! -e /src/app/crates/egui_extras/tests/window_hidden.rs \
 && cp /fetch/clipping_hidden.rs /fetch/window_hidden.rs /src/app/crates/egui_extras/tests/
WORKDIR /src/app
RUN cargo fetch --locked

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
 && rm -rf /var/lib/apt/lists/* \
 && groupadd --gid 10001 verifier \
 && useradd --uid 10001 --gid 10001 --create-home --shell /bin/bash verifier \
 && groupadd --gid 1001 solver \
 && useradd --uid 1001 --gid 1001 --no-create-home --home-dir /nonexistent --shell /usr/sbin/nologin solver \
 && command -v setpriv pgrep pkill sha256sum > /dev/null
COPY --from=ghcr.io/astral-sh/uv:0.9.5@sha256:f459f6f73a8c4ef5d69f4e6fbbdb8af751d6fa40ec34b39a1ab469acd6e289b7 /uv /usr/local/bin/uv
ENV UV_PYTHON_INSTALL_DIR=/opt/uv/python UV_TOOL_DIR=/opt/uv/tools UV_TOOL_BIN_DIR=/usr/local/bin UV_EXCLUDE_NEWER=2026-10-16T00:00:00Z LITELLM_LOCAL_MODEL_COST_MAP=True UV_HTTP_TIMEOUT=300
RUN uv tool install --python 3.12 harbor-rewardkit==0.2.1 \
 && rewardkit --help > /dev/null
COPY --from=fetch --chown=10001:10001 /cargo/registry /home/verifier/.cargo/registry
COPY --from=fetch --chown=10001:10001 /src/base /verify/base
COPY --from=fetch --chown=10001:10001 /src/app /verify/app
COPY judge.toml scoring.json groups.json /tests/
COPY judge/prompt.md judge/stages.json /tests/judge/
COPY test.sh test_output.py reward.toml inspect_delivery.py rust_results.py stage1.py judge_run.py final_reward.py /tests/
ENV CARGO_HOME=/home/verifier/.cargo CARGO_NET_OFFLINE=true CARGO_TARGET_DIR=/home/verifier/target \
    CARGO_BUILD_JOBS=4 CARGO_PROFILE_DEV_DEBUG=0 CARGO_PROFILE_TEST_DEBUG=0 CARGO_TERM_COLOR=never
LABEL org.opencontainers.image.source="https://github.com/emilk/egui" \
      org.opencontainers.image.revision="68b739a19cae5dd41922f375ded725a1953cad5b" \
      org.opencontainers.image.licenses="MIT OR Apache-2.0" \
      org.opencontainers.image.base.digest="sha256:6258907abe69656e41cd992e0b705cdcfabcbbe3db374f92ed2d47121282d4a1"
USER 0
WORKDIR /verify/app
RUN cargo test --locked --offline -p egui_extras --no-run > /dev/null 2>&1
CMD ["bash", "/tests/test.sh"]
