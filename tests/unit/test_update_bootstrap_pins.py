import ast
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from hypothesis import given
from hypothesis import strategies as st

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from scripts import update_bootstrap_pins as updater
from taidy.bootstrap_pins import UV_ARCHIVES


def assignments(source):
    return {
        node.targets[0].id: ast.literal_eval(node.value)
        for node in ast.parse(source).body
        if isinstance(node, ast.Assign) and isinstance(node.targets[0], ast.Name)
    }


hex_hash = st.text(alphabet="0123456789abcdef", min_size=64, max_size=64)
names = st.text(
    alphabet=st.characters(blacklist_categories=("Cs",), blacklist_characters="\n\r\t "), min_size=1
).filter(lambda value: not any(c.isspace() for c in value))


class TestPins(unittest.TestCase):
    @given(st.text(), st.lists(st.tuples(st.text(), hex_hash), min_size=4, max_size=4))
    def test_render_round_trip(self, version, values):
        archives = dict(zip(UV_ARCHIVES, values))
        result = assignments(updater.render_pins(version, archives))
        self.assertEqual(result["UV_VERSION"], version)
        self.assertEqual(result["UV_ARCHIVES"], archives)

    @given(st.dictionaries(names, hex_hash), st.booleans())
    def test_parse_checksum_lines(self, checksums, trailing):
        text = "\n\n".join(f"{digest}  {name}" for name, digest in checksums.items())
        if trailing:
            text += "\n"
        self.assertEqual(updater.parse_checksums(text), checksums)
        with self.assertRaisesRegex(ValueError, "invalid checksum line"):
            updater.parse_checksums("invalid checksum line")

    def test_main_rewrites_pins(self):
        with tempfile.TemporaryDirectory() as directory:
            pins = Path(directory) / "pins.py"
            pins.write_bytes(updater.PINS_PATH.read_bytes())
            hashes = {
                asset: f"{index:064x}" for index, (asset, _) in enumerate(UV_ARCHIVES.values())
            }

            def fetch(url):
                if url == updater.LATEST_URL:
                    return json.dumps({"tag_name": "v-new"})
                asset = url.rsplit("/", 1)[-1][: -len(".sha256")]
                self.assertIn("/v-new/", url)
                return f"{hashes[asset]}  {asset}\n"

            with patch.object(updater, "PINS_PATH", pins), patch.object(
                updater, "fetch_text", side_effect=fetch
            ):
                updater.main()
            result = assignments(pins.read_text())
            self.assertEqual(result["UV_VERSION"], "v-new")
            self.assertEqual(
                result["UV_ARCHIVES"],
                {key: (asset, hashes[asset]) for key, (asset, _) in UV_ARCHIVES.items()},
            )

    def test_missing_hash_leaves_pins(self):
        with tempfile.TemporaryDirectory() as directory:
            pins = Path(directory) / "pins.py"
            original = updater.PINS_PATH.read_bytes()
            pins.write_bytes(original)
            with patch.object(updater, "PINS_PATH", pins), patch.object(
                updater,
                "fetch_text",
                side_effect=[json.dumps({"tag_name": "new"}), OSError("download failed")],
            ), self.assertRaisesRegex(OSError, "download failed"):
                updater.main()
            self.assertEqual(pins.read_bytes(), original)
