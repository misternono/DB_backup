# PowerShell script to import GPG keys into the Docker container
# Usage: .\import_keys.ps1 [path_to_backup_tar_gz]

param (
    [string]$BackupFile = "gnupg-backup.tar.gz"
)

if (-not (Test-Path $BackupFile)) {
    Write-Host "Error: Backup file '$BackupFile' not found!" -ForegroundColor Red
    Write-Host "Usage: .\import_keys.ps1 [path_to_backup_tar_gz]"
    exit 1
}

Write-Host "Importing keys from $BackupFile..." -ForegroundColor Cyan

# Check if container is running
$containerRunning = docker ps | Select-String "mysql-backup"
if (-not $containerRunning) {
    Write-Host "Error: mysql-backup container is not running!" -ForegroundColor Red
    Write-Host "Please start it first: docker compose up -d"
    exit 1
}

# Copy backup to container
Write-Host "Copying backup to container..." -ForegroundColor Yellow
docker cp "$BackupFile" mysql-backup:/tmp/keys_backup.tar.gz

# Extract in container
Write-Host "Extracting keys..." -ForegroundColor Yellow
# We use a combined command to clean, extract, and set permissions
docker exec mysql-backup bash -c "rm -rf /root/.gnupg && mkdir -p /root/.gnupg && tar xzf /tmp/keys_backup.tar.gz -C /root && chown -R root:root /root/.gnupg && chmod 700 /root/.gnupg"

# Verify import
Write-Host "Verifying import..." -ForegroundColor Yellow
docker exec mysql-backup gpg --list-keys

# Restart container
Write-Host "Restarting container..." -ForegroundColor Yellow
docker compose restart mysql-backup

Write-Host "Done! Keys imported successfully." -ForegroundColor Green
