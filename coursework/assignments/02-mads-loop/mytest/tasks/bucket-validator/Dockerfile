FROM python:3.11-slim
RUN apt-get update && apt-get install -y --no-install-recommends git && rm -rf /var/lib/apt/lists/*
WORKDIR /app
COPY checkout/ /app/
RUN git config --global --add safe.directory /app && test "$(git rev-parse HEAD)" = "1ea82a711c69f590054987b5cb194157f8ce8ac4"
