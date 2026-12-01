"""LivLiv previews use a bounded high-resolution cover when available."""

from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from zipfile import ZipFile

from apps.backend.avatar_assets import MAX_PREVIEW_BYTES, avatar_thumbnail


def webp(payload):
    return b"RIFF" + len(payload).to_bytes(4, "little") + b"WEBP" + payload


class AvatarAssetTests(unittest.TestCase):
    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.package = Path(directory.name) / "character.livliv"

    def write_package(self, entries):
        with ZipFile(self.package, "w") as archive:
            for name, content in entries.items():
                archive.writestr(name, content)

    def test_cover_takes_precedence_over_small_icon(self):
        cover, icon = webp(b"high-resolution-cover"), webp(b"small-icon")
        self.write_package({"avatar.webp": icon, "cover.webp": cover})
        self.assertEqual(avatar_thumbnail(self.package), cover)

    def test_legacy_icon_is_supported_without_cover(self):
        icon = webp(b"small-icon")
        self.write_package({"avatar.webp": icon})
        self.assertEqual(avatar_thumbnail(self.package), icon)

    def test_invalid_or_oversize_cover_falls_back(self):
        icon = webp(b"small-icon")
        for content in (b"not-an-image", webp(b"x" * MAX_PREVIEW_BYTES)):
            with self.subTest(size=len(content)):
                self.write_package({"cover.webp": content, "avatar.webp": icon})
                self.assertEqual(avatar_thumbnail(self.package), icon)

    def test_arbitrary_member_paths_are_ignored(self):
        self.write_package({"../cover.webp": webp(b"outside"), "source/input.png": b"png"})
        self.assertIsNone(avatar_thumbnail(self.package))

    def test_missing_or_invalid_archive_returns_no_preview(self):
        self.assertIsNone(avatar_thumbnail(self.package))
        self.package.write_bytes(b"not-a-package")
        self.assertIsNone(avatar_thumbnail(self.package))
