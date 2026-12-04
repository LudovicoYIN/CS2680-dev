FROM python:3.11-slim
RUN apt-get update && apt-get install -y --no-install-recommends git && rm -rf /var/lib/apt/lists/*
WORKDIR /app
COPY checkout/ /app/
RUN git config --global --add safe.directory /app && test "$(git rev-parse HEAD)" = "bc8be1013ac90fe3c1df8aae646b02605d578818"
