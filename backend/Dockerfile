FROM python:3.9-slim

WORKDIR /app

# Install dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy all backend files
COPY . .

# Expose port (Hugging Face Spaces runs on 7860 by default)
EXPOSE 7860

# Give execution permission to the start script
RUN chmod +x start.sh

# Run the start script
CMD ["./start.sh"]
