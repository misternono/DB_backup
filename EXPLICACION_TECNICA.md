# Explicación Técnica: Cifrado GPG en Copias de Seguridad

## 1. Conceptos Criptográficos Fundamentales

En este proyecto utilizamos GPG (GNU Privacy Guard), que es una implementación del estándar OpenPGP (RFC 4880). El sistema se basa en el **Cifrado Híbrido**, combinando los beneficios de la criptografía Simétrica y Asimétrica.

### Criptografía Asimétrica (Clave Pública)
- **Par de Claves**: Generaste un par de claves:
  - **Clave Pública** (`gpg-public-key.asc`): Se usa para **Cifrar**. Actúa como un candado abierto. Puedes distribuirla libremente. Cualquiera puede usarla para "cerrar" (cifrar) un archivo, pero nadie puede usarla para abrirlo.
  - **Clave Privada** (almacenada en `.gnupg`): Se usa para **Descifrar**. Actúa como la llave del candado. Esta clave DEBE mantenerse en secreto. Solo esta clave puede abrir los archivos cifrados con su clave pública correspondiente.
- **Algoritmo**: Utilizamos **RSA** con una longitud de 4096 bits. Esto proporciona una seguridad extremadamente alta, resistente a ataques de fuerza bruta.

### Criptografía Simétrica
- **Clave de Sesión**: Una clave aleatoria de un solo uso utilizada para cifrar los datos reales.
- **Algoritmo**: Típicamente AES-256 (Advanced Encryption Standard).
- **¿Por qué Híbrido?**: RSA es matemáticamente complejo y muy lento para archivos grandes (como volcados de base de datos). AES es extremadamente rápido. El cifrado híbrido usa RSA para cifrar solo la pequeña clave de sesión AES, y usa AES para cifrar el archivo de datos grande.

---

## 2. El Flujo de Cifrado (`backup_manager.py`)

Cuando se ejecuta `backup_manager.py`, ocurre la siguiente secuencia:

1.  **Generación del Volcado MySQL**:
    - El script ejecuta `mysqldump` para obtener el contenido de la base de datos.
    - Resultado: Un flujo de texto SQL plano (ej: `CREATE TABLE... INSERT INTO...`).

2.  **Proceso de Cifrado GPG** (función `_encrypt_file`):
    - El script llama a la librería Python `gnupg`, que interactúa con el binario `gpg`.
    - **Generación de Clave de Sesión**: GPG genera una **Clave de Sesión Simétrica** aleatoria (ej: un número aleatorio de 256 bits).
    - **Cifrado de Datos**: El volcado SQL se cifra usando esta Clave de Sesión y un algoritmo simétrico (AES-256). Esto produce la mayor parte del archivo cifrado.
    - **Cifrado de la Clave**: La Clave de Sesión se cifra usando tu **Clave Pública RSA** (ID `4765D0B24A521842`).
    - **Ensamblaje del Paquete**: Se construye el archivo final (`.sql.gpg`) que contiene:
        - **Paquete de Clave de Sesión Cifrada con Clave Pública (PKESK)**: Contiene la Clave de Sesión cifrada y el ID de la clave receptora (para que GPG sepa qué clave privada se necesita).
        - **Paquete de Datos Cifrados Simétricamente (SEDP)**: Contiene el volcado de la base de datos cifrado.

3.  **Resultado**:
    - El archivo de salida son datos binarios.
    - Estrictamente SOLO puede ser descifrado por alguien que posea la Clave Privada (y su contraseña, si se estableció).

---

## 3. El Flujo de Descifrado (`decrypt_backup.py`)

Cuando ejecutas `decrypt_backup.py`, ocurre el proceso inverso:

1.  **Lectura de Cabeceras**: El script lee el paquete PKESK del archivo.
2.  **Identificación de Clave**: Identifica el ID de Clave `4765D0B24A521842` como el destinatario.
3.  **Acceso a Clave Privada**: GPG busca en su anillo de claves (`/root/.gnupg`) la Clave Privada coincidente.
4.  **Recuperación de Clave de Sesión**:
    - Usando la **Clave Privada RSA**, GPG descifra el PKESK para revelar la **Clave de Sesión Simétrica**.
    - Si la clave privada tiene contraseña, GPG la solicitará en este momento.
5.  **Descifrado de Datos**:
    - Ahora poseyendo la Clave de Sesión, GPG usa el algoritmo simétrico (AES-256) para descifrar el paquete masivo SEDP.
    - El resultado es el volcado SQL original en texto plano.

---

## 4. Gestión de Claves y Modelo de Confianza

### Especificación del Destinatario
En `config.yaml`, especificamos `recipient: 4765D0B24A521842`. Esto le dice a GPG explícitamente: "Cifra esto para la entidad que posee la clave privada correspondiente a este ID".

### Confianza (`always_trust: true`)
Por defecto, GPG evita usar una clave pública para cifrado a menos que la hayas verificado explícitamente (marcado como "De Confianza").
- En un sistema automatizado, no podemos verificar la clave interactivamente.
- La opción `always_trust=True` en el script de Python fuerza a GPG a saltarse esta comprobación de "Red de Confianza" y asumir que la clave es válida. Esto es práctica estándar para sistemas de respaldo automatizados donde te estás cifrando a ti mismo.

---

## 5. Implicaciones de Seguridad para tu Configuración

1.  **El "Eslabón Más Débil"**: Tu seguridad depende totalmente de la **Clave Privada**.
    - Si pierdes `gnupg-backup.tar.gz`, tus copias de seguridad son matemáticamente irrecuperables. No existe puerta trasera.
    - Si un actor malicioso obtiene `gnupg-backup.tar.gz`, puede descifrar todas las copias pasadas y futuras.

2.  **Almacenamiento Efímero de Docker**:
    - Por defecto, los contenedores Docker son efímeros. El directorio `/root/.gnupg` existe solo dentro del contenedor.
    - Si se elimina el contenedor, las claves desaparecen.
    - Por esto es crítica la **Estrategia de Persistencia** (Montaje de Volúmenes o Copia de Seguridad/Restauración) que implementamos. Sin ella, tu automatización fallaría después de recrear el contenedor porque el anillo de claves estaría vacío.

3.  **En Reposo vs. En Tránsito**:
    - **En Reposo**: Tus copias en disco (`.sql.gpg`) están cifradas. Si alguien roba el disco duro, solo verá datos basura.
    - **En Tránsito**: Si subes estos archivos `.sql.gpg` a la nube (S3, Google Drive), permanecen seguros. El proveedor de la nube no puede leerlos.

## 6. Resumen Gráfico

```mermaid
graph TD
    subgraph "Cifrado (Respaldo)"
        SQL[Volcado SQL] --> |AES-256| EncData[Datos Cifrados]
        Rand[Clave de Sesión Aleatoria] --> |maneja| SQL
        Rand --> |Clave Pública RSA| EncKey[Clave de Sesión Cifrada]
        EncKey --> Final[Archivo Final .gpg]
        EncData --> Final
    end

    subgraph "Descifrado (Restauración)"
        Final --> |Leer Cabecera| EncKey2[Clave de Sesión Cifrada]
        EncKey2 --> |Clave Privada RSA| Rand2[Clave de Sesión Recuperada]
        Final --> |Leer Cuerpo| EncData2[Datos Cifrados]
        EncData2 --> |maneja| SQL2[Volcado SQL Recuperado]
        Rand2 --> |descifra| EncData2
    end
```
