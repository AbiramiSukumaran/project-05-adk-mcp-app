FROM python:3.12-slim

ARG TOOLBOX_VERSION=1.19.0

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    TOOLBOX_URL=http://127.0.0.1:5000 \
    PORT=8080

WORKDIR /app

ARG TARGETARCH=amd64
RUN apt-get update && apt-get install -y --no-install-recommends curl ca-certificates \
    && curl -fsSL -o /usr/local/bin/toolbox \
       "https://storage.googleapis.com/mcp-toolbox-for-databases/v${TOOLBOX_VERSION}/linux/${TARGETARCH}/toolbox" \
    && chmod +x /usr/local/bin/toolbox \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt /app/requirements.txt
RUN pip install --no-cache-dir -r /app/requirements.txt

COPY app /app/app
COPY auraretail_agent /app/auraretail_agent
COPY toolbox /app/toolbox
COPY entrypoint.sh /app/entrypoint.sh
RUN chmod +x /app/entrypoint.sh

EXPOSE 8080

ENTRYPOINT ["/app/entrypoint.sh"]
