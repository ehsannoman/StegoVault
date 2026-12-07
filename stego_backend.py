# stego_backend.py
import hashlib
import os
from PIL import Image
from steg_utils import (encode_bytes_into_image, decode_bytes_from_image,
                      _build_payload_from_text, _build_payload_from_file,
                      _parse_payload, capacity_of_image)
from crypto_utils import encrypt_bytes, decrypt_bytes
from detector import lsb_noise_score, entropy

def _prepare_payload(mode, text, file_path, compress, password):
    if mode == 'Text':
        if not text:
            raise ValueError(f"No text provided for {'decoy' if 'decoy' in mode else 'real'} message.")
        payload = _build_payload_from_text(text, compress)
    else: # File mode
        if not file_path or not os.path.exists(file_path):
            raise ValueError(f"File not found for {'decoy' if 'decoy' in mode else 'real'} message.")
        payload = _build_payload_from_file(file_path, compress)
    
    return encrypt_bytes(payload, password)


def encode_plausible_deniability(
    input_image, output_image, compress,
    decoy_mode, decoy_text, decoy_file, decoy_pass,
    real_mode, real_text, real_file, real_pass
):
    """Encodes two payloads (decoy and real) into the image."""
    if not decoy_pass or not real_pass:
        raise ValueError("Both decoy and real passwords are required for Plausible Deniability mode.")

    decoy_payload = _prepare_payload(decoy_mode, decoy_text, decoy_file, compress, decoy_pass)
    real_payload = _prepare_payload(real_mode, real_text, real_file, compress, real_pass)

    img = Image.open(input_image).convert('RGB')
    total_capacity_bits = capacity_of_image(img)
    
    # Split capacity. 70% for real message (more important), 30% for decoy.
    real_capacity_bits = int(total_capacity_bits * 0.7)
    decoy_capacity_bits = total_capacity_bits - real_capacity_bits
    
    # Each payload needs 32 bits for its length header
    if (len(decoy_payload) * 8) + 32 > decoy_capacity_bits:
        raise ValueError(f"Decoy data is too large for its allocated space.")
    if (len(real_payload) * 8) + 32 > real_capacity_bits:
        raise ValueError("Real secret data is too large for its allocated space.")

    # Start encoding decoy from the beginning
    img = encode_bytes_into_image(img, decoy_payload, pixel_offset=0)
    
    # Start encoding real message from where decoy capacity ends
    # The offset is in color channels (bits/3)
    real_start_offset = decoy_capacity_bits // 3
    img = encode_bytes_into_image(img, real_payload, pixel_offset=real_start_offset)
    
    img.save(output_image, format='PNG')
    
    with open(output_image, 'rb') as f:
        sha = hashlib.sha256(f.read()).hexdigest()
        
    return {"output_path": output_image, "sha256": sha}

def decode_image(path, password, expected_hash=None):
    """
    Decodes an image, automatically checking for real and decoy payloads.
    """
    if not password:
        raise ValueError("Password is required for decoding.")

    with open(path, 'rb') as f:
        current_hash = hashlib.sha256(f.read()).hexdigest()

    img = Image.open(path).convert('RGB')
    total_capacity_bits = capacity_of_image(img)
    real_capacity_bits = int(total_capacity_bits * 0.7)
    real_start_offset = (total_capacity_bits - real_capacity_bits) // 3
    
    # --- Attempt 1: Try to find the REAL message first ---
    try:
        raw_payload = decode_bytes_from_image(img, pixel_offset=real_start_offset)
        decrypted_payload = decrypt_bytes(raw_payload, password)
        parsed_data = _parse_payload(decrypted_payload)
        payload_type = "Real Secret"
    except Exception:
        # --- Attempt 2: If real fails, try to find the DECOY message ---
        try:
            raw_payload = decode_bytes_from_image(img, pixel_offset=0)
            decrypted_payload = decrypt_bytes(raw_payload, password)
            parsed_data = _parse_payload(decrypted_payload)
            payload_type = "Decoy"
        except Exception:
            raise Exception("Decoding failed. Incorrect password or corrupted data.")
    
    integrity_ok = None
    if expected_hash:
        integrity_ok = (current_hash == expected_hash)

    return {
        "parsed_data": parsed_data,
        "sha256": current_hash,
        "integrity_ok": integrity_ok,
        "payload_type": payload_type
    }

def get_image_info(path):
    img = Image.open(path)
    capacity = capacity_of_image(img)
    lsb_score = lsb_noise_score(path)
    entropy_val = entropy(path)
    return {"capacity_bits": capacity, "lsb_score": lsb_score, "entropy": entropy_val}