import io
import sys
import tarfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from fetch_source import safe_members


class ArchiveTests(unittest.TestCase):
    def members(self, name, target, kind=tarfile.SYMTYPE):
        data = io.BytesIO()
        with tarfile.open(fileobj=data, mode="w") as archive:
            license_file = tarfile.TarInfo("release/LICENSE")
            license_file.size = 4
            archive.addfile(license_file, io.BytesIO(b"MIT\n"))
            link = tarfile.TarInfo(name)
            link.type = kind
            link.linkname = target
            archive.addfile(link)
        data.seek(0)
        return tarfile.open(fileobj=data)

    def test_upstream_license_link_becomes_regular_file(self):
        with self.members("release/crates/app/LICENSE", "../../LICENSE") as archive:
            _, license_copy = safe_members(archive)
            self.assertTrue(license_copy.isreg())
            self.assertEqual(license_copy.name, "crates/app/LICENSE")
            with archive.extractfile(license_copy) as content:
                self.assertEqual(content.read(), b"MIT\n")

    def test_rejects_escaping_absolute_and_missing_targets(self):
        for target in ("../../secrets", "/LICENSE", "../missing", "../release/LICENSE"):
            with self.subTest(target=target), self.members("release/crates/LICENSE", target) as archive:
                with self.assertRaises(ValueError):
                    list(safe_members(archive))

    def test_rejects_chains_hardlinks_and_unsafe_names(self):
        for name, target, kind in (
            ("release/link", "link", tarfile.SYMTYPE),
            ("release/link", "release/LICENSE", tarfile.LNKTYPE),
            ("release/../outside", "LICENSE", tarfile.SYMTYPE),
            ("release/LICENSE", "LICENSE", tarfile.SYMTYPE),
        ):
            with self.subTest(name=name, kind=kind), self.members(name, target, kind) as archive:
                with self.assertRaises(ValueError):
                    list(safe_members(archive))
