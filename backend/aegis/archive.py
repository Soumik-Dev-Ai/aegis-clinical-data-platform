"""Read a strict archive only inside an isolated inspection task."""
from pathlib import Path
import re
import stat
import zipfile
import zlib

from .contracts import FILES, IntakeError, Limits

FOLDER = re.compile(r"[A-Za-z0-9_-]{1,80}")


def unpack(source: Path, destination: Path, limits: Limits = Limits()) -> None:
    if source.stat().st_size > limits.total:
        raise IntakeError("transfer_size")
    try:
        with zipfile.ZipFile(source) as archive:
            entries = archive.infolist()
            if len(entries) not in (4, 5):
                raise IntakeError("archive_layout")
            members = {}
            parents = set()
            directory = None
            for member in entries:
                parts = member.orig_filename.split("/")
                kind = stat.S_IFMT(member.external_attr >> 16)
                if member.flag_bits & 1 or member.compress_type not in (
                    zipfile.ZIP_DEFLATED, zipfile.ZIP_STORED
                ):
                    raise IntakeError("archive_format")
                if member.is_dir():
                    if (len(parts) != 2 or not FOLDER.fullmatch(parts[0]) or
                            directory is not None or kind not in (0, stat.S_IFDIR)):
                        raise IntakeError("archive_layout")
                    directory = parts[0]
                    continue
                name = parts[-1].lower()
                parent = "/".join(parts[:-1])
                if (len(parts) > 2 or (len(parts) == 2 and not FOLDER.fullmatch(parent)) or name not in FILES or
                        name in members or kind not in (0, stat.S_IFREG)):
                    raise IntakeError("archive_layout")
                parents.add(parent)
                members[name] = member
            if set(members) != set(FILES) or len(parents) != 1 or (
                directory is not None and parents != {directory}
            ):
                raise IntakeError("archive_layout")
            expanded = sum(item.file_size for item in members.values())
            compressed = sum(item.compress_size for item in members.values())
            if expanded > limits.total or expanded > limits.ratio * compressed:
                raise IntakeError("archive_expansion")
            total = 0
            for role, item in members.items():
                maximum = min(limits.member, limits.ratio * item.compress_size)
                if item.file_size > maximum:
                    raise IntakeError("archive_expansion")
                size = 0
                with archive.open(item) as incoming, (destination / role).open("xb") as output:
                    while block := incoming.read(65536):
                        size += len(block)
                        total += len(block)
                        if size > maximum or total > limits.total:
                            raise IntakeError("archive_expansion")
                        output.write(block)
                if size != item.file_size:
                    raise IntakeError("archive_format")
    except (zipfile.BadZipFile, zlib.error, RuntimeError, NotImplementedError, EOFError, UnicodeError) as exc:
        raise IntakeError("archive_format") from exc
