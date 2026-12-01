# Image for the data quality bot. Build context = repository root (it needs config/ and integrations/).
FROM python:3.12-slim
ENV PYTHONUNBUFFERED=1 GX_ANALYTICS_ENABLED=false
WORKDIR /app
COPY integrations/requirements.txt integrations/requirements.txt
RUN pip install --no-cache-dir -r integrations/requirements.txt
COPY config config
COPY integrations integrations
CMD ["python", "-m", "integrations.dq_bot.bot"]
