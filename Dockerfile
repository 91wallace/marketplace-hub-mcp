FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY marketplace_hub_mcp ./marketplace_hub_mcp
COPY space.py .
ENV HOST=0.0.0.0 PORT=7860 DEMO_MODE=true
EXPOSE 7860
CMD ["python", "space.py"]
