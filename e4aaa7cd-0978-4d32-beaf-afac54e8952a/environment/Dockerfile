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
 && mkdir /src \
 && git -C repo archive --format=tar FETCH_HEAD | tar -x -C /src \
 && rm -rf repo
WORKDIR /src
RUN cargo fetch --locked

FROM rust:1.95.0-bookworm@sha256:6258907abe69656e41cd992e0b705cdcfabcbbe3db374f92ed2d47121282d4a1 AS runtime
SHELL ["/bin/bash", "-o", "pipefail", "-c"]
COPY debian-snapshot.sources /etc/apt/sources.list.d/debian.sources
RUN rm -f /etc/apt/sources.list.d/debian.sources.dpkg-dist \
 && apt-get -o Acquire::Check-Valid-Until=false update \
 && apt-get install -y --no-install-recommends \
      pkg-config=1.8.1-1 \
      libxkbcommon-dev=1.5.0-1 \
      libgtk-3-dev=3.24.38-2~deb12u3 \
      chromium=155.0.8059.39-1~deb12u1 \
      ffmpeg=7:5.1.9-0+deb12u1 \
      nodejs \
      patch=2.7.6-7 \
 && rm -rf /var/lib/apt/lists/* \
 && groupadd --gid 1000 agent \
 && useradd --uid 1000 --gid 1000 --create-home --shell /bin/bash agent
COPY --from=fetch --chown=1000:1000 /cargo/registry /home/agent/.cargo/registry
COPY --from=fetch --chown=1000:1000 /src /app
COPY --chown=1000:1000 assets/ /task/assets/
ENV CARGO_HOME=/home/agent/.cargo CARGO_NET_OFFLINE=true CARGO_TARGET_DIR=/home/agent/target \
    CARGO_BUILD_JOBS=4 CARGO_PROFILE_DEV_DEBUG=0 CARGO_PROFILE_TEST_DEBUG=0 CARGO_TERM_COLOR=never \
    PATH=/home/agent/.cargo/bin:/usr/local/cargo/bin:/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin
LABEL org.opencontainers.image.source="https://github.com/emilk/egui" \
      org.opencontainers.image.revision="68b739a19cae5dd41922f375ded725a1953cad5b" \
      org.opencontainers.image.licenses="MIT OR Apache-2.0" \
      org.opencontainers.image.base.digest="sha256:6258907abe69656e41cd992e0b705cdcfabcbbe3db374f92ed2d47121282d4a1"
USER 1000:1000
WORKDIR /app
RUN cargo test --locked --offline -p egui_extras --no-run > /dev/null 2>&1
# The agent runs as uid 1000 through task.toml [agent] user; the image itself ends as root so the
# sandbox can start it.
USER 0
CMD ["bash"]
