#!/usr/bin/env python3
"""
Decrypt and optionally restore MySQL backups encrypted with GPG.
"""

import os
import sys
import argparse
import subprocess
import gnupg
from pathlib import Path


def decrypt_backup(encrypted_file: str, output_file: str = None, passphrase: str = None) -> bool:
    """
    Decrypt a GPG-encrypted backup file.
    
    Args:
        encrypted_file: Path to the encrypted .gpg file
        output_file: Path for the decrypted output (optional)
        passphrase: GPG key passphrase (optional)
        
    Returns:
        True if decryption successful, False otherwise
    """
    encrypted_path = Path(encrypted_file)
    
    if not encrypted_path.exists():
        print(f"Error: File not found: {encrypted_file}")
        return False
        
    # Generate output filename if not provided
    if output_file is None:
        output_file = str(encrypted_path.with_suffix(''))
        if output_file.endswith('.sql'):
            pass  # Already has .sql extension
        else:
            output_file += '.sql'
            
    try:
        print(f"Decrypting: {encrypted_file}")
        
        gpg = gnupg.GPG()
        
        with open(encrypted_file, 'rb') as f:
            decrypted_data = gpg.decrypt_file(f, passphrase=passphrase)
            
        if not decrypted_data.ok:
            print(f"Decryption failed: {decrypted_data.status}")
            return False
            
        with open(output_file, 'wb') as f:
            f.write(decrypted_data.data)
            
        file_size = os.path.getsize(output_file)
        print(f"Decryption successful: {output_file} ({file_size} bytes)")
        return True
        
    except Exception as e:
        print(f"Error during decryption: {e}")
        return False


def restore_to_mysql(sql_file: str, host: str, port: int, database: str, 
                     user: str, password: str = None) -> bool:
    """
    Restore a SQL dump to MySQL database.
    
    Args:
        sql_file: Path to the SQL dump file
        host: MySQL host
        port: MySQL port
        database: Database name
        user: MySQL user
        password: MySQL password (optional)
        
    Returns:
        True if restoration successful, False otherwise
    """
    if not Path(sql_file).exists():
        print(f"Error: SQL file not found: {sql_file}")
        return False
        
    # Build mysql command
    cmd = [
        'mysql',
        f"--host={host}",
        f"--port={port}",
        f"--user={user}",
    ]
    
    if password:
        cmd.append(f"--password={password}")
        
    cmd.append(database)
    
    try:
        print(f"Restoring backup to database '{database}'...")
        
        with open(sql_file, 'r') as f:
            result = subprocess.run(
                cmd,
                stdin=f,
                stderr=subprocess.PIPE,
                text=True,
                check=True
            )
            
        print(f"Database restoration completed successfully!")
        return True
        
    except subprocess.CalledProcessError as e:
        print(f"Database restoration failed: {e.stderr}")
        return False
    except Exception as e:
        print(f"Error during restoration: {e}")
        return False


def main():
    parser = argparse.ArgumentParser(
        description='Decrypt and restore GPG-encrypted MySQL backups'
    )
    parser.add_argument(
        'encrypted_file',
        help='Path to the encrypted backup file (.gpg)'
    )
    parser.add_argument(
        '-o', '--output',
        help='Output file for decrypted SQL (default: auto-generated)'
    )
    parser.add_argument(
        '-p', '--passphrase',
        help='GPG key passphrase (will prompt if not provided and needed)'
    )
    parser.add_argument(
        '--restore',
        action='store_true',
        help='Restore the backup to MySQL after decryption'
    )
    parser.add_argument(
        '--host',
        default='localhost',
        help='MySQL host (default: localhost)'
    )
    parser.add_argument(
        '--port',
        type=int,
        default=3306,
        help='MySQL port (default: 3306)'
    )
    parser.add_argument(
        '--database',
        help='Database name (required if --restore is used)'
    )
    parser.add_argument(
        '--user',
        help='MySQL user (required if --restore is used)'
    )
    parser.add_argument(
        '--password',
        help='MySQL password'
    )
    
    args = parser.parse_args()
    
    # Decrypt the backup
    success = decrypt_backup(args.encrypted_file, args.output, args.passphrase)
    
    if not success:
        sys.exit(1)
        
    # Restore if requested
    if args.restore:
        if not args.database or not args.user:
            print("Error: --database and --user are required when using --restore")
            sys.exit(1)
            
        sql_file = args.output if args.output else str(Path(args.encrypted_file).with_suffix(''))
        if not sql_file.endswith('.sql'):
            sql_file += '.sql'
            
        success = restore_to_mysql(
            sql_file,
            args.host,
            args.port,
            args.database,
            args.user,
            args.password
        )
        
        if not success:
            sys.exit(1)
            
    print("\nOperation completed successfully!")


if __name__ == '__main__':
    main()
