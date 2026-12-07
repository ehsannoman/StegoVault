# detector.py
# Simple steganography detectors: LSB noise fraction and entropy

from PIL import Image
from math import log2

def lsb_noise_score(image_path: str) -> float:
    """
    Calculate fraction of pixels where LSB of RGB channels is 1.
    Returns a float between 0 and 1.
    """
    img = Image.open(image_path)
    if img.mode not in ('RGB', 'RGBA'):
        img = img.convert('RGB')
    pixels = list(img.getdata())
    count_ones = 0
    total_bits = 0
    for pix in pixels:
        channels = pix[:3]  # ignore alpha if exists
        for c in channels:
            count_ones += c & 1
            total_bits += 1
    return count_ones / total_bits if total_bits else 0.0

def entropy(image_path: str) -> float:
    """
    Shannon entropy of image (all RGB channels)
    """
    img = Image.open(image_path)
    if img.mode not in ('RGB', 'RGBA'):
        img = img.convert('RGB')
    pixels = list(img.getdata())
    hist = [0] * 256
    for pix in pixels:
        for c in pix[:3]:
            hist[c] += 1
    total = sum(hist)
    ent = 0.0
    for h in hist:
        if h:
            p = h / total
            ent -= p * log2(p)
    return ent
