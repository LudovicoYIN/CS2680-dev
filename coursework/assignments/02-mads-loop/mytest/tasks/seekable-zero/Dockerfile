FROM python:3.11-slim
RUN apt-get update && apt-get install -y --no-install-recommends git && rm -rf /var/lib/apt/lists/*
WORKDIR /app
ARG SOURCE_REPO=https://github.com/more-itertools/more-itertools.git
RUN --mount=type=bind,source=.,target=/course-source \
    if [ -d /course-source/checkout/.git ]; then \
      cp -a /course-source/checkout/. /app/; \
    else \
      git init -q . && git fetch -q --depth 1 "$SOURCE_REPO" ca711220a6657a22655f6fa497524d006a735c5f && git checkout -q --detach FETCH_HEAD; \
    fi && git config --global --add safe.directory /app && test "$(git rev-parse HEAD)" = "ca711220a6657a22655f6fa497524d006a735c5f"
