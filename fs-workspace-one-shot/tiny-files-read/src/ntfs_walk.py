"""An independent NTFS diagnostic for fresh, private #219 input trees only.

FileFullDirectoryInfo returns file lengths and allocation in directory records.
Do not use this on a Workspace, follow reparse points, or infer GNU du blocks.
"""

from __future__ import annotations

import ctypes as ct
import json
import struct
import sys
from ctypes import wintypes as w
from pathlib import Path

SRC = Path(__file__).resolve().parent
sys.path.insert(0, str(SRC))
from native_host import require_arm, safe_dir
from native_nfs import win

# FILE_FULL_DIR_INFO up to the variable length UTF-16 name at byte 68.
HEADER = struct.Struct("<I36xqqII4x")
DIRECTORY, REPARSE = 0x10, 0x400
FILE_FULL_DIRECTORY_INFO = 14
FILE_STANDARD_INFO = 1
STANDARD = struct.Struct("<qqIBBxx")
NO_MORE_FILES = 18
FIXTURES = {"T3-check": 200, "T3-50k": 50_000, "T3-100k": 100_000}


def entries(block):
    pos = 0
    while True:
        if pos + HEADER.size > len(block):
            raise ValueError("truncated directory entry")
        step, logical, allocated, attributes, length = HEADER.unpack_from(block, pos)
        start = pos + HEADER.size
        end = start + length
        if not length or length % 2 or end > len(block) or min(logical, allocated) < 0:
            raise ValueError("invalid directory entry")
        if step and (step % 8 or step + pos < end or step + pos + HEADER.size > len(block)):
            raise ValueError("invalid next directory entry")
        name = block[start:end].decode("utf-16-le")
        if name not in (".", ".."):
            if attributes & REPARSE:
                raise ValueError("unexpected reparse point")
            yield name, bool(attributes & DIRECTORY), logical, allocated
        if not step:
            return
        pos += step


class DirectoryReader:
    def __init__(self):
        self.open = win(
            "CreateFileW", w.HANDLE, w.LPCWSTR, w.DWORD, w.DWORD, w.LPVOID, w.DWORD, w.DWORD, w.HANDLE
        )
        self.query = win("GetFileInformationByHandleEx", w.BOOL, w.HANDLE, ct.c_int, w.LPVOID, w.DWORD)
        self.close = win("CloseHandle", w.BOOL, w.HANDLE)
        self.buffer = ct.create_string_buffer(65536)
        self.queries = 0
        self.directory_bytes = 0
        self.allocated_kib = 0

    def read(self, folder):
        # FILE_LIST_DIRECTORY | FILE_READ_ATTRIBUTES, OPEN_EXISTING.
        # FILE_FLAG_BACKUP_SEMANTICS | FILE_FLAG_OPEN_REPARSE_POINT.
        handle = self.open(str(folder), 0x81, 7, None, 3, 0x02200000, None)
        if handle == w.HANDLE(-1).value:
            raise ct.WinError(ct.get_last_error())
        try:
            # Entries in a parent can show zero allocation for a nonempty
            # directory. Read it once on the directory handle itself.
            if not self.query(handle, FILE_STANDARD_INFO, self.buffer, STANDARD.size):
                raise ct.WinError(ct.get_last_error())
            size, _, _, deleting, is_dir = STANDARD.unpack_from(self.buffer)
            if size < 0 or deleting or not is_dir:
                raise ValueError("expected a stable directory")
            self.directory_bytes += size
            self.allocated_kib += (size + 1023) // 1024
            while True:
                self.queries += 1
                if not self.query(handle, FILE_FULL_DIRECTORY_INFO, self.buffer, len(self.buffer)):
                    error = ct.get_last_error()
                    if error == NO_MORE_FILES:
                        return
                    raise ct.WinError(error)
                yield from entries(self.buffer)
        finally:
            if not self.close(handle):
                raise ct.WinError(ct.get_last_error())


def walk(folder, count, reader):
    if count <= 0 or count % 100:
        raise ValueError("need complete directories")
    # No path from a listing is used for traversal. Check each level against
    # the public generator's exact layout before opening the next directory.
    pending = {f"d{i}" for i in range(count // 100)}
    directories = 0
    for name, is_dir, _, _ in reader.read(folder):
        if name not in pending or not is_dir:
            raise ValueError("unexpected subdirectory")
        pending.remove(name)
        directories += 1
    if pending:
        raise ValueError("missing subdirectory")
    logical = disk_files = files = file_kib = 0
    for i in range(directories):
        sizes = {f"f{j}": ((i * 100 + j) * 37) % 4097 for j in range(100)}
        for name, is_dir, length, allocated in reader.read(folder / f"d{i}"):
            if is_dir or sizes.pop(name, None) != length:
                raise ValueError("unexpected file or size")
            logical += length
            disk_files += allocated
            file_kib += (allocated + 1023) // 1024
            files += 1
        if sizes:
            raise ValueError("missing file")
    return {
        "paths": 1 + files + directories,
        "files": files,
        "directories_including_root": directories + 1,
        "logical_bytes": logical,
        "file_allocation_bytes": disk_files,
        "directory_allocation_bytes": reader.directory_bytes,
        "per_entry_rounded_kib": file_kib + reader.allocated_kib,
        "directory_queries_including_eof": reader.queries,
    }


if __name__ == "__main__":
    root = Path.cwd()
    if not sys.flags.isolated or not sys.dont_write_bytecode or sys.argv[1:] != ["--fixture-walk"]:
        raise SystemExit("use walk_diagnostic.py")
    if root.name != "input" or root.parent.name not in FIXTURES:
        raise SystemExit("private diagnostic input required")
    safe_dir(root)
    require_arm("ntfs", root)
    print(json.dumps(walk(root, FIXTURES[root.parent.name], DirectoryReader())))
