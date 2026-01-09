# PowerShell script to generate GPG key in Docker container

Write-Host "Generating GPG Key in Docker Container..." -ForegroundColor Green
Write-Host ""

# Create the GPG key generation config
$gpgConfig = @"
Key-Type: RSA
Key-Length: 4096
Name-Real: MySQL Backup System
Name-Email: backup@clinicdb.local
Expire-Date: 0
%no-protection
%commit
"@

# Save to temp file
$gpgConfig | Out-File -FilePath "gpg-gen-key.conf" -Encoding ASCII

# Copy to container
docker cp gpg-gen-key.conf mysql-backup:/tmp/gpg-gen-key.conf

# Generate the key
Write-Host "Creating GPG key (this may take a minute)..." -ForegroundColor Yellow
docker exec mysql-backup gpg --batch --gen-key /tmp/gpg-gen-key.conf

# Get the key ID
Write-Host ""
Write-Host "========================================" -ForegroundColor Cyan
Write-Host "GPG Keys:" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan
docker exec mysql-backup gpg --list-keys

# Extract key ID
$keyOutput = docker exec mysql-backup gpg --list-keys --keyid-format LONG "MySQL Backup System"
$keyId = ($keyOutput | Select-String -Pattern "pub\s+\w+/(\w+)" | ForEach-Object { $_.Matches.Groups[1].Value })

Write-Host ""
Write-Host "========================================" -ForegroundColor Green
Write-Host "Key ID: $keyId" -ForegroundColor Green
Write-Host "========================================" -ForegroundColor Green
Write-Host ""
Write-Host "Update your config.yaml with this Key ID:" -ForegroundColor Yellow
Write-Host "  gpg:" -ForegroundColor White
Write-Host "    recipient: $keyId" -ForegroundColor White
Write-Host ""

# Export public key for backup
Write-Host "Exporting public key to gpg-public-key.asc..." -ForegroundColor Yellow
docker exec mysql-backup gpg --armor --export "$keyId" > gpg-public-key.asc

Write-Host ""
Write-Host "========================================" -ForegroundColor Cyan
Write-Host "Next Steps:" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan
Write-Host "1. Update config.yaml with the Key ID above" -ForegroundColor White
Write-Host "2. Persist the GPG directory (see instructions below)" -ForegroundColor White
Write-Host "3. Restart the container: docker compose restart" -ForegroundColor White
Write-Host ""

# Cleanup
Remove-Item gpg-gen-key.conf -ErrorAction SilentlyContinue

Write-Host "Done! Public key saved to: gpg-public-key.asc" -ForegroundColor Green
