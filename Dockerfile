FROM python:3.11-slim

# Install system dependencies
RUN apt-get update && apt-get install -y \
    default-mysql-client \
    gnupg \
    && rm -rf /var/lib/apt/lists/*

# Set working directory
WORKDIR /app

# Copy requirements first for better caching
COPY requirements.txt .

# Install Python dependencies
RUN pip install --no-cache-dir -r requirements.txt

# Copy application files
COPY backup_manager.py .
COPY decrypt_backup.py .

# Create directories for backups and logs
RUN mkdir -p /app/backups /app/logs

# Run the backup manager
CMD ["python", "backup_manager.py"]
