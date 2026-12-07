# 🔐 StegoVault

**A GUI-based image steganography application with encrypted dual-payload support and plausible deniability.**

StegoVault hides text messages or files inside an image using Least Significant Bit (LSB) steganography. In plausible-deniability mode, it embeds two independently encrypted payloads: a decoy payload intended for disclosure and a real secret payload intended to remain hidden. Different passwords are used to access the two payloads.

> **Project status:** Academic proof of concept. StegoVault demonstrates encrypted payload embedding and extraction; it is not a guarantee of undetectability or coercion resistance, and should not be treated as a production-grade secure communication system.

---

## ✨ Features

- **Image-based steganography:** Embeds data in the RGB least significant bits of a cover image.
- **Dual-payload mode:** Stores a decoy payload and a real payload in separate regions of the same image.
- **Plausible-deniability workflow:** A decoy password can reveal the decoy payload, while the real password can reveal the real payload.
- **Text and file support:** Payloads can be either text messages or files.
- **Password-based encryption:** Derives encryption keys using PBKDF2-HMAC-SHA256 and encrypts payloads with Fernet.
- **Optional compression:** Uses Zlib compression before encryption to reduce payload size.
- **Integrity verification:** Generates a SHA-256 hash file for the encoded image and can compare it during decoding.
- **Basic image analysis:** Displays an LSB noise fraction and image-channel entropy as awareness metrics.
- **Desktop GUI:** Provides image selection, payload controls, password fields, encoding, and decoding through PyQt5.

## 🧰 Tech Stack

| Technology | Purpose |
|---|---|
| Python 3.10+ | Core application language |
| PyQt5 | Desktop graphical user interface |
| Pillow (PIL) | Image loading, processing, and saving |
| NumPy | Listed in the project description; not directly imported by the current source files |
| cryptography | PBKDF2 key derivation and Fernet encryption/decryption |
| hashlib | SHA-256 image integrity hash |
| zlib | Optional payload compression |

The supplied `requirements.txt` also lists `qrcode`, although the current application source does not import it.

---

## 🏗️ System Architecture

The application is organized into a GUI layer, backend orchestration, and utility modules for steganography, cryptography, and image analysis.

```mermaid
flowchart TD
    A[User] --> B[PyQt5 GUI - gui_app.py]
    B --> C{Operation}

    C -->|Encode| D[Select Cover Image and Payloads]
    D --> E[Payload Preparation - stego_backend.py]
    E --> F[Serialization and Optional Zlib Compression]
    F --> G[Encryption - crypto_utils.py]
    G --> H[PBKDF2-HMAC-SHA256 Key Derivation]
    H --> I[Fernet Encryption]
    I --> J[LSB Embedding - steg_utils.py]
    J --> K[Decoy Payload: first 30% region]
    J --> L[Real Payload: remaining 70% region]
    K --> M[Output PNG Image]
    L --> M
    M --> N[SHA-256 Hash Generation]
    N --> O[.sha256 Sidecar File]

    C -->|Decode| P[Select Encoded PNG and Enter Password]
    P --> Q[Optional SHA-256 Integrity Check]
    Q --> R[Extract Real Region First]
    R --> S{Decryption and Parsing Successful?}
    S -->|Yes| T[Return Real Payload]
    S -->|No| U[Extract Decoy Region]
    U --> V{Decryption and Parsing Successful?}
    V -->|Yes| W[Return Decoy Payload]
    V -->|No| X[Decoding Error]

    T --> Y[Display Text or Save Extracted File]
    W --> Y

    B --> Z[Image Analysis - detector.py]
    Z --> Z1[LSB Noise Fraction]
    Z --> Z2[Combined RGB Histogram Entropy]
```

### Module Responsibilities

| File | Responsibility |
|---|---|
| `gui_app.py` | Builds the PyQt5 interface and handles user interactions for loading images, selecting payloads, encoding, and decoding. |
| `stego_backend.py` | Coordinates payload preparation, encryption, embedding, extraction, decryption, and SHA-256 verification. |
| `steg_utils.py` | Serializes text/file payloads, optionally compresses them, and performs RGB LSB embedding and extraction. |
| `crypto_utils.py` | Derives password-based keys with PBKDF2-HMAC-SHA256 and encrypts/decrypts data using Fernet. |
| `detector.py` | Calculates the LSB noise fraction and RGB-channel entropy. |
| `requirements.txt` | Lists the Python package dependencies. |

---

## ⚙️ How It Works

### 1. Payload preparation

The user selects a cover image and chooses a payload type for each message:

- **Text:** The message is encoded as UTF-8.
- **File:** The file content is read as bytes, and its original filename is stored with the content.

A small payload header is added. It contains the `STGV` magic marker, flags describing the payload type and compression state, and the payload length. If compression is enabled, Zlib compresses the content before encryption.

### 2. Encryption

Each payload is encrypted independently using its own password:

1. A random 16-byte salt is generated.
2. PBKDF2-HMAC-SHA256 derives a 32-byte key using 390,000 iterations.
3. The derived key is URL-safe Base64 encoded for Fernet.
4. Fernet encrypts the serialized payload.
5. The salt is prepended to the encrypted token so the same key can be derived during decryption.

Fernet uses authenticated encryption (AES-128-CBC with HMAC-SHA256). A wrong password or modified encrypted token will fail decryption/authentication.

### 3. Dual-payload LSB embedding

StegoVault converts the cover image to RGB and uses the least significant bit of each red, green, and blue channel to store payload bits.

In plausible-deniability mode, the available RGB-channel bit capacity is divided as follows:

- **30% — Decoy region:** The decoy payload is embedded from the beginning of the image.
- **70% — Real region:** The real payload is embedded from the offset after the decoy region.

A 32-bit length header is stored before each encrypted payload so the decoder knows how many bits to extract. The resulting image is saved as PNG to avoid lossy re-encoding of the embedded bits.

### 4. Decoding

When the user selects an encoded PNG and enters a password, the backend:

1. Attempts to extract and decrypt the real-payload region first.
2. If that attempt fails, attempts to extract and decrypt the decoy region.
3. Parses the recovered payload header.
4. Displays recovered text or asks the user where to save a recovered file.

The password determines which encrypted payload can be successfully authenticated and opened. In the GUI's non-plausible-deniability mode, the entered payload is passed through the decoy slot and a dummy payload is placed in the real slot. The current `gui_app.py` also references `hashlib` in this non-plausible-deniability encoding branch without importing it; add `import hashlib` near the other imports if you want that mode to run.

### 5. SHA-256 integrity verification

After encoding, the application calculates the SHA-256 hash of the output PNG and writes it to a companion `.sha256` file. During decoding, the user can optionally provide this file. The application calculates the image hash again and compares the two values.

The hash file must be kept separately and trusted. A hash comparison only establishes that the image matches the supplied hash; it does not establish authenticity if an attacker can replace both the image and its hash file.

### 6. Basic steganalysis metrics

The detector module provides two simple measurements:

- **LSB noise score:** The fraction of RGB channel values whose least significant bit is `1`.
- **Entropy:** Shannon entropy calculated from one combined histogram of all RGB channel values (not a separate entropy value for each channel).

These are informational metrics only. The entropy value is calculated from a combined RGB histogram. The metrics are not a trained steganalysis detector and cannot reliably determine whether an image contains hidden data.

---

## 🖥️ User Interface

The desktop interface provides:

- Cover-image loading and output PNG path selection.
- A toggle for plausible-deniability mode.
- Separate decoy and real payload sections in dual-payload mode.
- Text/file selection for each payload.
- Separate password fields for decoy and real payloads.
- An optional payload-compression setting.
- Encode and Decode actions.
- Image capacity, LSB noise, and entropy information.
- Optional SHA-256 verification during decoding.

> **Screenshots:** Add your actual application screenshots to a folder such as `docs/images/` and reference them below.
>
> ```md
> ![StegoVault application interface](docs/images/stegovault-interface.png)
> ```

---

## 🚀 Installation and Setup

### Prerequisites

- Python 3.10 or later
- Git (optional, for cloning the repository)

### 1. Clone the repository

```bash
git clone https://github.com/YOUR-USERNAME/StegoVault.git
cd StegoVault
```

Replace `YOUR-USERNAME` and the repository name with your actual GitHub details.

### 2. Create a virtual environment

**Windows (PowerShell / CMD):**

```bash
python -m venv venv
venv\Scripts\activate
```

**Linux / macOS:**

```bash
python3 -m venv venv
source venv/bin/activate
```

### 3. Install dependencies

```bash
python -m pip install --upgrade pip
pip install -r requirements.txt
```

### 4. Run the application

```bash
python gui_app.py
```

---

## 📖 Usage Guide

### Encoding a payload

1. Launch StegoVault.
2. Click **Load Cover Image** and select an image.
3. Click **Set Output Path** and choose where to save the output PNG.
4. Enable **Plausible Deniability Mode** to configure two payloads.
5. Choose **Text** or **File** for the decoy payload and enter/select its content.
6. Set the decoy password.
7. Choose **Text** or **File** for the real secret payload and enter/select its content.
8. Set a different, strong real password.
9. Leave **Compress Payloads** enabled if compression is desired.
10. Click **Encode**.
11. Keep both the generated PNG and its `.sha256` file. Store passwords securely and separately.

### Decoding a payload

1. Click **Decode**.
2. Select the encoded PNG image.
3. Enter the password for the payload you want to access.
4. Optionally provide the matching `.sha256` file when prompted.
5. If the payload is text, it appears in the result dialog. If it is a file, choose a destination to save it.

---

## 📁 Project Structure

```text
StegoVault/
├── gui_app.py          # PyQt5 desktop interface
├── stego_backend.py    # Main encoding/decoding workflow
├── steg_utils.py       # Payload serialization and LSB operations
├── crypto_utils.py     # PBKDF2 key derivation and Fernet encryption
├── detector.py         # LSB noise and entropy metrics
├── requirements.txt    # Python dependencies
├── README.md
└── docs/
    └── images/         # Add application screenshots here
```

Do not upload your local `venv/` or `__pycache__/` directories to GitHub. They are environment-specific and unnecessarily increase repository size.

---

## 🔒 Security Considerations and Limitations

- The current implementation uses a fixed 30% / 70% capacity split. This is simple but may waste space when one payload is much larger than the other.
- The embedding process writes sequentially through RGB LSBs. It does not currently use randomized pixel positions or a keyed embedding sequence.
- Basic LSB noise and entropy values are not sufficient to prove that an image is undetectable.
- Image transformations such as resizing, recompression, or conversion to a lossy format can destroy embedded data. Use the generated PNG without modifying it.
- Plausible deniability is a design goal, not a cryptographic guarantee. A fixed payload layout and forensic analysis may reveal signs of embedding.
- SHA-256 verification depends on having a trusted, unchanged hash file.
- The current implementation is a proof of concept and has not been presented as independently audited or production-hardened software.

## 🔮 Future Improvements

- Randomized or password-derived embedding positions.
- Adaptive payload allocation instead of a fixed capacity split.
- Frequency-domain embedding approaches such as JPEG/DCT.
- More advanced and statistically validated steganalysis evaluation.
- Improved validation, automated tests, and clearer capacity estimation before encoding.
- Stronger operational-security guidance for handling passwords, cover images, and hash files.

---

## 🎓 Project Purpose

StegoVault was developed as a practical demonstration of how graphical interfaces, cryptographic protection, image steganography, and basic integrity checks can be combined in one desktop application. It explores the concept of plausible deniability by allowing two separately encrypted payloads to be embedded in a single cover image.

---

## 📄 License

No license has been specified yet. Add a license (for example, MIT) only if you intend to make the project available under those terms.
