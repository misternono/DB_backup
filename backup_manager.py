#!/usr/bin/env python3
"""
MySQL Database Backup Manager with GPG Encryption
Periodically backs up MySQL databases and encrypts them using GPG.
"""

import os
import sys
import subprocess
import logging
import yaml
import schedule
import time
import gnupg
from datetime import datetime
from pathlib import Path
from typing import Dict, Optional


class BackupManager:
    """Manages MySQL database backups with GPG encryption."""
    
    def __init__(self, config_path: str = "config.yaml"):
        """Initialize the backup manager with configuration."""
        self.config = self._load_config(config_path)
        self._setup_logging()
        self.gpg = gnupg.GPG()
        self._validate_configuration()
        
    def _load_config(self, config_path: str) -> Dict:
        """Load configuration from YAML file."""
        try:
            with open(config_path, 'r') as f:
                return yaml.safe_load(f)
        except FileNotFoundError:
            print(f"Error: Configuration file '{config_path}' not found.")
            sys.exit(1)
        except yaml.YAMLError as e:
            print(f"Error parsing configuration file: {e}")
            sys.exit(1)
            
    def _setup_logging(self):
        """Configure logging based on config settings."""
        log_config = self.config.get('logging', {})
        log_level = getattr(logging, log_config.get('level', 'INFO').upper())
        log_file = log_config.get('file', 'backup.log')
        
        # Create logs directory if it doesn't exist
        log_path = Path(log_file)
        log_path.parent.mkdir(parents=True, exist_ok=True)
        
        logging.basicConfig(
            level=log_level,
            format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
            handlers=[
                logging.FileHandler(log_file),
                logging.StreamHandler(sys.stdout)
            ]
        )
        self.logger = logging.getLogger(__name__)
        
    def _validate_configuration(self):
        """Validate required configuration parameters."""
        required_keys = ['database', 'backup', 'gpg']
        for key in required_keys:
            if key not in self.config:
                self.logger.error(f"Missing required configuration section: {key}")
                sys.exit(1)
                
        # Validate GPG key exists
        gpg_recipient = self.config['gpg'].get('recipient')
        if not gpg_recipient:
            self.logger.error("GPG recipient key ID not specified in configuration")
            sys.exit(1)
            
        # Check if GPG key exists
        keys = self.gpg.list_keys()
        key_ids = [key['keyid'] for key in keys] + [key['fingerprint'] for key in keys]
        if gpg_recipient not in key_ids:
            self.logger.warning(f"GPG key '{gpg_recipient}' not found in keyring. Encryption may fail.")
            
    def _get_backup_filename(self, encrypted: bool = False) -> str:
        """Generate timestamped backup filename."""
        db_name = self.config['database']['name']
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        extension = '.sql.gpg' if encrypted else '.sql'
        return f"{db_name}_backup_{timestamp}{extension}"
        
    def _create_mysql_dump(self, output_file: str) -> bool:
        """Create MySQL database dump using mysqldump."""
        db_config = self.config['database']
        
        # Build mysqldump command
        cmd = [
            'mysqldump',
            f"--host={db_config.get('host', 'host.docker.internal')}",
            f"--port={db_config.get('port', 3306)}",
            f"--user={db_config.get('user', 'root')}",
        ]
        
        # Add password if provided
        if 'password' in db_config and db_config['password']:
            cmd.append(f"--password={db_config.get('password', 'your_password')}")
            
        # Add additional options
        cmd.extend([
            '--single-transaction',
            '--quick',
            '--lock-tables=false',
            '--skip-ssl',
            db_config['name']
        ])
        
        try:
            self.logger.info(f"Creating MySQL dump for database '{db_config['name']}'...")
            
            # Execute mysqldump and write to file
            with open(output_file, 'w') as f:
                # Hide password from logs
                safe_cmd = [c if not c.startswith('--password=') else '--password=***' for c in cmd]
                self.logger.debug(f"Executing: {' '.join(safe_cmd)}")
                
                result = subprocess.run(
                    cmd,
                    stdout=f,
                    stderr=subprocess.PIPE,
                    text=True,
                    check=True
                )
                
            file_size = os.path.getsize(output_file)
            self.logger.info(f"MySQL dump created successfully: {output_file} ({file_size} bytes)")
            return True
            
        except subprocess.CalledProcessError as e:
            self.logger.error(f"MySQL dump failed: {e.stderr}")
            if os.path.exists(output_file):
                os.remove(output_file)
            return False
        except Exception as e:
            self.logger.error(f"Unexpected error during MySQL dump: {e}")
            if os.path.exists(output_file):
                os.remove(output_file)
            return False
            
    def _encrypt_file(self, input_file: str, output_file: str) -> bool:
        """Encrypt file using GPG."""
        try:
            self.logger.info(f"Encrypting backup file with GPG...")
            
            with open(input_file, 'rb') as f:
                encrypted_data = self.gpg.encrypt_file(
                    f,
                    recipients=[self.config['gpg']['recipient']],
                    always_trust=self.config['gpg'].get('always_trust', True),
                    armor=False
                )
                
            if not encrypted_data.ok:
                self.logger.error(f"GPG encryption failed: {encrypted_data.status}")
                return False
                
            with open(output_file, 'wb') as f:
                f.write(encrypted_data.data)
                
            file_size = os.path.getsize(output_file)
            self.logger.info(f"Backup encrypted successfully: {output_file} ({file_size} bytes)")
            return True
            
        except Exception as e:
            self.logger.error(f"Encryption error: {e}")
            return False
            
    def _cleanup_old_backups(self):
        """Remove old backups based on retention policy."""
        backup_dir = Path(self.config['backup']['directory'])
        retention_count = self.config['backup'].get('retention_count', 7)
        
        if not backup_dir.exists():
            return
            
        # Get all encrypted backup files
        backup_files = sorted(
            backup_dir.glob('*.sql.gpg'),
            key=lambda p: p.stat().st_mtime,
            reverse=True
        )
        
        # Remove old backups
        if len(backup_files) > retention_count:
            for old_backup in backup_files[retention_count:]:
                try:
                    old_backup.unlink()
                    self.logger.info(f"Removed old backup: {old_backup.name}")
                except Exception as e:
                    self.logger.error(f"Failed to remove old backup {old_backup.name}: {e}")
                    
    def perform_backup(self):
        """Perform a complete backup operation."""
        self.logger.info("=" * 60)
        self.logger.info("Starting backup operation...")
        
        # Create backup directory if it doesn't exist
        backup_dir = Path(self.config['backup']['directory'])
        backup_dir.mkdir(parents=True, exist_ok=True)
        
        # Generate filenames
        sql_filename = self._get_backup_filename(encrypted=False)
        encrypted_filename = self._get_backup_filename(encrypted=True)
        
        sql_path = backup_dir / sql_filename
        encrypted_path = backup_dir / encrypted_filename
        
        try:
            # Step 1: Create MySQL dump
            if not self._create_mysql_dump(str(sql_path)):
                self.logger.error("Backup failed: MySQL dump creation failed")
                return False
                
            # Step 2: Encrypt the dump
            if not self._encrypt_file(str(sql_path), str(encrypted_path)):
                self.logger.error("Backup failed: Encryption failed")
                return False
                
            # Step 3: Remove unencrypted dump
            try:
                sql_path.unlink()
                self.logger.debug(f"Removed unencrypted dump: {sql_filename}")
            except Exception as e:
                self.logger.warning(f"Failed to remove unencrypted dump: {e}")
                
            # Step 4: Cleanup old backups
            self._cleanup_old_backups()
            
            self.logger.info("Backup operation completed successfully!")
            self.logger.info("=" * 60)
            return True
            
        except Exception as e:
            self.logger.error(f"Backup operation failed: {e}")
            # Cleanup on failure
            for path in [sql_path, encrypted_path]:
                if path.exists():
                    try:
                        path.unlink()
                    except:
                        pass
            return False
            
    def run_scheduler(self):
        """Run the backup scheduler."""
        interval = self.config['backup'].get('interval_hours', 24)
        
        self.logger.info(f"Backup scheduler started. Interval: {interval} hours")
        self.logger.info("Press Ctrl+C to stop")
        
        # Schedule the backup
        schedule.every(interval).hours.do(self.perform_backup)
        
        # Run first backup immediately
        self.perform_backup()
        
        # Keep running
        try:
            while True:
                schedule.run_pending()
                time.sleep(60)  # Check every minute
        except KeyboardInterrupt:
            self.logger.info("Backup scheduler stopped by user")
            

def main():
    """Main entry point."""
    import argparse
    
    parser = argparse.ArgumentParser(
        description='MySQL Database Backup Manager with GPG Encryption'
    )
    parser.add_argument(
        '--config',
        default='config.yaml',
        help='Path to configuration file (default: config.yaml)'
    )
    parser.add_argument(
        '--once',
        action='store_true',
        help='Run backup once and exit (don\'t start scheduler)'
    )
    
    args = parser.parse_args()
    
    # Create backup manager
    manager = BackupManager(args.config)
    
    if args.once:
        # Run single backup
        success = manager.perform_backup()
        sys.exit(0 if success else 1)
    else:
        # Run scheduler
        manager.run_scheduler()


if __name__ == '__main__':
    main()
