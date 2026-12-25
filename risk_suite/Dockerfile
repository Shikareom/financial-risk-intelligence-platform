FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 RISK_USE_CURRENT=1
WORKDIR /opt/risk
COPY requirements.txt /tmp/requirements.txt
RUN python -m pip install --no-cache-dir -r /tmp/requirements.txt && useradd -m -u 10020 analyst && mkdir -p /opt/risk/outputs/risk_suite && chown -R analyst /opt/risk/outputs
COPY . risk_suite/
USER analyst
EXPOSE 8787
HEALTHCHECK --interval=15s --timeout=5s --start-period=10s --retries=4 CMD ["python","-c","from urllib.request import urlopen;urlopen('http://127.0.0.1:8787/ready', timeout=3)"]
CMD ["python","-m","uvicorn","risk_suite.service:app","--host","0.0.0.0","--port","8787","--no-access-log"]
