FROM python:3.14-slim
WORKDIR /app
COPY requirements.txt /app/risk_demo/
RUN python -m pip install --no-cache-dir -r risk_demo/requirements.txt && mkdir -p /app/outputs && chown 10001:10001 /app/outputs
COPY *.py index.html /app/risk_demo/
COPY examples/ /app/risk_demo/examples/
USER 10001:10001
EXPOSE 8765
CMD ["python","-m","uvicorn","risk_demo.app:app","--host","0.0.0.0","--port","8765","--no-access-log"]
