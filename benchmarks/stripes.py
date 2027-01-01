"""Guest-side checker for the opt-in parallel scan experiment."""
import base64
import concurrent.futures
import ctypes
import os


def checker(area, expected, binary):
    if not expected or len(area) != len(expected) * 4096:
        raise ValueError("bad scan dimensions")
    fd = os.memfd_create("checker")
    with os.fdopen(fd, "wb", buffering=0) as image:
        image.write(base64.b64decode(binary, validate=True))
        scan = ctypes.CDLL(f"/proc/self/fd/{fd}").scan
    scan.argtypes = [ctypes.c_void_p, ctypes.c_char_p, ctypes.c_size_t, ctypes.c_size_t]
    scan.restype = ctypes.c_int
    pool = concurrent.futures.ThreadPoolExecutor(max_workers=3)
    view = (ctypes.c_ubyte * len(area)).from_buffer(area)

    def check(n):
        if n not in (2, 4):
            raise ValueError("unsupported width")
        cuts = [len(expected) * i // n for i in range(n+1)]
        jobs = [pool.submit(scan, view, expected, cuts[i], cuts[i+1]) for i in range(1, n)]
        first = scan(view, expected, 0, cuts[1])
        return all([first, *(job.result() for job in jobs)])
    return check
