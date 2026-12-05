FROM python:3.12-slim

WORKDIR /app
RUN useradd --create-home --uid 10001 appuser
COPY requirements.txt .
RUN pip install --no-cache-dir --require-hashes -r requirements.txt
COPY . .
USER appuser

ENV PYTHONUNBUFFERED=1 \
    COMPANY_OS_HOST=0.0.0.0 \
    COMPANY_OS_PORT=8741 \
    COMPANY_OS_PROVIDER_MODE=mock \
    COMPANY_OS_WORKER=1 \
    COMPANY_OS_POLL_SECONDS=5 \
    COMPANY_OS_MAX_CONCURRENCY=1

EXPOSE 8741
CMD ["python", "-m", "company_os"]
