import contextlib
import io
import sys
import unittest
from types import SimpleNamespace
from unittest.mock import patch

from hypothesis import given
from hypothesis import strategies as st

from taidy.cli import docker_run, main, split_global_flags

FLAGS = ["--verbose", "-q", "--quiet", "--json", "--dry-run"]
OTHER = ["lint", "format", "docker", ".", "--image", "--pull-always", "--build-local"]


class TestGlobalFlags(unittest.TestCase):
    @given(
        st.lists(st.one_of(st.sampled_from(FLAGS + OTHER), st.text(alphabet="abc123/", min_size=1)))
    )
    def test_split(self, args):
        flags, rest = split_global_flags(args)
        self.assertEqual(flags, [a for a in args if a in FLAGS])
        self.assertEqual(rest, [a for a in args if a not in FLAGS])
        self.assertEqual(len(flags) + len(rest), len(args))

    @given(st.lists(st.sampled_from(FLAGS)), st.data())
    def test_docker_forwarding(self, flags, data):
        args = ["docker", "--image", "some/image", "lint", "."]
        for flag in flags:
            args.insert(data.draw(st.integers(0, len(args))), flag)
        with patch("sys.argv", ["taidy"] + args), patch(
            "taidy.cli.docker_run", return_value=0
        ) as run, self.assertRaises(SystemExit):
            main()
        run.assert_called_once()
        self.assertEqual(run.call_args.args[0], [a for a in args if a in FLAGS] + ["lint", "."])
        self.assertEqual(run.call_args.kwargs["custom_image"], "some/image")

    def test_docker_stdout(self):
        for build, present, pull, interrupt in [
            (True, True, False, False),
            (False, True, False, False),
            (False, False, False, False),
            (False, True, True, False),
            (False, True, False, True),
        ]:
            with self.subTest(build=build, present=present, pull=pull, interrupt=interrupt):

                def execute(command, **kwargs):
                    if command[1:3] == ["image", "inspect"]:
                        return SimpleNamespace(returncode=0 if present else 1)  # noqa: B023
                    if command[1] == "run" and interrupt:  # noqa: B023
                        raise KeyboardInterrupt
                    return SimpleNamespace(returncode=0)

                output = io.StringIO()
                with patch("taidy.cli.is_command_available", return_value=True), patch(
                    "taidy.cli.subprocess.run", side_effect=execute
                ) as run, contextlib.redirect_stdout(output):
                    self.assertEqual(
                        docker_run(["."], build_local=build, pull_always=pull),
                        130 if interrupt else 0,
                    )
                self.assertEqual(output.getvalue(), "")
                for call in run.call_args_list:
                    if call.args[0][1] in ("build", "pull"):
                        self.assertIs(call.kwargs["stdout"], sys.stderr)
                self.assertNotIn("stdout", run.call_args.kwargs)
