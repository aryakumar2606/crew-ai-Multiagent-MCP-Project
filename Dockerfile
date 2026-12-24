FROM python:3.12-slim

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    CREWAI_DISABLE_TELEMETRY=true \
    OTEL_SDK_DISABLED=true

WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
RUN useradd --create-home app
COPY --chown=app:app app.py dataset_workspace.py ./
COPY --chown=app:app agents agents
COPY --chown=app:app config config
COPY --chown=app:app function_tools function_tools
COPY --chown=app:app mcp_server/*.py mcp_server/
COPY --chown=app:app sample_data sample_data

USER app
EXPOSE 8501
CMD ["streamlit", "run", "app.py", "--server.address=0.0.0.0", "--server.headless=true", "--server.maxUploadSize=10", "--browser.gatherUsageStats=false"]
