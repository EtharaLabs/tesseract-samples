# syntax=docker/dockerfile:1.20@sha256:26147acbda4f14c5add9946e2fd2ed543fc402884fd75146bd342a7f6271dc1d

# The repository at base_commit, without history, fetched once on the build platform.
FROM --platform=$BUILDPLATFORM node:24.22.1-bookworm@sha256:6449e19d8184d84062525b6a7524def03146c2cb04a7f08b076680d0e8e4240a AS fetch
ARG REPOSITORY=https://github.com/facebook/lexical.git
ARG BASE_COMMIT=b0f5225cb339ea55f77e88e0291c30249a643098
SHELL ["/bin/bash", "-o", "pipefail", "-c"]
RUN git init -q /fetch \
 && git -C /fetch fetch -q --depth 1 "$REPOSITORY" "$BASE_COMMIT" \
 && test "$(git -C /fetch rev-parse FETCH_HEAD)" = "$BASE_COMMIT" \
 && mkdir -p /src \
 && git -C /fetch archive --format=tar FETCH_HEAD | tar -x -C /src

FROM node:24.22.1-bookworm@sha256:6449e19d8184d84062525b6a7524def03146c2cb04a7f08b076680d0e8e4240a AS runtime
SHELL ["/bin/bash", "-o", "pipefail", "-c"]
COPY debian-snapshot.sources /etc/apt/sources.list.d/debian.sources
RUN rm -f /etc/apt/sources.list.d/debian.sources.dpkg-dist \
 && echo 'Acquire::Check-Valid-Until "false";' > /etc/apt/apt.conf.d/99snapshot \
 && apt-get -o Acquire::Check-Valid-Until=false update \
 && apt-get install -y --no-install-recommends \
      chromium=155.0.8059.39-1~deb12u1 \
      ffmpeg=7:5.1.9-0+deb12u1 \
      patch=2.7.6-7 \
 && rm -rf /var/lib/apt/lists/*
ENV HUSKY=0 CI=1 COREPACK_HOME=/home/node/.cache/corepack PNPM_HOME=/home/node/.local/share/pnpm
RUN mkdir -p /app /task && chown node:node /app /task
COPY --from=fetch --chown=1000:1000 /src /app
USER 1000:1000
WORKDIR /app
RUN mkdir -p /home/node/.local/bin && corepack enable --install-directory /home/node/.local/bin && corepack prepare pnpm@11.24.0 --activate \
 && /home/node/.local/bin/pnpm install --frozen-lockfile > /dev/null
ENV PATH=/home/node/.local/bin:/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin PLAYWRIGHT_BROWSERS_PATH=/home/node/.cache/ms-playwright
USER 0
RUN apt-get update && npx playwright install-deps chromium > /dev/null && rm -rf /var/lib/apt/lists/*
USER 1000:1000
RUN npx playwright install chromium > /dev/null
COPY --chown=1000:1000 assets/ /task/assets/
LABEL org.opencontainers.image.source="https://github.com/facebook/lexical" \
      org.opencontainers.image.revision="b0f5225cb339ea55f77e88e0291c30249a643098" \
      org.opencontainers.image.licenses="MIT" \
      org.opencontainers.image.base.digest="sha256:6449e19d8184d84062525b6a7524def03146c2cb04a7f08b076680d0e8e4240a"
# Warm Vite's dependency cache with a browser test that passes at base_commit.
RUN npx vitest run --project browser packages/lexical-selection/src/__tests__/browser/dedupeSelectionRectsUnderpaint.test.ts > /dev/null \
 && rm -rf .vitest
# The agent runs as its own uid through task.toml [agent] user; the image itself ends as root so
# the sandbox can start it.
USER 0
CMD ["bash"]
