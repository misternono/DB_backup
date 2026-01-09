# GPG Key Storage Guide

## Your GPG Key Information

**Key ID:** `4765D0B24A521842`  
**Full Fingerprint:** `13546CDDB7F05E905C76DD184765D0B24A521842`  
**Name:** MySQL Backup System  
**Email:** backup@clinicdb.local  

## How to Persist GPG Keys

The GPG keys are currently stored inside the Docker container at `/root/.gnupg`. To ensure they persist across container restarts and rebuilds, you need to mount this directory as a volume.

### Method 1: Export and Backup Keys (Recommended)

This is the safest method - export the keys and store them securely:

```powershell
# Export the GPG keys from the container
docker exec mysql-backup tar czf /tmp/gnupg-backup.tar.gz -C /root .gnupg

# Copy to host
docker cp mysql-backup:/tmp/gnupg-backup.tar.gz ./gnupg-backup.tar.gz

# Store this file securely (encrypted backup location, password manager, etc.)
```

**To restore keys later:**
```powershell
# Copy backup to container
docker cp gnupg-backup.tar.gz mysql-backup:/tmp/

# Extract
docker exec mysql-backup tar xzf /tmp/gnupg-backup.tar.gz -C /root
```

### Method 2: Volume Mount (Persistent Storage)

Update your `docker-compose.yml` to mount the GPG directory:

1. First, export the current keys to host:
```powershell
# Create directory for GPG keys
mkdir .gnupg

# Copy current keys from container
docker cp mysql-backup:/root/.gnupg/. ./.gnupg/
```

2. Update `docker-compose.yml`:
```yaml
volumes:
  - ./config.yaml:/app/config.yaml:ro
  - ./backups:/app/backups
  - ./logs:/app/logs
  - ./.gnupg:/root/.gnupg  # Add this line
```

3. Restart container:
```powershell
docker compose down
docker compose up -d
```

**⚠️ Security Note:** The `.gnupg` directory contains your private key. Keep it secure:
- Add `.gnupg/` to `.gitignore` (already done)
- Set appropriate file permissions
- Consider encrypting the directory or storing it in a secure location

### Method 3: Docker Volume (Production)

For production, use a named Docker volume:

```yaml
volumes:
  - ./config.yaml:/app/config.yaml:ro
  - ./backups:/app/backups
  - ./logs:/app/logs
  - gpg-keys:/root/.gnupg  # Named volume

volumes:
  gpg-keys:
    driver: local
```

## Public Key Backup

Your public key has been saved to `gpg-public-key.asc`. This can be shared with others if they need to encrypt files for you, but keep your private key secure!

## Verifying Encryption Works

After persisting the keys, test encryption:

```powershell
# Restart container
docker compose restart

# Check logs to see if backup is encrypted
docker compose logs -f

# You should see encrypted .gpg files in backups/
ls backups/
```

## Decrypting Backups

To decrypt a backup, you need the private key. Use the decrypt script:

```powershell
# Decrypt a backup
docker exec mysql-backup python decrypt_backup.py /app/backups/clinicdb_backup_YYYYMMDD_HHMMSS.sql.gpg
```

## Key Rotation (Future)

If you need to generate a new key in the future:
1. Export old backups and decrypt them
2. Generate new key with `setup-gpg.ps1`
3. Update `config.yaml` with new key ID
4. Re-encrypt old backups if needed

## Current Status

✅ GPG key generated  
✅ Key ID added to config.yaml  
⚠️ Keys need to be persisted (choose method above)  
⚠️ Container needs restart to use new key  

## Next Steps

1. **Choose a persistence method** (Method 1 recommended for backup, Method 2 for convenience)
2. **Restart the container:** `docker compose restart`
3. **Verify encryption:** Check that new backups have `.gpg` extension
4. **Test decryption:** Ensure you can decrypt backups
