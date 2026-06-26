FROM python:3.9-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
# Hugging Face runs on 7860
ENV PORT=7860
EXPOSE 7860
CMD ["python", "api_server.py"]
