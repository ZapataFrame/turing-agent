"""Read bounded presentation images from local LivLiv packages."""

from zipfile import BadZipFile, ZipFile


MAX_PREVIEW_BYTES = 2 * 1024 * 1024


def avatar_thumbnail(path):
    """Prefer the full-resolution cover over LivLiv's 96-pixel avatar icon.

    Only fixed archive member names are read. Package paths are never extracted,
    and an invalid cover can fall back to the small icon for older exports.
    """
    try:
        with ZipFile(path) as archive:
            for name in ("cover.webp", "avatar.webp"):
                try:
                    entry = archive.getinfo(name)
                    if not 12 <= entry.file_size <= MAX_PREVIEW_BYTES:
                        continue
                    with archive.open(entry) as stream:
                        content = stream.read(MAX_PREVIEW_BYTES + 1)
                    if (len(content) <= MAX_PREVIEW_BYTES and content[:4] == b"RIFF"
                            and content[8:12] == b"WEBP"):
                        return content
                except (KeyError, BadZipFile, RuntimeError, NotImplementedError):
                    continue
    except (OSError, BadZipFile, RuntimeError, NotImplementedError):
        pass
    return None
