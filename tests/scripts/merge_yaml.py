#!/usr/bin/env python3
"""Tests for the script to combine winshl-kb YAML files."""

import contextlib
import io
import os
import unittest
import yaml

from winshlrc import resources
from winshlrc.scripts import merge_yaml

from tests import test_lib


class YAMLOutputWriterTest(test_lib.BaseTestCase):
    """Tests for the YAML output writer."""

    def _Write(self, known_folder_definition):
        """Writes a known folder definition.

        Args:
          known_folder_definition (KnownFolderDefinition): known folder definition.

        Returns:
          str: output.
        """
        with contextlib.redirect_stdout(io.StringIO()) as output:
            with merge_yaml.YAMLOutputWriter() as yaml_writer:
                yaml_writer.WriteKnownFolder(known_folder_definition)

        return output.getvalue()

    def testWriteKnownFolder(self):
        """Tests the WriteKnownFolder function."""
        definition = resources.KnownFolderDefinition()
        definition.identifier = "0762d272-c50a-4bb0-a382-697dcd729b80"

        self.assertEqual(
            self._Write(definition),
            "---\nidentifier: 0762d272-c50a-4bb0-a382-697dcd729b80\n",
        )

        definition.csidl = ["CSIDL_A", "CSIDL_B"]
        definition.default_path = "%SystemDrive%\\Users"
        definition.display_name = "Users"
        definition.legacy_default_path = "C:\\Documents and Settings"
        definition.legacy_display_name = "Profiles"
        definition.name = "UserProfiles"

        output = self._Write(definition)

        self.assertEqual(
            output.split("\n")[:3],
            [
                "---",
                "name: UserProfiles",
                "identifier: 0762d272-c50a-4bb0-a382-697dcd729b80",
            ],
        )
        self.assertEqual(
            yaml.safe_load(output),
            {
                "csidl": ["CSIDL_A", "CSIDL_B"],
                "default_path": "%SystemDrive%\\Users",
                "display_name": "Users",
                "identifier": "0762d272-c50a-4bb0-a382-697dcd729b80",
                "legacy_default_path": "C:\\Documents and Settings",
                "legacy_display_name": "Profiles",
                "name": "UserProfiles",
            },
        )


class MergeYAMLScriptTest(test_lib.BaseTestCase):
    """Tests for the script to combine winshl-kb YAML files."""

    _FIRST_IDENTIFIER = "0762d272-c50a-4bb0-a382-697dcd729b80"
    _SECOND_IDENTIFIER = "1c2ac1dc-4358-4b6c-9733-af21156576f0"

    def _Merge(self, files):
        """Runs the script on YAML files.

        Args:
          files (dict[str, list[dict[str, object]]]): definitions per file name.

        Returns:
          list[dict[str, object]]: merged definitions.
        """
        with test_lib.TempDirectory() as temporary_directory:
            for name, definitions in files.items():
                path = os.path.join(temporary_directory, name)
                with open(path, "w", encoding="utf-8") as file_object:
                    yaml.safe_dump_all(definitions, file_object)

            exit_code, output = test_lib.RunMain(merge_yaml.Main, [temporary_directory])

        self.assertEqual(exit_code, 0)

        return list(yaml.safe_load_all(output))

    def testMain(self):
        """Tests the Main function."""
        complete_definition = {
            "csidl": ["CSIDL_A"],
            "default_path": "C:\\Path",
            "display_name": "Display",
            "identifier": self._SECOND_IDENTIFIER,
            "legacy_default_path": "C:\\Legacy",
            "legacy_display_name": "Legacy",
            "name": "Name",
        }
        definitions = self._Merge(
            {
                "first.yaml": [complete_definition],
                "second.yaml": [{"identifier": self._FIRST_IDENTIFIER}],
                "ignored.txt": [{"identifier": "not a GUID"}],
            }
        )

        self.assertEqual(
            definitions,
            [{"identifier": self._FIRST_IDENTIFIER}, complete_definition],
        )

    def testMainMergesDefinitions(self):
        """Tests the Main function on definitions with the same identifier."""
        definitions = self._Merge(
            {
                "definitions.yaml": [
                    {"identifier": self._FIRST_IDENTIFIER, "csidl": ["CSIDL_A"]},
                    {
                        "identifier": self._FIRST_IDENTIFIER,
                        "default_path": "first path",
                        "display_name": "first display",
                        "legacy_default_path": "first legacy path",
                        "legacy_display_name": "first legacy display",
                        "name": "first",
                    },
                    # The first value of an attribute is preserved.
                    {
                        "identifier": self._FIRST_IDENTIFIER,
                        "default_path": "second path",
                        "display_name": "second display",
                        "legacy_default_path": "second legacy path",
                        "legacy_display_name": "second legacy display",
                        "name": "second",
                    },
                ]
            }
        )

        self.assertEqual(
            definitions,
            [
                {
                    "csidl": ["CSIDL_A"],
                    "default_path": "first path",
                    "display_name": "first display",
                    "identifier": self._FIRST_IDENTIFIER,
                    "legacy_default_path": "first legacy path",
                    "legacy_display_name": "first legacy display",
                    "name": "first",
                }
            ],
        )

    def testMainWithoutDefinitions(self):
        """Tests the Main function on a directory without YAML files."""
        self.assertEqual(self._Merge({}), [])
        self.assertEqual(self._Merge({"empty.yaml": []}), [])

    def testMainWithInvalidIdentifier(self):
        """Tests the Main function on an identifier that is not a GUID."""
        with self.assertRaises(ValueError):
            self._Merge({"definitions.yaml": [{"identifier": "bogus"}]})

    def testMainWithoutSource(self):
        """Tests the Main function without a source directory."""
        exit_code, output = test_lib.RunMain(merge_yaml.Main, [])

        self.assertEqual(exit_code, 1)
        self.assertTrue(output.startswith("Source directory missing.\n\n"))
        self.assertIn("usage: ", output)

    def testRunAsScript(self):
        """Tests running the script."""
        exit_code, output = test_lib.RunScript(merge_yaml.__file__, [])

        self.assertEqual(exit_code, 1)
        self.assertTrue(output.startswith("Source directory missing.\n"))


if __name__ == "__main__":
    unittest.main()
