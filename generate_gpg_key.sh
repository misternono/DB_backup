#!/bin/bash
# GPG Key Generation Script for Docker Container

# Generate a GPG key non-interactively
gpg --batch --gen-key <<EOF
Key-Type: RSA
Key-Length: 4096
Name-Real: MySQL Backup System
Name-Email: backup@clinicdb.local
Expire-Date: 0
%no-protection
%commit
EOF

echo ""
echo "=========================================="
echo "GPG Key Generated Successfully!"
echo "=========================================="
echo ""

# List the keys
echo "Available GPG Keys:"
gpg --list-keys

echo ""
echo "=========================================="
echo "Key Details:"
echo "=========================================="

# Get the key ID
KEY_ID=$(gpg --list-keys --keyid-format LONG "MySQL Backup System" | grep pub | awk '{print $2}' | cut -d'/' -f2)

echo "Key ID: $KEY_ID"
echo ""
echo "Update your config.yaml with this Key ID:"
echo "  gpg:"
echo "    recipient: $KEY_ID"
echo ""

# Export the public key (for backup/sharing)
echo "Public Key (save this for backup):"
echo "=========================================="
gpg --armor --export "$KEY_ID"

echo ""
echo "=========================================="
echo "IMPORTANT: Save the GPG home directory!"
echo "=========================================="
echo "The GPG keys are stored in: /root/.gnupg"
echo "Make sure to persist this directory using Docker volumes"
