#!/usr/bin/env python3
"""Tests for the script to generate Windows shell related source code."""

import os
import re
import unittest

from winshlrc import resources
from winshlrc.scripts import generate_source

from tests import test_lib

# A GUID and its little-endian byte values as C source.
_IDENTIFIER = "00112233-4455-6677-8899-aabbccddeeff"
_BYTE_VALUES = (
    "0x33, 0x22, 0x11, 0x00, 0x55, 0x44, 0x77, 0x66, 0x88, 0x99, 0xaa, 0xbb, "
    "0xcc, 0xdd, 0xee, 0xff"
)


def _CreateGeneratorOutput(generator_class, method_name, definitions):
    """Generates a source file with a libfwsi generator.

    Args:
      generator_class (type): class of the generator.
      method_name (str): name of the generate method.
      definitions (dict[str, object]): definitions per name.

    Returns:
      tuple[list[str], str]: names of the created files and content of the file.
    """
    with test_lib.TempDirectory() as temporary_directory:
        output_path = os.path.join(temporary_directory, "libfwsi")
        os.mkdir(output_path)

        generator = generator_class(temporary_directory)
        getattr(generator, method_name)(definitions)

        filenames = os.listdir(output_path)
        path = os.path.join(output_path, filenames[0])
        with open(path, "r", encoding="utf-8") as file_object:
            return filenames, file_object.read()


def _CreateDefinition(definition_class, **attributes):
    """Creates a definition for testing.

    Args:
      definition_class (type): class of the definition.
      attributes (dict[str, object]): values per attribute name.

    Returns:
      object: definition.
    """
    definition = definition_class()
    definition.identifier = _IDENTIFIER
    for name, value in attributes.items():
        setattr(definition, name, value)

    return definition


class _BaseGeneratorTest(test_lib.BaseTestCase):
    """Base class of the libfwsi generator tests."""

    def _CheckCFile(self, generator_class, prefix, definitions, expected_name_strings):
        """Checks a generated C source file.

        Args:
          generator_class (type): class of the generator.
          prefix (str): prefix of the C symbols.
          definitions (dict[str, object]): definitions per name.
          expected_name_strings (list[str]): name strings sorted by name.
        """
        filenames, text = _CreateGeneratorOutput(
            generator_class, "GenerateCFile", definitions
        )
        self.assertEqual(filenames, [f"{prefix:s}.c"])
        self.assertIn(f'#include "{prefix:s}.h"', text)

        names = sorted(definitions)
        for name in names:
            self.assertIn(
                f"uint8_t {prefix:s}_{name:s}[ 16 ] = {{\n\t{_BYTE_VALUES:s} }};\n",
                text,
            )

        entries = "".join(
            f'\t{{ {prefix:s}_{name:s},\n\t  "{name_string:s}" }},\n'
            for name, name_string in zip(names, expected_name_strings)
        )
        # The entries are followed by the unknown identifier.
        self.assertIn(f"{entries:s}\n\t{{ {prefix:s}_unknown,\n", text)

    def _CheckHFile(self, generator_class, prefix, definitions):
        """Checks a generated H source file.

        Args:
          generator_class (type): class of the generator.
          prefix (str): prefix of the C symbols.
          definitions (dict[str, object]): definitions per name.
        """
        filenames, text = _CreateGeneratorOutput(
            generator_class, "GenerateHFile", definitions
        )
        self.assertEqual(filenames, [f"{prefix:s}.h"])

        declarations = "".join(
            f"extern uint8_t {prefix:s}_{name:s}[ 16 ];\n"
            for name in sorted(definitions)
        )
        self.assertIn(f"{declarations:s}\nextern uint8_t {prefix:s}_", text)


class LibfwsiGeneratorOutputErrorTest(test_lib.BaseTestCase):
    """Tests for the libfwsi generators without an output directory."""

    def testGenerateWithoutLibfwsiDirectory(self):
        """Tests the generate functions without a libfwsi directory."""
        with test_lib.TempDirectory() as temporary_directory:
            for generator_class in (
                generate_source.LibfwsiControlPanelItemIdentifierGenerator,
                generate_source.LibfwsiKnownFolderIdentifierGenerator,
                generate_source.LibfwsiShellFolderIdentifierGenerator,
            ):
                generator = generator_class(temporary_directory)

                with self.assertRaises(FileNotFoundError):
                    generator.GenerateCFile({})

                with self.assertRaises(FileNotFoundError):
                    generator.GenerateHFile({})

            self.assertEqual(os.listdir(temporary_directory), [])


class LibfwsiControlPanelItemIdentifierGeneratorTest(_BaseGeneratorTest):
    """Tests for the libfwsi control panel item identifier generator."""

    _PREFIX = "libfwsi_control_panel_item_identifier"

    def _CreateDefinitions(self):
        """Creates definitions for testing.

        Returns:
          dict[str, ControlPanelItemDefinition]: definitions per name.
        """
        return {
            name: _CreateDefinition(
                resources.ControlPanelItemDefinition, module_name=module_name
            )
            for name, module_name in (("second", "B.cpl"), ("first", "A.cpl"))
        }

    def testGenerateCFile(self):
        """Tests the GenerateCFile function."""
        self._CheckCFile(
            generate_source.LibfwsiControlPanelItemIdentifierGenerator,
            self._PREFIX,
            self._CreateDefinitions(),
            ["A.cpl", "B.cpl"],
        )

    def testGenerateHFile(self):
        """Tests the GenerateHFile function."""
        self._CheckHFile(
            generate_source.LibfwsiControlPanelItemIdentifierGenerator,
            self._PREFIX,
            self._CreateDefinitions(),
        )


class LibfwsiKnownFolderIdentifierGeneratorTest(_BaseGeneratorTest):
    """Tests for the libfwsi known folder identifier generator."""

    _PREFIX = "libfwsi_known_folder_identifier"

    def _CreateDefinitions(self):
        """Creates definitions for testing.

        Returns:
          dict[str, KnownFolderDefinition]: definitions per name.
        """
        return {
            name: _CreateDefinition(
                resources.KnownFolderDefinition, display_name=display_name
            )
            for name, display_name in (
                ("second", "delegate folder that appears in Computer"),
                ("first", "First"),
            )
        }

    def testGenerateCFile(self):
        """Tests the GenerateCFile function."""
        self._CheckCFile(
            generate_source.LibfwsiKnownFolderIdentifierGenerator,
            self._PREFIX,
            self._CreateDefinitions(),
            ["First", "Computer (delegate folder)"],
        )

    def testGenerateHFile(self):
        """Tests the GenerateHFile function."""
        self._CheckHFile(
            generate_source.LibfwsiKnownFolderIdentifierGenerator,
            self._PREFIX,
            self._CreateDefinitions(),
        )


class LibfwsiShellFolderIdentifierGeneratorTest(_BaseGeneratorTest):
    """Tests for the libfwsi shell folder identifier generator."""

    _PREFIX = "libfwsi_shell_folder_identifier"

    def _CreateDefinitions(self):
        """Creates definitions for testing.

        Returns:
          dict[str, ShellFolderDefinition]: definitions per name.
        """
        return {
            name: _CreateDefinition(resources.ShellFolderDefinition, name=folder_name)
            for name, folder_name in (
                ("second", "delegate folder that appears in Computer"),
                ("first", "First"),
            )
        }

    def testGenerateCFile(self):
        """Tests the GenerateCFile function."""
        self._CheckCFile(
            generate_source.LibfwsiShellFolderIdentifierGenerator,
            self._PREFIX,
            self._CreateDefinitions(),
            ["First", "Computer (delegate folder)"],
        )

    def testGenerateHFile(self):
        """Tests the GenerateHFile function."""
        self._CheckHFile(
            generate_source.LibfwsiShellFolderIdentifierGenerator,
            self._PREFIX,
            self._CreateDefinitions(),
        )


def _CreateYAML(definitions):
    """Creates YAML definitions.

    Args:
      definitions (list[tuple[int, str]]): identifier number and the other lines
          of each definition.

    Returns:
      str: YAML.
    """
    return "".join(
        f"---\nidentifier: 00000000-0000-0000-0000-{number:012d}\n{lines:s}\n"
        for number, lines in definitions
    )


class GenerateSourceScriptTest(test_lib.BaseTestCase):
    """Tests for the script to generate Windows shell related source code."""

    _FILES = {
        "observed_controlpanel_items.yaml": _CreateYAML(
            [
                (1, 'module_name: "My Item-A & B"'),
                (2, 'module_name: "my item & b"'),
                (3, 'module_name: "my item & b"'),
                (4, 'module_name: "my item & b"'),
                (5, 'module_name: "@resource,-1"'),
                (6, "name: Without module name"),
            ]
        ),
        "defined_knownfolders.yaml": _CreateYAML(
            [
                (1, 'display_name: "Saved Games-& More"'),
                (1, "name: Merged"),
                (2, 'display_name: "@resource,-1"'),
                (3, "name: Without display name"),
            ]
        ),
        "observed_knownfolders.yaml": _CreateYAML(
            [
                (1, "windows_versions: [Windows 7]"),
                (4, 'display_name: "%Variable%"\nalternate_display_names: [Variable]'),
                (
                    5,
                    'display_name: "Documents"\n'
                    'alternate_display_names: ["OneDrive Documents"]',
                ),
                (6, 'display_name: "delegate folder that appears in Computer"'),
                (7, 'display_name: "Same"'),
                (8, 'display_name: "Same"'),
                (9, 'display_name: "Same"'),
            ]
        ),
        "observed_shellfolders.yaml": _CreateYAML(
            [
                (1, 'name: "Control-Panel & Items..."'),
                (2, 'name: "delegate folder that appears in Computer"'),
                (3, "name: Same"),
                (4, "name: Same"),
                (5, "name: Same"),
                (6, 'name: "@resource,-1"'),
                (7, "class_name: CLSID_Test"),
            ]
        ),
    }

    def _Generate(self, arguments, subdirectory):
        """Runs the script and reads the generated files.

        Args:
          arguments (list[str]): command line arguments before the output path.
          subdirectory (str): directory of the generated files.

        Returns:
          dict[str, str]: content per name of the generated files.
        """
        with test_lib.TempDirectory() as temporary_directory:
            output_path = os.path.join(temporary_directory, subdirectory)
            os.makedirs(output_path)

            with test_lib.TestPackageData(self._FILES):
                exit_code, output = test_lib.RunMain(
                    generate_source.Main, arguments + [temporary_directory]
                )

            self.assertEqual(exit_code, 0)
            self.assertEqual(output, "")

            files = {}
            for filename in os.listdir(output_path):
                path = os.path.join(output_path, filename)
                with open(path, "r", encoding="utf-8") as file_object:
                    files[filename] = file_object.read()

        return files

    def _GetEntries(self, text):
        """Retrieves the definition entries of a C source file.

        Args:
          text (str): content of the C source file.

        Returns:
          dict[str, str]: name string per symbol name.
        """
        entries = dict(
            re.findall(r'\{ libfwsi_\w+?_identifier_(\w+),\n\t  "([^"]*)" \}', text)
        )
        self.assertEqual(entries.pop("unknown"), "Unknown")

        return entries

    def testMainWithLibfwsiFormat(self):
        """Tests the Main function with the libfwsi format."""
        files = self._Generate(["-f", "libfwsi"], "libfwsi")

        self.assertEqual(
            sorted(files),
            [
                f"libfwsi_{name:s}_identifier.{extension:s}"
                for name in ("control_panel_item", "known_folder", "shell_folder")
                for extension in ("c", "h")
            ],
        )

        entries = self._GetEntries(files["libfwsi_control_panel_item_identifier.c"])
        self.assertEqual(
            entries,
            {
                "my_itema_and_b": "My Item-A & B",
                "my_item_and_b": "my item & b",
                "my_item_and_b2": "my item & b",
                "my_item_and_b3": "my item & b",
            },
        )

        entries = self._GetEntries(files["libfwsi_known_folder_identifier.c"])
        self.assertEqual(
            entries,
            {
                "computer_delegate_folder": "Computer (delegate folder)",
                "onedrive_documents": "Documents",
                "same": "Same",
                "same2": "Same",
                "same3": "Same",
                "saved_gamesand_more": "Saved Games-& More",
                "variable": "%Variable%",
            },
        )

        entries = self._GetEntries(files["libfwsi_shell_folder_identifier.c"])
        self.assertEqual(
            entries,
            {
                "computer_delegate_folder": "Computer (delegate folder)",
                "controlpanel_and_items": "Control-Panel & Items...",
                "same": "Same",
                "same2": "Same",
                "same3": "Same",
            },
        )
        self.assertIn(
            "extern uint8_t libfwsi_shell_folder_identifier_same2[ 16 ];\n",
            files["libfwsi_shell_folder_identifier.h"],
        )

    def testMainWithPlasoFormat(self):
        """Tests the Main function with the plaso format."""
        # TODO: add shell folder entries.
        files = dict(self._FILES, **{"observed_shellfolders.yaml": ""})

        with test_lib.TempDirectory() as temporary_directory:
            output_path = os.path.join(
                temporary_directory, "plaso", "helpers", "windows"
            )
            os.makedirs(output_path)

            with test_lib.TestPackageData(files):
                exit_code, _ = test_lib.RunMain(
                    generate_source.Main, [temporary_directory]
                )

            self.assertEqual(exit_code, 0)
            self.assertEqual(os.listdir(output_path), ["shell_folders.py"])

            path = os.path.join(output_path, "shell_folders.py")
            with open(path, "r", encoding="utf-8") as file_object:
                text = file_object.read()

        self.assertTrue(text.startswith(generate_source.PLASO_SHELL_FOLDERS_PY_HEADER))

    def testMainWithUnsupportedFormat(self):
        """Tests the Main function with an unsupported format."""
        with test_lib.TempDirectory() as temporary_directory:
            exit_code, output = test_lib.RunMain(
                generate_source.Main, ["--format", "bogus", temporary_directory]
            )
            self.assertEqual(os.listdir(temporary_directory), [])

        self.assertEqual(exit_code, 1)
        self.assertTrue(output.startswith("Unsupported output format: bogus\n"))

    def testMainWithMissingOutputDirectory(self):
        """Tests the Main function with an output directory that does not exist."""
        with test_lib.TempDirectory() as temporary_directory:
            path = os.path.join(temporary_directory, "missing")
            exit_code, output = test_lib.RunMain(generate_source.Main, [path])

        self.assertEqual(exit_code, 1)
        self.assertTrue(output.startswith(f"No such output directory: {path:s}.\n\n"))
        self.assertIn("usage: ", output)

    def testMainWithFileAsOutputDirectory(self):
        """Tests the Main function with a file as output directory."""
        with test_lib.TempDirectory() as temporary_directory:
            path = os.path.join(temporary_directory, "file")
            with open(path, "wb") as file_object:
                file_object.write(b"content")

            exit_code, output = test_lib.RunMain(generate_source.Main, [path])

            with open(path, "rb") as file_object:
                self.assertEqual(file_object.read(), b"content")

        self.assertEqual(exit_code, 1)
        self.assertTrue(output.startswith(f"No such output directory: {path:s}.\n"))

    def testRunAsScript(self):
        """Tests running the script."""
        with test_lib.TempDirectory() as temporary_directory:
            exit_code, output = test_lib.RunScript(
                generate_source.__file__, ["-f", "bogus", temporary_directory]
            )

        self.assertEqual(exit_code, 1)
        self.assertTrue(output.startswith("Unsupported output format: bogus\n"))


if __name__ == "__main__":
    unittest.main()
