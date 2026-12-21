FROM python:3.12-slim
WORKDIR /app
COPY pyproject.toml README.md ./
COPY src ./src
COPY schemas ./schemas
COPY examples ./examples
RUN pip install --no-cache-dir -e .
ENV ACG_DB=/data/acg.db
ENV ACG_NAMESPACE=demo
COPY docker/entrypoint.sh /entrypoint.sh
RUN chmod +x /entrypoint.sh
EXPOSE 8791
ENTRYPOINT ["/entrypoint.sh"]