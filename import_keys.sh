#!/bin/bash
# Script to import GPG keys into the Docker container
# Usage: ./import_keys.sh [path_to_backup_tar_gz]

BACKUP_FILE="${1:-gnupg-backup.tar.gz}"

if [ ! -f "$BACKUP_FILE" ]; then
    echo "Error: Backup file '$BACKUP_FILE' not found!"
    echo "Usage: ./import_keys.sh [path_to_backup_tar_gz]"
    exit 1
fi

echo "Importing keys from $BACKUP_FILE..."

# Check if container is running
if ! docker ps | grep -q mysql-backup; then
    echo "Error: mysql-backup container is not running!"
    echo "Please start it first: docker compose up -d"
    exit 1
fi

# Copy backup to container
echo "Copying backup to container..."
docker cp "$BACKUP_FILE" mysql-backup:/tmp/keys_backup.tar.gz

# Extract in container
echo "Extracting keys..."
docker exec mysql-backup bash -c "rm -rf /root/.gnupg && mkdir -p /root/.gnupg && tar xzf /tmp/keys_backup.tar.gz -C /root && chown -R root:root /root/.gnupg && chmod 700 /root/.gnupg"

# Verify import
echo "Verifying import..."
docker exec mysql-backup gpg --list-keys

# Restart container to ensure services pick up new keys if needed (though for gpg cli usually not strictly necessary, good practice)
echo "Restarting container..."
docker compose restart mysql-backup

echo "Done! Keys imported successfully."
