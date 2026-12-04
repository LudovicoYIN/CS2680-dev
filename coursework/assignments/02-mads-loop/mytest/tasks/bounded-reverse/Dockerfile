FROM python:3.11-slim
RUN apt-get update && apt-get install -y --no-install-recommends git && rm -rf /var/lib/apt/lists/*
WORKDIR /app
ARG SOURCE_REPO=https://github.com/more-itertools/more-itertools.git
RUN --mount=type=bind,source=.,target=/course-source \
    if [ -d /course-source/checkout/.git ]; then \
      cp -a /course-source/checkout/. /app/; \
    else \
      git init -q . && git fetch -q --depth 1 "$SOURCE_REPO" b21ec4ee8e139ebe297e2221980a694bebb69523 && git checkout -q --detach FETCH_HEAD; \
    fi && git config --global --add safe.directory /app && test "$(git rev-parse HEAD)" = "b21ec4ee8e139ebe297e2221980a694bebb69523"
