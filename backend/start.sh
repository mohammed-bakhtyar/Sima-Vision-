#!/bin/bash

# Start the Telegram listener in the background
python telegram_listener.py &

# Start the API server in the foreground
# Note: Hugging Face Spaces expects the web server to run on port 7860
# We will use an environment variable or simply replace the port in api_server.py
# For safety, let's just run it. If your api_server.py uses PORT variable, HF sets PORT=7860 automatically.
python api_server.py
