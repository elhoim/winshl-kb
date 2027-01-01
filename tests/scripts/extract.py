#!/usr/bin/env python3
"""Tests for the script to extract Windows shell information."""

import os
import unittest
import yaml

from winshlrc.scripts import extract

from tests import test_lib

_DEFINITIONS = """\
---
identifier: 11111111-1111-1111-1111-111111111111
name: "Defined"
alternate_names: ["Also defined"]
---
identifier: 22222222-2222-2222-2222-222222222222
name: "Compressed Folder"
---
identifier: 33333333-3333-3333-3333-333333333333
---
identifier: 44444444-4444-4444-4444-444444444444
name: "Second"
---
identifier: 77777777-7777-7777-7777-777777777777
name: "Seventh"
alternate_names: ["Also seventh"]
"""


def _CreateVolume(path, shell_folder_names, windows_version=None):
    """Creates a test Windows volume.

    Args:
      path (str): path of the volume.
      shell_folder_names (dict[str, str]): name, or None, per shell folder
          identifier.
      windows_version (Optional[tuple[int, int, int, int]]): version of the
          kernel.
    """
    class_identifier_keys = {
        f"{{{identifier:s}}}": test_lib.CreateShellFolderKey(name=name)
        for identifier, name in shell_folder_names.items()
    }

    system32_files = {}
    if windows_version:
        system32_files["ntoskrnl.exe"] = test_lib.CreateVersionFile(windows_version)

    test_lib.CreateWindowsDirectory(
        path,
        class_identifier_keys=class_identifier_keys,
        system32_files=system32_files,
    )


def _WriteSourceDefinitions(path, sources):
    """Writes a YAML file with source definitions.

    Args:
      path (str): path of the YAML file.
      sources (list[tuple[str, str]]): path and Windows version, or None, of the
          sources.
    """
    source_definitions = [
        {"source": source_path, "windows_version": windows_version}
        for source_path, windows_version in sources
    ]
    with open(path, "w", encoding="utf-8") as file_object:
        yaml.safe_dump_all(source_definitions, file_object)


class ExtractScriptTest(test_lib.BaseTestCase):
    """Tests for the script to extract Windows shell information."""

    def setUp(self):
        """Makes preparations before running an individual test."""
        self._temporary_path = self._CreateTempDirectory()

    def _RunWithVolumes(self, volumes):
        """Runs the script on test volumes.

        Args:
          volumes (list[dict[str, object]]): arguments of _CreateVolume and the
              Windows version of the source definition.

        Returns:
          tuple[int, str, list[str]]: exit code, output and log messages.
        """
        sources = []
        for index, volume in enumerate(volumes):
            volume_path = os.path.join(self._temporary_path, f"volume{index:d}")
            os.mkdir(volume_path)
            _CreateVolume(
                volume_path,
                volume["shell_folders"],
                windows_version=volume.get("kernel_version"),
            )
            sources.append((volume_path, volume.get("windows_version")))

        source_file_path = os.path.join(self._temporary_path, "sources.yaml")
        _WriteSourceDefinitions(source_file_path, sources)

        files = {"observed_shellfolders.yaml": _DEFINITIONS}
        with test_lib.TestPackageData(files):
            with self.assertLogs(level="INFO") as log_context:
                exit_code, output = test_lib.RunMain(extract.Main, [source_file_path])

        messages = [
            message.replace(self._temporary_path, "TEMP")
            for message in log_context.output
        ]
        return exit_code, output, messages

    def testMainWithoutSource(self):
        """Tests the Main function without a source."""
        exit_code, output = test_lib.RunMain(extract.Main, [])

        self.assertEqual(exit_code, 1)
        self.assertTrue(output.startswith("Source value is missing.\n\n"))
        self.assertIn("usage: ", output)
        self.assertIn("--windows_version", output)

    def testRunAsScript(self):
        """Tests running the script."""
        exit_code, output = test_lib.RunScript(extract.__file__, [])

        self.assertEqual(exit_code, 1)
        self.assertTrue(output.startswith("Source value is missing.\n"))

    def testMainWithUnsupportedSource(self):
        """Tests the Main function on a file that is not a storage media image."""
        path = os.path.join(self._temporary_path, "image.raw")
        with open(path, "wb") as file_object:
            file_object.write(b"\xff\xfe\xfd\x00" * 128)

        with self.assertLogs(level="INFO"):
            exit_code, output = test_lib.RunMain(extract.Main, [path])

        self.assertEqual(exit_code, 1)
        self.assertEqual(
            output,
            f"Unable to retrieve the volume with the Windows directory from: "
            f"{path:s}.\n\n",
        )

    def testMainWithMissingSource(self):
        """Tests the Main function on a source that does not exist."""
        source_path = os.path.join(self._temporary_path, "missing")
        source_file_path = os.path.join(self._temporary_path, "sources.yaml")
        _WriteSourceDefinitions(source_file_path, [(source_path, None)])

        with self.assertLogs(level="INFO"):
            exit_code, output = test_lib.RunMain(extract.Main, [source_file_path])

        self.assertEqual(exit_code, 1)
        self.assertEqual(
            output,
            f"Unable to retrieve the volume with the Windows directory from: "
            f"{source_path:s}.\n\n",
        )

    def testMainWithObservedShellFolders(self):
        """Tests the Main function on defined shell folders."""
        exit_code, output, messages = self._RunWithVolumes(
            [
                {
                    "kernel_version": (10, 0, 19041, 1),
                    "shell_folders": {
                        "11111111-1111-1111-1111-111111111111": "Other",
                        "22222222-2222-2222-2222-222222222222": "CompressedFolder",
                        "33333333-3333-3333-3333-333333333333": None,
                        "44444444-4444-4444-4444-444444444444": None,
                        "77777777-7777-7777-7777-777777777777": "Also seventh",
                    },
                    "windows_version": "Windows 10",
                }
            ]
        )

        self.assertEqual(exit_code, 0)
        self.assertEqual(
            output,
            "Observed shell folders:\n"
            "\t11111111-1111-1111-1111-111111111111 (Defined)\n"
            "\t\tAlternate name: Other\n"
            "\t22222222-2222-2222-2222-222222222222 (Compressed Folder)\n"
            "\t33333333-3333-3333-3333-333333333333\n"
            "\t44444444-4444-4444-4444-444444444444 (Second)\n"
            "\t77777777-7777-7777-7777-777777777777 (Seventh)\n"
            "\n",
        )
        self.assertEqual(
            messages,
            [
                f"INFO:root:Processing: TEMP{os.sep:s}volume0",
                "INFO:root:Detected Windows version: 10.0.19041.1",
            ],
        )

    def testMainWithMultipleSources(self):
        """Tests the Main function on shell folders of multiple sources."""
        exit_code, output, messages = self._RunWithVolumes(
            [
                {
                    "shell_folders": {
                        "11111111-1111-1111-1111-111111111111": "Defined",
                        "22222222-2222-2222-2222-222222222222": "Other",
                        "44444444-4444-4444-4444-444444444444": None,
                    }
                },
                {
                    "kernel_version": (6, 1, 7600, 16385),
                    "shell_folders": {
                        "11111111-1111-1111-1111-111111111111": "Other",
                        "22222222-2222-2222-2222-222222222222": "Other",
                        "44444444-4444-4444-4444-444444444444": "Found",
                    },
                },
            ]
        )

        self.assertEqual(exit_code, 0)
        self.assertEqual(
            output,
            "Unable to determine Windows version.\n"
            "Observed shell folders:\n"
            "\t11111111-1111-1111-1111-111111111111 (Defined)\n"
            "\t\tAlternate name: Other\n"
            "\t22222222-2222-2222-2222-222222222222 (Compressed Folder)\n"
            "\t\tAlternate name: Other\n"
            "\t44444444-4444-4444-4444-444444444444 (Second)\n"
            "\t\tAlternate name: Found\n"
            "\n",
        )
        self.assertEqual(
            messages[-1], "INFO:root:Detected Windows version: 6.1.7600.16385"
        )

    def testMainWithUnknownShellFolders(self):
        """Tests the Main function on shell folders without definitions."""
        exit_code, output, _ = self._RunWithVolumes(
            [
                {
                    "shell_folders": {
                        "66666666-6666-6666-6666-666666666666": "Unknown",
                        "55555555-5555-5555-5555-555555555555": None,
                    },
                    "windows_version": "Windows 7",
                }
            ]
        )

        self.assertEqual(exit_code, 0)
        self.assertEqual(
            output,
            "Unable to determine Windows version.\n"
            "Unknown shell folders:\n"
            "\t55555555-5555-5555-5555-555555555555\n"
            "\t66666666-6666-6666-6666-666666666666\n"
            "\n",
        )


if __name__ == "__main__":
    unittest.main()
