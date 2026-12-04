FROM python:3.11-slim
RUN apt-get update && apt-get install -y --no-install-recommends git && rm -rf /var/lib/apt/lists/*
WORKDIR /app
COPY checkout/ /app/
RUN git config --global --add safe.directory /app && test "$(git rev-parse HEAD)" = "08dca284ba5446a026afdc34067b658f9da989eb"
