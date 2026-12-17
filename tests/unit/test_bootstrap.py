import hashlib
import io
import os
import shutil
import tarfile
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from hypothesis import given
from hypothesis import strategies as st

from taidy import cli


def make_archive(path, files):
    with tarfile.open(path, "w:gz") as archive:
        for name, data in files.items():
            info = tarfile.TarInfo(name)
            info.size = len(data)
            info.mode = 0o755
            archive.addfile(info, io.BytesIO(data))


class TestVerifiedArchive(unittest.TestCase):
    @given(
        st.dictionaries(
            st.from_regex(r"[a-z]{1,8}", fullmatch=True), st.binary(max_size=100), max_size=8
        ),
        st.booleans(),
    )
    def test_installs_only_matching_hash(self, files, matches):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            archive = root / "archive.tar.gz"
            make_archive(archive, files)
            actual = hashlib.sha256(archive.read_bytes()).hexdigest()
            pin = actual if matches else ("0" * 64 if actual != "0" * 64 else "1" * 64)
            destination = root / "installed"
            if matches:
                cli.install_verified_archive(archive, pin, destination)
                self.assertEqual({p.name: p.read_bytes() for p in destination.iterdir()}, files)
            else:
                with patch("tarfile.open") as opened:
                    with self.assertRaises(RuntimeError) as error:
                        cli.install_verified_archive(archive, pin, destination)
                    opened.assert_not_called()
                self.assertIn(actual, str(error.exception))
                self.assertIn(pin, str(error.exception))
                self.assertEqual(list(root.iterdir()), [archive])


class TestBootstrapUv(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.asset = "uv-x86_64-unknown-linux-musl.tar.gz"
        self.archive = self.root / self.asset
        make_archive(
            self.archive, {self.asset[:-7] + "/uv": b"uv", self.asset[:-7] + "/uvx": b"uvx"}
        )
        self.env = patch.dict(os.environ, {"XDG_CACHE_HOME": str(self.root / "cache")})
        self.env.start()
        self.addCleanup(self.env.stop)
        self.system = patch("platform.system", return_value="Linux")
        self.system.start()
        self.addCleanup(self.system.stop)
        self.download = patch(
            "taidy.cli._download_to",
            create=True,
            side_effect=lambda url, dest: shutil.copyfile(self.archive, dest),
        )
        self.mock_download = self.download.start()
        self.addCleanup(self.download.stop)

    def test_installs_pinned_uv(self):
        from taidy.bootstrap_pins import UV_ARCHIVES, UV_VERSION

        pin = hashlib.sha256(self.archive.read_bytes()).hexdigest()
        for machine in ("x86_64", "amd64"):
            with self.subTest(machine=machine), tempfile.TemporaryDirectory() as cache, patch.dict(
                os.environ, {"XDG_CACHE_HOME": cache}
            ), patch("platform.machine", return_value=machine), patch.dict(
                UV_ARCHIVES, {("Linux", "x86_64"): (self.asset, pin)}
            ), patch("subprocess.run") as run:
                self.mock_download.reset_mock()
                self.assertTrue(cli.bootstrap_uv())
                self.assertEqual(
                    self.mock_download.call_args.args[0],
                    f"https://github.com/astral-sh/uv/releases/download/{UV_VERSION}/{self.asset}",
                )
                bindir = Path(cache) / "taidy" / "uv" / UV_VERSION / "bin"
                for name in ("uv", "uvx"):
                    self.assertTrue(os.access(bindir / name, os.X_OK))
                self.assertFalse(cli.bootstrap_uv())
                self.assertEqual(self.mock_download.call_count, 1)
                self.assertNotIn(["sh"], [call.args[0] for call in run.call_args_list])
                cli._add_bootstrapped_paths()
                self.assertIn(str(bindir), os.environ["PATH"].split(os.pathsep))

    def test_rejects_wrong_hash(self):
        from taidy.bootstrap_pins import UV_ARCHIVES, UV_VERSION

        expected = UV_ARCHIVES[("Linux", "x86_64")][1]
        actual = hashlib.sha256(self.archive.read_bytes()).hexdigest()
        self.assertNotEqual(expected, actual)
        with patch("platform.machine", return_value="x86_64"), self.assertRaises(
            RuntimeError
        ) as error:
            cli.bootstrap_uv()
        self.mock_download.assert_called_once()
        self.assertEqual(
            self.mock_download.call_args.args[0],
            f"https://github.com/astral-sh/uv/releases/download/{UV_VERSION}/{self.asset}",
        )
        self.assertIn(expected, str(error.exception))
        self.assertIn(actual, str(error.exception))
        self.assertEqual(list((self.root / "cache" / "taidy" / "uv").rglob("uv")), [])

    def test_unpinned_platform(self):
        with patch("platform.machine", return_value="riscv64"), self.assertRaises(
            RuntimeError
        ) as error:
            cli.bootstrap_uv()
        self.assertIn("Linux", str(error.exception))
        self.assertIn("riscv64", str(error.exception))
