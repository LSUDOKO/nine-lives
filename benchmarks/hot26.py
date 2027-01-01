"""Opt-in guest hint for the dense-read workload. No host physical addresses."""
import ctypes
from pathlib import Path
import struct


def publish_pages(area):
    # Only the guest can interpret these guest physical page numbers.
    start = ctypes.addressof(ctypes.c_char.from_buffer(area))
    pages = len(area) // 4096
    with open("/proc/self/pagemap", "rb", buffering=0) as src:
        src.seek((start // 4096) * 8)
        entries = src.read(8 * pages)
    order = bytearray()
    bitmap = bytearray(65536)
    for entry, in struct.iter_unpack("=Q", entries):
        frame = entry & ((1 << 55) - 1)
        if not entry >> 63 or frame >= len(bitmap) or bitmap[frame]:
            raise RuntimeError("guest RAM hint unavailable or outside base memory")
        order.extend(struct.pack("<H", frame))
        bitmap[frame] = 1
    if sum(bitmap) != 32768:
        raise RuntimeError("incomplete page hint")
    Path("/tmp/checked-order").write_text(order.hex())
    Path("/tmp/checked-pages").write_text(bitmap.hex())
