FROM python:3.12-slim

WORKDIR /app

COPY pyproject.toml README.md LICENCE ./
COPY main.py ./
COPY src/ ./src/

RUN pip install --no-cache-dir .

ENV MCP_TRANSPORT=streamable-http
ENV PORT=8000
EXPOSE 8000

CMD ["met-eireann-mcp"]
