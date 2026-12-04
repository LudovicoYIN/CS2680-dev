FROM python:3.11-slim
RUN apt-get update && apt-get install -y --no-install-recommends git && rm -rf /var/lib/apt/lists/*
WORKDIR /app
COPY checkout/ /app/
RUN git config --global --add safe.directory /app && test "$(git rev-parse HEAD)" = "b21ec4ee8e139ebe297e2221980a694bebb69523"
