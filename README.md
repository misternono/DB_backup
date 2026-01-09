# MySQL Database Backup with GPG Encryption

A Python-based solution for automated MySQL database backups with GPG encryption. This tool periodically creates encrypted backups of your MySQL databases, ensuring data security and easy disaster recovery.

## Features

- 🔒 **GPG Encryption**: All backups are encrypted using GPG for secure storage
- ⏰ **Scheduled Backups**: Automatic periodic backups at configurable intervals
- 🔄 **Automatic Rotation**: Keeps only the most recent N backups to save space
- 📝 **Comprehensive Logging**: Detailed logs for monitoring and troubleshooting
- 🛠️ **Easy Restoration**: Included utility script for decrypting and restoring backups
- ⚙️ **Configurable**: YAML-based configuration for easy customization

## Prerequisites

- Python 3.7 or higher
- MySQL/MariaDB with `mysqldump` utility
- GPG (GnuPG) installed on your system
- A GPG key pair for encryption

## Installation

### 1. Install System Dependencies

**Windows:**
```powershell
# Install GPG (using Chocolatey)
choco install gpg4win

# MySQL client tools are typically included with MySQL installation
```

**Linux (Debian/Ubuntu):**
```bash
sudo apt-get update
sudo apt-get install gnupg mysql-client
```

**macOS:**
```bash
brew install gnupg mysql-client
```

### 2. Install Python Dependencies

```bash
pip install -r requirements.txt
```

### 3. Generate GPG Key (if you don't have one)

```bash
# Generate a new GPG key
gpg --full-generate-key
```

Follow the prompts:
- Select key type: `(1) RSA and RSA`
- Key size: `4096` bits
- Expiration: Choose based on your needs (0 = no expiration)
- Enter your name and email
- Set a passphrase (optional but recommended)

After generation, list your keys to get the key ID:

```bash
gpg --list-keys
```

Look for the key ID or fingerprint (e.g., `ABCD1234EFGH5678`).

## Configuration

1. Copy the example configuration:

```bash
cp config.yaml config.yaml
```

2. Edit `config.yaml` with your settings:

```yaml
database:
  host: localhost
  port: 3306
  name: your_database_name
  user: your_database_user
  password: your_database_password

backup:
  directory: ./backups
  interval_hours: 24
  retention_count: 7

gpg:
  recipient: YOUR_GPG_KEY_ID  # Replace with your GPG key ID
  always_trust: true

logging:
  level: INFO
  file: ./logs/backup.log
```

### Configuration Options

#### Database Section
- `host`: MySQL server hostname (default: localhost)
- `port`: MySQL server port (default: 3306)
- `name`: Database name to backup
- `user`: MySQL username
- `password`: MySQL password (consider using environment variables in production)

#### Backup Section
- `directory`: Where to store encrypted backups
- `interval_hours`: How often to run backups (in hours)
- `retention_count`: Number of backups to keep (older ones are deleted)

#### GPG Section
- `recipient`: Your GPG key ID or fingerprint
- `always_trust`: Trust the key without confirmation (useful for automation)

#### Logging Section
- `level`: Log verbosity (DEBUG, INFO, WARNING, ERROR, CRITICAL)
- `file`: Path to log file

## Usage

### Running the Backup Scheduler

Start the backup scheduler to run periodic backups:

```bash
python backup_manager.py
```

This will:
1. Run an immediate backup
2. Schedule backups at the configured interval
3. Continue running until stopped (Ctrl+C)

### Running a Single Backup

To run a one-time backup without starting the scheduler:

```bash
python backup_manager.py --once
```

### Using a Custom Configuration File

```bash
python backup_manager.py --config /path/to/custom_config.yaml
```

## Restoring Backups

### Decrypt a Backup

To decrypt a backup file:

```bash
python decrypt_backup.py backups/mydb_backup_20260108_120000.sql.gpg
```

This creates a decrypted SQL file in the same directory.

### Decrypt and Restore to MySQL

To decrypt and immediately restore to a database:

```bash
python decrypt_backup.py backups/mydb_backup_20260108_120000.sql.gpg \
  --restore \
  --database mydb \
  --user root \
  --password mypassword
```

### Manual Restoration

You can also decrypt and restore manually:

```bash
# Decrypt
gpg -d backups/mydb_backup_20260108_120000.sql.gpg > restored.sql

# Restore to MySQL
mysql -h localhost -u root -p mydb < restored.sql
```

## Running as a Service

### Linux (systemd)

Create a systemd service file `/etc/systemd/system/mysql-backup.service`:

```ini
[Unit]
Description=MySQL Backup Service
After=network.target mysql.service

[Service]
Type=simple
User=your_user
WorkingDirectory=/path/to/DB_backup
ExecStart=/usr/bin/python3 /path/to/DB_backup/backup_manager.py
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
```

Enable and start the service:

```bash
sudo systemctl enable mysql-backup
sudo systemctl start mysql-backup
sudo systemctl status mysql-backup
```

### Windows (Task Scheduler)

1. Open Task Scheduler
2. Create a new task
3. Set trigger to "At startup"
4. Set action to run: `python C:\path\to\DB_backup\backup_manager.py`
5. Configure to run whether user is logged in or not

## Docker Support

### Build Docker Image

```bash
docker build -t mysql-backup .
```

### Run with Docker

```bash
docker run -d \
  --name mysql-backup \
  -v $(pwd)/config.yaml:/app/config.yaml \
  -v $(pwd)/backups:/app/backups \
  -v $(pwd)/logs:/app/logs \
  mysql-backup
```

### Using Docker Compose

```bash
docker-compose up -d
```

## Troubleshooting

### GPG Key Not Found

**Error:** `GPG key 'XXXXX' not found in keyring`

**Solution:** Verify your key ID is correct:
```bash
gpg --list-keys
```

### MySQL Connection Failed

**Error:** `MySQL dump failed: Access denied`

**Solutions:**
- Verify database credentials in `config.yaml`
- Ensure MySQL user has appropriate permissions
- Test connection manually: `mysql -h HOST -u USER -p DATABASE`

### Permission Denied

**Error:** `Permission denied: './backups'`

**Solution:** Ensure the backup directory is writable:
```bash
mkdir -p backups logs
chmod 755 backups logs
```

### Encryption Failed

**Error:** `GPG encryption failed`

**Solutions:**
- Ensure GPG is installed: `gpg --version`
- Verify your GPG key exists: `gpg --list-keys`
- Try setting `always_trust: true` in config

## Security Considerations

1. **Protect Configuration File**: The `config.yaml` contains sensitive credentials
   ```bash
   chmod 600 config.yaml
   ```

2. **Use Environment Variables**: For production, consider using environment variables instead of storing passwords in config files

3. **Secure Backup Storage**: Store encrypted backups in a secure location with appropriate access controls

4. **Key Management**: Keep your GPG private key secure and backed up separately

5. **Network Security**: If backing up remote databases, use SSL/TLS connections

## File Structure

```
DB_backup/
├── backup_manager.py      # Main backup script
├── decrypt_backup.py      # Decryption utility
├── config.yaml            # Configuration file
├── requirements.txt       # Python dependencies
├── README.md             # This file
├── Dockerfile            # Docker configuration
├── docker-compose.yml    # Docker Compose configuration
├── backups/              # Encrypted backup storage (created automatically)
└── logs/                 # Log files (created automatically)
```

## License

This project is provided as-is for database backup purposes.

## Support

For issues or questions, please check the logs at `logs/backup.log` for detailed error messages.
