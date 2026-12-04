FROM python:3.11-slim
RUN apt-get update && apt-get install -y --no-install-recommends git && rm -rf /var/lib/apt/lists/*
WORKDIR /app
COPY checkout/ /app/
RUN git config --global --add safe.directory /app && test "$(git rev-parse HEAD)" = "ca711220a6657a22655f6fa497524d006a735c5f"
