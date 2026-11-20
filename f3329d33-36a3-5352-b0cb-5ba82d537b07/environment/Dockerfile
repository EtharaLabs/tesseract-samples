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
 && mkdir /src \
 && git -C repo archive --format=tar FETCH_HEAD | tar -x -C /src \
 && rm -rf repo
WORKDIR /src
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
      chromium=155.0.8059.39-1~deb12u1 \
      nodejs \
      patch=2.7.6-7 \
      libgl1-mesa-dev=22.3.6-1+deb12u2 \
      xorg-dev=1:7.7+23 \
 && rm -rf /var/lib/apt/lists/* \
 && groupadd --gid 1000 agent \
 && useradd --uid 1000 --gid 1000 --create-home --shell /bin/bash agent
COPY --from=fetch --chown=1000:1000 /gomod /home/agent/go/pkg/mod
COPY --from=fetch --chown=1000:1000 /src /app
COPY --chown=1000:1000 assets/ /task/assets/
ENV GOTOOLCHAIN=local GOFLAGS=-mod=mod GOPROXY=off GOSUMDB=off \
    GOPATH=/home/agent/go GOMODCACHE=/home/agent/go/pkg/mod GOCACHE=/home/agent/.cache/go-build
LABEL org.opencontainers.image.source="https://github.com/fyne-io/fyne" \
      org.opencontainers.image.revision="43ed2dc5a40f476885557e56d081750a3e76f678" \
      org.opencontainers.image.licenses="BSD-3-Clause" \
      org.opencontainers.image.base.digest="sha256:1a6d4452c65dea36aac2e2d606b01b4a029ec90cc1ae53890540ce6173ea77ac"
USER 1000:1000
WORKDIR /app
RUN go test -count=1 -run '^$' ./widget > /dev/null
# The agent runs as uid 1000 through task.toml [agent] user; the image itself ends as root so the
# sandbox can start it.
USER 0
CMD ["bash"]
