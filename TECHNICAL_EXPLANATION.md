# Technical Deep Dive: GPG Encryption in Database Backups

## 1. Core Cryptographic Concepts

In this project, we use GPG (GNU Privacy Guard), which is an implementation of the OpenPGP standard (RFC 4880). The system relies on **Hybrid Encryption**, combining the benefits of Symmetric and Asymmetric cryptography.

### Asymmetric Cryptography (Public-Key)
- **Key Pair**: You generated a pair of keys:
  - **Public Key** (`gpg-public-key.asc`): Used for **Encryption**. This acts like a lock. You can distribute this freely. Anyone can use it to lock a file, but they cannot unlock it.
  - **Private Key** (stored in `.gnupg`): Used for **Decryption**. This acts like the key. This MUST be kept secret. Only this key can unlock files encrypted with the corresponding public key.
- **Algorithm**: We used **RSA** (Rivest–Shamir–Adleman) with a 4096-bit key length. This provides extremely high security, resistant to brute-force attacks.

### Symmetric Cryptography
- **Session Key**: A random, one-time key used to encrypt the actual data.
- **Algorithm**: Typically AES-256 (Advanced Encryption Standard).
- **Why Hybrid?**: RSA is mathematically complex and slow for large files (like database dumps). AES is extremely fast. Hybrid encryption uses RSA to encrypt only the small AES session key, and uses AES to encrypt the large data file.

---

## 2. The Encryption Workflow (`backup_manager.py`)

When `backup_manager.py` runs, the following sequence occurs:

1.  **MySQL Dump Generation**:
    - The script executes `mysqldump` to stream the database content.
    - Result: A plain text SQL stream (e.g., `CREATE TABLE... INSERT INTO...`).

2.  **GPG Encryption Process** (function `_encrypt_file`):
    - The script calls the `gnupg` Python library, which interfaces with the `gpg` binary.
    - **Session Key Generation**: GPG generates a random **Symmetric Session Key** (e.g., 256-bit random number).
    - **Data Encryption**: The SQL dump data is encrypted using this Session Key and a symmetric algorithm (e.g., AES-256). This produces the bulk of the encrypted file.
    - **Key Encryption**: The Session Key itself is then encrypted using your **RSA Public Key** (ID `4765D0B24A521842`).
    - **Packet Assembly**: The final output file (`.sql.gpg`) is constructed containing:
        - **Public-Key Encrypted Session Key Packet (PKESK)**: Contains the encrypted Session Key and the ID of the recipient Key (so GPG knows which private key is needed).
        - **Symmetrically Encrypted Data Packet (SEDP)**: Contains the actual encrypted database dump.

3.  **Result**:
    - The output file is binary data.
    - It can strictly ONLY be decrypted by someone entering the Private Key passphrase (if set) or possessing the Private Key file.

---

## 3. The Decryption Workflow (`decrypt_backup.py`)

When you run `decrypt_backup.py`, the reverse process happens:

1.  **Reading Headers**: The wrapper reads the PKESK packet from the file.
2.  **Key Identification**: It identifies Key ID `4765D0B24A521842` as the recipient.
3.  **Private Key Access**: GPG looks in its keyring (`/root/.gnupg`) for the matching Private Key.
4.  **Session Key Recovery**:
    - Using the **RSA Private Key**, GPG decrypts the PKESK to reveal the **Symmetric Session Key**.
    - If the private key is passphrase-protected, GPG prompts for it here.
5.  **Data Decryption**:
    - Now possessing the Session Key, GPG uses the symmetric algorithm (AES-256) to decrypt the massive SEDP packet.
    - The output is the original plain text SQL dump.

---

## 4. Key Management & Trust Model

### Recipient Specification
In `config.yaml`, we specified `recipient: 4765D0B24A521842`. This tells GPG explicitly: "Encrypt this for the entity holding the private key corresponding to this ID."

### Trust (`always_trust: true`)
By default, GPG prevents using a public key for encryption unless you have explicitly verified it (marked it as "Trusted").
- In an automated system, we cannot interactively verify the key.
- The `always_trust=True` flag in the Python script forces GPG to bypass this "Web of Trust" check and assume the key is valid. This is standard practice for automated backup systems where you are encrypting to yourself.

---

## 5. Security Implications for Your Setup

1.  **The "Weakest Link"**: Your security is entirely dependent on the **Private Key**.
    - If you lose `gnupg-backup.tar.gz`, your backups are mathematically unrecoverable. There is no backdoor.
    - If a malicious actor gets `gnupg-backup.tar.gz`, they can decrypt all past and future backups.

2.  **Docker Ephemeral Storage**:
    - By default, Docker containers are ephemeral. The `/root/.gnupg` directory exists only inside the container.
    - If the container is deleted, the keys are gone.
    - This is why the **Persistence Strategy** (Volume Mounting or Backup/Restore) we implemented is critical. Without it, your automation would fail after a container recreate because the keyring would be empty.

3.  **At Rest vs. In Transit**:
    - **At Rest**: Your backups on disk (`.sql.gpg`) are encrypted. If someone steals the hard drive, they just see garbage data.
    - **In Transit**: If you upload these `.sql.gpg` files to cloud storage (S3, Google Drive), they remain secure. The cloud provider cannot read them.

## 6. Diagrammatic Overview

```mermaid
graph TD
    subgraph "Encryption (Backup)"
        SQL[SQL Dump] --> |AES-256| EncData[Encrypted Data]
        Rand[Random Session Key] --> |drives| SQL
        Rand --> |RSA Public Key| EncKey[Encrypted Session Key]
        EncKey --> Final[Final .gpg File]
        EncData --> Final
    end

    subgraph "Decryption (Restore)"
        Final --> |Read Header| EncKey2[Encrypted Session Key]
        EncKey2 --> |RSA Private Key| Rand2[Recovered Session Key]
        Final --> |Read Body| EncData2[Encrypted Data]
        EncData2 --> |drives| SQL2[Recovered SQL Dump]
        Rand2 --> |decrypts| EncData2
    end
```
