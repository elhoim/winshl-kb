#!/usr/bin/env python3
"""Tests for the script to generate Windows shell documentation."""

import contextlib
import os
import unittest

from winshlrc import resources
from winshlrc.scripts import generate_docs

from tests import test_lib

_WINDOWS_VERSIONS = [
    "Windows 7",
    "Windows 10 (1607)",
    "Windows XP 32-bit",
    "Windows 11 (21H2)",
    "Windows 10 (1511)",
]

_SEEN_ON_LINES = [
    "Seen on:",
    "* Windows XP 32-bit",
    "* Windows 7",
    "* Windows 10 (1511, 1607)",
    "* Windows 11 (21H2)",
    "",
]


def _ReadFile(path):
    """Reads a text file.

    Args:
      path (str): path of the file.

    Returns:
      str: content of the file.
    """
    with open(path, "r", encoding="utf-8") as file_object:
        return file_object.read()


@contextlib.contextmanager
def _ChangeDirectory(path):
    """Changes the current working directory.

    Note that contextlib.chdir requires Python 3.11.

    Args:
      path (str): path of the new working directory.

    Yields:
      None: while the working directory is changed.
    """
    original_path = os.getcwd()
    os.chdir(path)
    try:
        yield

    finally:
        os.chdir(original_path)


def _GetTableCells(text):
    """Retrieves the table cells of a Markdown file.

    Args:
      text (str): content of the file.

    Returns:
      list[str]: content of the cells, without the empty continuation cells.
    """
    return [
        line.strip()[4:-5]
        for line in text.split("\n")
        if line.strip().startswith("<td>") and "&nbsp;</b>" not in line
    ]


class _BaseWriterTest(test_lib.BaseTestCase):
    """Base class of the output writer tests."""

    def _Write(self, writer_class, write_method_name, value):
        """Writes a value with an output writer.

        Args:
          writer_class (type): class of the output writer.
          write_method_name (str): name of the write method.
          value (object): value to write.

        Returns:
          str: content of the written file.
        """
        with test_lib.TempDirectory() as temporary_directory:
            path = os.path.join(temporary_directory, "output")
            with writer_class(path) as writer:
                getattr(writer, write_method_name)(value)

            return _ReadFile(path)


class ControlPanelItemsIndexRstOutputWriterTest(_BaseWriterTest):
    """Tests for the control panel items index.rst output writer."""

    def testWriteControlPanelItem(self):
        """Tests the WriteControlPanelItem function."""
        text = self._Write(
            generate_docs.ControlPanelItemsIndexRstOutputWriter,
            "WriteControlPanelItem",
            "item",
        )

        self.assertTrue(text.startswith("###################\nControl Panel Items\n"))
        self.assertTrue(text.endswith("   :maxdepth: 1\n\n   item <item>\n"))


class ControlPanelItemMarkdownOutputWriterTest(_BaseWriterTest):
    """Tests for the control panel item Markdown output writer."""

    def testWriteControlPanelItem(self):
        """Tests the WriteControlPanelItem function."""
        definition = resources.ControlPanelItemDefinition()
        definition.identifier = "item"

        text = self._Write(
            generate_docs.ControlPanelItemMarkdownOutputWriter,
            "WriteControlPanelItem",
            definition,
        )

        self.assertTrue(text.startswith("## item\n\n<table "))
        self.assertNotIn("Seen on:", text)
        self.assertNotIn("<b>Name:</b>", text)
        self.assertEqual(_GetTableCells(text), ["<b>Module name:</b>", "&nbsp;"])

        definition.alternate_module_names = ["second.cpl", "first.cpl"]
        definition.module_name = "module.cpl"
        definition.name = "Name"
        definition.windows_versions = _WINDOWS_VERSIONS

        text = self._Write(
            generate_docs.ControlPanelItemMarkdownOutputWriter,
            "WriteControlPanelItem",
            definition,
        )

        self.assertEqual(text.split("\n")[2:8], _SEEN_ON_LINES)
        self.assertEqual(
            _GetTableCells(text),
            [
                "<b>Name:</b>",
                "Name",
                "<b>Module name:</b>",
                "module.cpl",
                "<b>Alternate module name(s):</b>",
                "first.cpl",
                "second.cpl",
            ],
        )
        self.assertTrue(text.endswith("  </tbody>\n</table>\n\n"))


class KnownFoldersIndexRstOutputWriterTest(_BaseWriterTest):
    """Tests for the known folders index.rst output writer."""

    def testWriteKnownFolder(self):
        """Tests the WriteKnownFolder function."""
        text = self._Write(
            generate_docs.KnownFoldersIndexRstOutputWriter, "WriteKnownFolder", "folder"
        )

        self.assertTrue(text.startswith("#############\nKnown Folders\n"))
        self.assertTrue(text.endswith("   :maxdepth: 1\n\n   folder <folder>\n"))


class KnownFolderMarkdownOutputWriterTest(_BaseWriterTest):
    """Tests for the known folder Markdown output writer."""

    def testWriteKnownFolder(self):
        """Tests the WriteKnownFolder function."""
        definition = resources.KnownFolderDefinition()
        definition.identifier = "folder"

        text = self._Write(
            generate_docs.KnownFolderMarkdownOutputWriter,
            "WriteKnownFolder",
            definition,
        )

        self.assertTrue(text.startswith("## folder\n\n<table "))
        self.assertEqual(_GetTableCells(text), ["<b>Display name:</b>", "&nbsp;"])

        definition.alternate_display_names = ["second", "first"]
        definition.display_name = "Display"
        definition.name = "Name"
        definition.windows_versions = _WINDOWS_VERSIONS

        text = self._Write(
            generate_docs.KnownFolderMarkdownOutputWriter,
            "WriteKnownFolder",
            definition,
        )

        self.assertEqual(text.split("\n")[2:8], _SEEN_ON_LINES)
        self.assertEqual(
            _GetTableCells(text),
            [
                "<b>Name:</b>",
                "Name",
                "<b>Display name:</b>",
                "Display",
                "<b>Alternate name(s):</b>",
                "first",
                "second",
            ],
        )
        self.assertTrue(text.endswith("  </tbody>\n</table>\n\n"))


class ShellFoldersIndexRstOutputWriterTest(_BaseWriterTest):
    """Tests for the shell folders index.rst output writer."""

    def testWriteShellFolder(self):
        """Tests the WriteShellFolder function."""
        text = self._Write(
            generate_docs.ShellFoldersIndexRstOutputWriter, "WriteShellFolder", "folder"
        )

        self.assertTrue(text.startswith("#############\nShell Folders\n"))
        self.assertTrue(text.endswith("   :maxdepth: 1\n\n   folder <folder>\n"))


class ShellFolderMarkdownOutputWriterTest(_BaseWriterTest):
    """Tests for the shell folder Markdown output writer."""

    def testWriteShellFolder(self):
        """Tests the WriteShellFolder function."""
        definition = resources.ShellFolderDefinition()
        definition.identifier = "folder"

        text = self._Write(
            generate_docs.ShellFolderMarkdownOutputWriter,
            "WriteShellFolder",
            definition,
        )

        self.assertTrue(text.startswith("## folder\n\n<table "))
        self.assertEqual(
            _GetTableCells(text),
            ["<b>Class name:</b>", "&nbsp;", "<b>Name:</b>", "&nbsp;"],
        )

        definition.alternate_names = ["second", "first"]
        definition.class_name = "CLSID_Test"
        definition.name = "Name"
        definition.windows_versions = _WINDOWS_VERSIONS

        text = self._Write(
            generate_docs.ShellFolderMarkdownOutputWriter,
            "WriteShellFolder",
            definition,
        )

        self.assertEqual(text.split("\n")[2:8], _SEEN_ON_LINES)
        self.assertEqual(
            _GetTableCells(text),
            [
                "<b>Class name:</b>",
                "CLSID_Test",
                "<b>Name:</b>",
                "Name",
                "<b>Alternate name(s):</b>",
                "first",
                "second",
            ],
        )
        self.assertTrue(text.endswith("  </tbody>\n</table>\n\n"))


class GenerateDocsScriptTest(test_lib.BaseTestCase):
    """Tests for the script to generate Windows shell documentation."""

    _FILES = {
        "observed_controlpanel_items.yaml": (
            "---\nidentifier: item-b\nmodule_name: b.cpl\n"
            "---\nidentifier: item-a\nmodule_name: a.cpl\n"
        ),
        "defined_knownfolders.yaml": (
            "---\nidentifier: folder-b\ndisplay_name: Defined B\n"
            "---\nidentifier: folder-b\nname: NameB\n"
        ),
        "observed_knownfolders.yaml": (
            "---\nidentifier: folder-b\nwindows_versions: [Windows 7]\n"
            "---\nidentifier: folder-a\ndisplay_name: Observed A\n"
        ),
        "observed_shellfolders.yaml": ("---\nidentifier: shell-a\nname: Shell A\n"),
    }

    def testMain(self):
        """Tests the Main function."""
        with test_lib.TestPackageData(self._FILES) as temporary_directory:
            with _ChangeDirectory(temporary_directory):
                exit_code, output = test_lib.RunMain(generate_docs.Main, [])

            sources_path = os.path.join(temporary_directory, "docs", "sources")
            self.assertEqual(exit_code, 0)
            self.assertEqual(output, "")

            for directory_name, identifiers in (
                ("control-panel-items", ["item-a", "item-b"]),
                ("known-folders", ["folder-a", "folder-b"]),
                ("shell-folders", ["shell-a"]),
            ):
                directory_path = os.path.join(sources_path, directory_name)
                self.assertEqual(
                    sorted(os.listdir(directory_path)),
                    sorted(["index.rst"] + [f"{name:s}.md" for name in identifiers]),
                )
                index = _ReadFile(os.path.join(directory_path, "index.rst"))
                entries = "".join(f"   {name:s} <{name:s}>\n" for name in identifiers)
                self.assertTrue(index.endswith(f":maxdepth: 1\n\n{entries:s}"))

            text = _ReadFile(
                os.path.join(sources_path, "control-panel-items", "item-a.md")
            )
            self.assertEqual(_GetTableCells(text), ["<b>Module name:</b>", "a.cpl"])

            # The definitions of a known folder are merged.
            text = _ReadFile(os.path.join(sources_path, "known-folders", "folder-b.md"))
            self.assertIn("Seen on:\n* Windows 7\n", text)
            self.assertEqual(
                _GetTableCells(text),
                ["<b>Name:</b>", "NameB", "<b>Display name:</b>", "Defined B"],
            )

            text = _ReadFile(os.path.join(sources_path, "shell-folders", "shell-a.md"))
            self.assertEqual(
                _GetTableCells(text),
                ["<b>Class name:</b>", "&nbsp;", "<b>Name:</b>", "Shell A"],
            )

    def testRunAsScript(self):
        """Tests running the script."""
        with test_lib.TestPackageData(self._FILES) as temporary_directory:
            with _ChangeDirectory(temporary_directory):
                exit_code, output = test_lib.RunScript(generate_docs.__file__, [])

            index_path = os.path.join(
                temporary_directory, "docs", "sources", "shell-folders", "index.rst"
            )
            self.assertTrue(_ReadFile(index_path).endswith("   shell-a <shell-a>\n"))

        self.assertEqual(exit_code, 0)
        self.assertEqual(output, "")


if __name__ == "__main__":
    unittest.main()
