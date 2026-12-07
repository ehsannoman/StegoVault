# steg_utils.py
from PIL import Image
import zlib
import os

# Helper bit functions remain the same...
def _bytes_to_bits(data: bytes):
    for byte in data:
        for i in range(7, -1, -1):
            yield (byte >> i) & 1

def _bits_to_bytes(bits):
    b = bytearray()
    byte = 0
    count = 0
    for bit in bits:
        byte = (byte << 1) | bit
        count += 1
        if count == 8:
            b.append(byte)
            byte = 0
            count = 0
    return bytes(b)


def capacity_of_image(img: Image.Image):
    w, h = img.size
    return w * h * 3

MAGIC = b'STGV'

def _build_payload_from_text(text: str, compress: bool):
    data = text.encode('utf-8')
    flags = 0
    if compress:
        data = zlib.compress(data)
        flags |= 1
    return MAGIC + bytes([flags]) + len(data).to_bytes(4, 'big') + data

def _build_payload_from_file(filepath: str, compress: bool):
    with open(filepath, 'rb') as f:
        content = f.read()
    filename = os.path.basename(filepath).encode('utf-8')
    flags = 2
    if compress:
        content = zlib.compress(content)
        flags |= 1
    body = len(filename).to_bytes(2, 'big') + filename + content
    return MAGIC + bytes([flags]) + len(body).to_bytes(4, 'big') + body

def _parse_payload(payload: bytes):
    if not payload.startswith(MAGIC):
        raise ValueError('Invalid magic header.')
    
    idx = len(MAGIC)
    flags = payload[idx]
    idx += 1
    compressed = bool(flags & 1)
    is_file = bool(flags & 2)
    body_len = int.from_bytes(payload[idx:idx+4], 'big')
    idx += 4
    body = payload[idx: idx+body_len]

    if is_file:
        fname_len = int.from_bytes(body[:2], 'big')
        fname = body[2:2+fname_len].decode('utf-8')
        content = body[2+fname_len:]
        if compressed:
            content = zlib.decompress(content)
        return {'is_file': True, 'filename': fname, 'content': content}
    else:
        data = body
        if compressed:
            data = zlib.decompress(data)
        return {'is_file': False, 'text': data.decode('utf-8')}

# -------- UPDATED Encoder/Decoder with Offset----------
def encode_bytes_into_image(image_obj: Image.Image, payload_bytes: bytes, pixel_offset: int = 0) -> Image.Image:
    w, h = image_obj.size
    pixels = list(image_obj.getdata())
    
    payload_len_bytes = len(payload_bytes).to_bytes(4, 'big')
    full_payload = payload_len_bytes + payload_bytes
    data_bits = list(_bytes_to_bits(full_payload))
    
    bit_index = 0
    # Iterate from the offset to the end of the pixel list
    for i in range(pixel_offset, len(pixels)):
        if bit_index >= len(data_bits):
            break
        
        r, g, b = pixels[i]
        
        if bit_index < len(data_bits):
            r = (r & 0xFE) | data_bits[bit_index]
            bit_index += 1
        if bit_index < len(data_bits):
            g = (g & 0xFE) | data_bits[bit_index]
            bit_index += 1
        if bit_index < len(data_bits):
            b = (b & 0xFE) | data_bits[bit_index]
            bit_index += 1
            
        pixels[i] = (r, g, b)

    new_img = Image.new('RGB', (w, h))
    new_img.putdata(pixels)
    return new_img

def decode_bytes_from_image(image_obj: Image.Image, pixel_offset: int = 0) -> bytes:
    pixels = list(image_obj.getdata())
    
    extracted_bits = []
    # Extract bits only from the relevant part of the image
    # We need at least 32 bits for the length header
    for i in range(pixel_offset, len(pixels)):
        r, g, b = pixels[i]
        extracted_bits.append(r & 1)
        extracted_bits.append(g & 1)
        extracted_bits.append(b & 1)
        if len(extracted_bits) >= 32:
            break
    
    len_bits = extracted_bits[:32]
    payload_len_bytes = _bits_to_bytes(len_bits)
    payload_len = int.from_bytes(payload_len_bytes, 'big')

    # Now extract the rest of the payload
    required_bits = payload_len * 8
    bits_to_extract = required_bits - (len(extracted_bits) - 32)
    
    # Continue from where we left off
    start_pixel_for_payload = pixel_offset + (len(extracted_bits) // 3)
    
    for i in range(start_pixel_for_payload, len(pixels)):
        if bits_to_extract <= 0: break
        r,g,b = pixels[i]
        extracted_bits.append(r & 1)
        bits_to_extract -= 1
        if bits_to_extract <= 0: break
        extracted_bits.append(g & 1)
        bits_to_extract -= 1
        if bits_to_extract <= 0: break
        extracted_bits.append(b & 1)
        bits_to_extract -= 1

    payload_bits = extracted_bits[32 : 32 + required_bits]
    return _bits_to_bytes(payload_bits)