# 1. Start from a small Linux that already has Python
FROM python:3.12-slim

# 2. Install git, because the agent's answer comes from "git diff"
RUN apt-get update && apt-get install -y git

# 3. Install the package the agent uses to call the model
RUN pip install --no-cache-dir openai

# 4. Work in this folder
WORKDIR /app

# 5. Copy in only the two files the agent may see
COPY report.py prices.csv ./

# 6. Save the starting point, so git can show what the agent changed
RUN git init -q \
 && git config --global user.name "student" \
 && git config --global user.email "student@example.com" \
 && git add . \
 && git commit -q -m "Starting point"