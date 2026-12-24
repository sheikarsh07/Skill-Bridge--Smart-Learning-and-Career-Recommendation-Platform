
FROM python:3.11-slim

WORKDIR /app

# Create directory for SQLite database
RUN mkdir -p /app/data

# Install Python dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy the complete application
COPY . .

EXPOSE 5000

CMD ["python", "app.py"]
