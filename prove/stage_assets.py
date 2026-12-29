"""Copy live 0.1.23 asset images ahead of a 0.1.25 handoff on the same host."""
import hashlib
import os
from pathlib import Path
import re
import stat
import tempfile
import time

OLD = Path("/run/virtax/assets/seen")
NEW = Path("/var/lib/virtax/vmm-assets/seen")
IMAGE = re.compile(r"[0-9a-f]{64}\.assets")


def mapped(pid):
    for line in Path(f"/proc/{pid}/maps").read_text(errors="replace").splitlines():
        fields = line.split(maxsplit=5)
        if len(fields) == 6:
            path = Path(fields[-1])
            if path.parent == OLD and IMAGE.fullmatch(path.name):
                yield path


def check_existing(target):
    with os.fdopen(os.open(target, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK), "rb") as file:
        if (not stat.S_ISREG(os.fstat(file.fileno()).st_mode)
                or hashlib.file_digest(file, "sha256").hexdigest() != target.stem):
            raise ValueError("existing image differs from its name")
    return False


def stage(source, directory):
    """Publish a complete, read-only image without replacing an existing one."""
    if not IMAGE.fullmatch(source.name):
        raise ValueError("expected a content-addressed image")
    directory.mkdir(parents=True, exist_ok=True)
    target = directory / source.name
    if target.exists() or target.is_symlink():
        return check_existing(target)
    with os.fdopen(os.open(source, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK), "rb") as src:
        info = os.fstat(src.fileno())
        if not stat.S_ISREG(info.st_mode) or info.st_size == 0:
            raise ValueError("invalid asset image")
        with tempfile.NamedTemporaryFile(dir=directory) as out:
            digest = hashlib.sha256()
            while chunk := src.read(1 << 20):
                digest.update(chunk)
                out.write(chunk)
            if digest.hexdigest() != source.stem:
                raise ValueError("source image differs from its name")
            out.flush()
            os.fchmod(out.fileno(), 0o444)
            os.fsync(out.fileno())
            try:
                os.link(out.name, target)
            except FileExistsError:
                return check_existing(target)
    return True


def prepare(monitors):
    start = time.monotonic_ns()
    files = {path for pid in monitors for path in mapped(pid)}
    if not files:
        raise RuntimeError("no mapped legacy asset images")
    copied = sum(stage(path, NEW) for path in files)
    return dict(images=len(files), copied=copied, elapsed_ns=time.monotonic_ns() - start)


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("monitor", type=int, nargs="+")
    print(prepare(parser.parse_args().monitor))
