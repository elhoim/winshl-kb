#!/usr/bin/env python3
"""Tests for the Windows shell extractor."""

import io
import os
import unittest

from dfvfs.lib import definitions as dfvfs_definitions
from dfvfs.lib import errors as dfvfs_errors
from dfvfs.path import factory as path_spec_factory
from dfvfs.path import path_spec as dfvfs_path_spec
from dfvfs.resolver_helpers import manager as dfvfs_manager
from dfvfs.resolver_helpers import resolver_helper as dfvfs_resolver_helper

from winshlrc import extractor
from winshlrc import resource_file

from tests import test_lib


def _CreateStringFile(strings_per_block):
    """Creates a PE/COFF file with a string table.

    Args:
      strings_per_block (dict[int, dict[int, str]]): strings per index, per block
          identifier.

    Returns:
      bytes: PE/COFF file data.
    """
    return test_lib.CreatePEFile(
        {
            6: {
                block_identifier: {1033: test_lib.CreateStringTableData(strings)}
                for block_identifier, strings in strings_per_block.items()
            }
        }
    )


def _CreateMUIReferenceFile(language):
    """Creates a language neutral PE/COFF file that refers to a MUI file.

    Args:
      language (str): MUI language.

    Returns:
      bytes: PE/COFF file data.
    """
    return test_lib.CreatePEFile({"MUI": {1: {1033: test_lib.CreateMUIData(language)}}})


class TestPathResolver:
    """Windows path resolver without Windows paths for testing."""

    def __init__(self, path_resolver):
        """Initializes a path resolver.

        Args:
          path_resolver (dfvfs.WindowsPathResolver): path resolver to resolve
              Windows paths with.
        """
        super().__init__()
        self._path_resolver = path_resolver

    def GetWindowsPath(self, unused_path_spec):
        """Retrieves no Windows path."""
        return None

    def ResolvePath(self, windows_path):
        """Resolves a Windows path.

        Args:
          windows_path (str): Windows path.

        Returns:
          dfvfs.PathSpec: path specification or None if not available.
        """
        return self._path_resolver.ResolvePath(windows_path)


class TestPathSpec(dfvfs_path_spec.PathSpec):
    """Path specification of a file that cannot be opened for testing."""

    TYPE_INDICATOR = "WINSHLRC_TEST"


class TestResolverHelper(dfvfs_resolver_helper.ResolverHelper):
    """Resolver helper that fails to create a file-like object for testing."""

    TYPE_INDICATOR = "WINSHLRC_TEST"

    def NewFileObject(self, resolver_context, path_spec):
        """Fails to create a file-like object.

        Args:
          resolver_context (dfvfs.Context): resolver context.
          path_spec (dfvfs.PathSpec): path specification.

        Raises:
          OSError: always.
        """
        raise OSError("Test error.")


class ShellFolderTest(test_lib.BaseTestCase):
    """Tests for the Windows shell folder."""

    def testInitialize(self):
        """Tests the __init__ function."""
        shell_folder = extractor.ShellFolder(
            identifier="identifier", localized_string="localized"
        )

        self.assertEqual(shell_folder.identifier, "identifier")
        self.assertEqual(shell_folder.localized_string, "localized")
        self.assertEqual(shell_folder.alternate_names, [])
        self.assertIsNone(shell_folder.class_name)
        self.assertIsNone(shell_folder.name)


class WindowsShellExtractorTest(test_lib.BaseTestCase):
    """Tests for the Windows shell extractor."""

    # pylint: disable=protected-access

    def setUp(self):
        """Makes preparations before running an individual test."""
        self._temporary_path = self._CreateTempDirectory()

    def _CreateExtractor(self, **kwargs):
        """Creates an extractor of a test Windows directory.

        Args:
          kwargs (dict[str, object]): keyword arguments of CreateWindowsDirectory.

        Returns:
          WindowsShellExtractor: extractor.
        """
        test_lib.CreateWindowsDirectory(self._temporary_path, **kwargs)

        test_extractor = extractor.WindowsShellExtractor()
        result = test_extractor.ScanForWindowsVolume(self._temporary_path)
        self.assertTrue(result)

        return test_extractor

    def _OpenResourceFile(self, data):
        """Opens a Windows resource file.

        Args:
          data (bytes): PE/COFF file data.

        Returns:
          WindowsResourceFile: Windows resource file.
        """
        windows_resource_file = resource_file.WindowsResourceFile("test.dll")
        windows_resource_file.OpenFileObject(io.BytesIO(data))
        self.addCleanup(windows_resource_file.Close)

        return windows_resource_file

    def testInitialize(self):
        """Tests the __init__ function."""
        test_extractor = extractor.WindowsShellExtractor()

        self.assertEqual(test_extractor.ascii_codepage, "cp1252")
        self.assertEqual(test_extractor.preferred_language_identifier, 0x0409)

    def testWindowsVersionProperty(self):
        """Tests the windows_version property."""
        test_extractor = self._CreateExtractor(
            system32_files={
                "ntoskrnl.exe": test_lib.CreateVersionFile((10, 0, 19041, 1))
            }
        )
        self.assertEqual(test_extractor.windows_version, "10.0.19041.1")

        test_extractor.windows_version = "Windows 7"
        self.assertEqual(test_extractor.windows_version, "Windows 7")

    def testCollectShellFolders(self):
        """Tests the CollectShellFolders function."""
        class_identifier_keys = {
            "{0AFACED1-E828-11D1-9187-B532F1E9575D}": test_lib.CreateShellFolderKey(
                name="Folder Shortcut", localized_string="@shell32.dll,-1"
            ),
            "11111111-1111-1111-1111-111111111111": test_lib.CreateShellFolderKey(
                name="CLSID_Test"
            ),
            "{22222222-2222-2222-2222-222222222222}": test_lib.CreateShellFolderKey(),
            "{33333333-3333-3333-3333-333333333333}": test_lib.TestRegistryKey(
                values=[
                    (
                        "",
                        test_lib.REG_SZ,
                        test_lib.EncodeRegistryString("Not a shell folder"),
                    )
                ]
            ),
        }
        test_extractor = self._CreateExtractor(
            class_identifier_keys=class_identifier_keys
        )

        shell_folders = sorted(
            test_extractor.CollectShellFolders(), key=lambda item: item.identifier
        )

        self.assertEqual(
            [
                (
                    shell_folder.identifier,
                    shell_folder.name,
                    shell_folder.class_name,
                    shell_folder.localized_string,
                )
                for shell_folder in shell_folders
            ],
            [
                (
                    "0afaced1-e828-11d1-9187-b532f1e9575d",
                    "Folder Shortcut",
                    None,
                    "@shell32.dll,-1",
                ),
                ("11111111-1111-1111-1111-111111111111", None, "CLSID_Test", None),
                ("22222222-2222-2222-2222-222222222222", None, None, None),
            ],
        )

    def testCollectShellFoldersWithStringReferences(self):
        """Tests the CollectShellFolders function on string references."""
        string_file_path = "@%SystemRoot%\\System32\\strings.dll"
        names = [
            f"{string_file_path:s},-17",
            f"{string_file_path:s},-17;Comment",
            f"{string_file_path:s},-17#1",
            f"{string_file_path:s},-17@1",
            f"{string_file_path:s},-bogus",
            "@%SystemRoot%\\System32\\missing.dll,-17",
            "@no string identifier",
        ]
        class_identifier_keys = {
            f"{{{index:d}}}": test_lib.CreateShellFolderKey(name=name)
            for index, name in enumerate(names)
        }
        test_extractor = self._CreateExtractor(
            class_identifier_keys=class_identifier_keys,
            system32_files={"strings.dll": _CreateStringFile({2: {1: "Computer"}})},
        )

        with self.assertLogs(level="WARNING") as log_context:
            shell_folders = {
                shell_folder.identifier: shell_folder.name
                for shell_folder in test_extractor.CollectShellFolders()
            }

        self.assertEqual(
            shell_folders,
            {
                "0": "Computer",
                "1": "Computer",
                "2": "Computer",
                "3": "Computer",
                "4": names[4],
                "5": names[5],
                "6": names[6],
            },
        )
        self.assertEqual(
            log_context.output,
            [
                "WARNING:root:Missing resource file: "
                "%SystemRoot%\\System32\\missing.dll"
            ],
        )

    def testCollectShellFoldersWithoutClassIdentifiersKey(self):
        """Tests the CollectShellFolders function without a CLSID key."""
        test_extractor = self._CreateExtractor()

        self.assertEqual(list(test_extractor.CollectShellFolders()), [])

    def testGetShellFolderName(self):
        """Tests the _GetShellFolderName function."""
        # Data that cannot be decoded as UTF-16 falls back to the codepage and
        # 0x81 is not defined in cp1252.
        class_identifier_keys = {}
        for identifier, data in (
            ("ascii", b"Name\x00"),
            ("empty", b""),
            ("invalid", b"Name\x81"),
            ("utf16", test_lib.EncodeRegistryString("Name \u20ac")),
        ):
            class_identifier_keys[identifier] = test_lib.TestRegistryKey(
                values=[("", test_lib.REG_BINARY, data)]
            )

        class_identifier_keys["none"] = test_lib.TestRegistryKey()
        test_extractor = self._CreateExtractor(
            class_identifier_keys=class_identifier_keys
        )

        names = {}
        for identifier in class_identifier_keys:
            registry_key = test_extractor._registry.GetKeyByPath(
                f"HKEY_LOCAL_MACHINE\\Software\\Classes\\CLSID\\{identifier:s}"
            )
            names[identifier] = test_extractor._GetShellFolderName(registry_key)

        self.assertEqual(
            names,
            {
                "ascii": "Name",
                "empty": None,
                "invalid": None,
                "none": None,
                "utf16": "Name \u20ac",
            },
        )

    def testGetString(self):
        """Tests the _GetString function."""
        # Block N contains the string identifiers (N - 1) * 16 to N * 16 - 1.
        windows_resource_file = self._OpenResourceFile(
            _CreateStringFile({2: {0: "first", 15: "last"}, 70: {3: "other"}})
        )
        test_extractor = extractor.WindowsShellExtractor()

        for string_identifier, expected_string in (
            (16, "first"),
            (31, "last"),
            (40, None),
            (1107, "other"),
            (5000, None),
        ):
            string = test_extractor._GetString(windows_resource_file, string_identifier)
            self.assertEqual(string, expected_string)

    def testGetStringWithoutStringTable(self):
        """Tests the _GetString function without a string table resource."""
        windows_resource_file = self._OpenResourceFile(
            test_lib.CreateVersionFile((1, 0, 0, 0))
        )
        test_extractor = extractor.WindowsShellExtractor()

        self.assertIsNone(test_extractor._GetString(windows_resource_file, 1))

    def testGetStringResourceFileWithMUI(self):
        """Tests the _GetStringResourceFile function with MUI resource files."""
        test_extractor = self._CreateExtractor(
            system32_files={
                "language.dll": _CreateMUIReferenceFile("en-US"),
                "neighbor.dll": _CreateMUIReferenceFile("en-US"),
                "neighbor.dll.mui": _CreateStringFile({1: {1: "neighbor"}}),
            }
        )
        language_path = os.path.join(
            self._temporary_path, "Windows", "System32", "en-US"
        )
        os.mkdir(language_path)
        mui_path = os.path.join(language_path, "language.dll.mui")
        with open(mui_path, "wb") as file_object:
            file_object.write(_CreateStringFile({1: {1: "language"}}))

        for name, expected_mui_path, expected_string in (
            ("language", "C:\\Windows\\System32\\en-US\\language.dll.mui", "language"),
            ("neighbor", "C:\\Windows\\System32\\neighbor.dll.mui", "neighbor"),
        ):
            windows_path = f"C:\\Windows\\System32\\{name:s}.dll"

            with self.assertLogs(level="INFO") as log_context:
                windows_resource_file = test_extractor._GetStringResourceFile(
                    windows_path
                )

            self.assertEqual(
                log_context.output,
                [
                    f"INFO:root:Resource file: {windows_path:s} references MUI "
                    f"resource file: {expected_mui_path:s}"
                ],
            )
            self.assertEqual(windows_resource_file.windows_path, expected_mui_path)
            self.assertEqual(
                test_extractor._GetString(windows_resource_file, 1), expected_string
            )
            windows_resource_file.Close()

    def testGetStringResourceFileWithoutStringTable(self):
        """Tests the _GetStringResourceFile function without a string table."""
        test_extractor = self._CreateExtractor(
            system32_files={
                "nomui.dll": _CreateMUIReferenceFile("en-US"),
                "version.dll": test_lib.CreateVersionFile((1, 0, 0, 0)),
            }
        )

        for name in ("nomui.dll", "version.dll"):
            windows_path = f"C:\\Windows\\System32\\{name:s}"

            with self.assertLogs(level="WARNING") as log_context:
                windows_resource_file = test_extractor._GetStringResourceFile(
                    windows_path
                )

            self.assertIsNone(windows_resource_file)
            self.assertEqual(
                log_context.output,
                [
                    "WARNING:root:String table resource missing from resource "
                    f"file: {windows_path:s}"
                ],
            )

    def testGetSystemRoot(self):
        """Tests the _GetSystemRoot function."""
        test_extractor = self._CreateExtractor(
            current_version_values=[
                (
                    "SystemRoot",
                    test_lib.REG_SZ,
                    test_lib.EncodeRegistryString("C:\\Other"),
                )
            ]
        )
        self.assertEqual(test_extractor._GetSystemRoot(), "C:\\Other")

    def testGetSystemRootWithoutValue(self):
        """Tests the _GetSystemRoot function without a SystemRoot value."""
        test_extractor = self._CreateExtractor()
        self.assertEqual(test_extractor._GetSystemRoot(), "C:\\Windows")

    def testCollectShellFoldersWithUnreadableRegistryFile(self):
        """Tests reading a SOFTWARE Registry file that is missing or unsupported."""
        test_lib.CreateWindowsDirectory(self._temporary_path)
        path = os.path.join(
            self._temporary_path, "Windows", "System32", "config", "SOFTWARE"
        )

        os.remove(path)

        for data in (None, b"regf"):
            if data is not None:
                with open(path, "wb") as file_object:
                    file_object.write(data)

            test_extractor = extractor.WindowsShellExtractor()
            self.assertTrue(test_extractor.ScanForWindowsVolume(self._temporary_path))

            self.assertEqual(list(test_extractor.CollectShellFolders()), [])
            self.assertEqual(test_extractor._GetSystemRoot(), "C:\\Windows")

    def testGetWindowsVersionWindows9x(self):
        """Tests the _GetWindowsVersion function with kernel32.dll."""
        test_extractor = self._CreateExtractor(
            system32_files={
                "kernel32.dll": test_lib.CreateVersionFile((4, 10, 0, 1998))
            }
        )
        self.assertEqual(test_extractor._GetWindowsVersion(), "4.10.0.1998")

    def testGetWindowsVersionWindowsMe(self):
        """Tests the _GetWindowsVersion function with System\\kernel32.dll."""
        test_extractor = self._CreateExtractor()
        self.assertIsNone(test_extractor._GetWindowsVersion())

        system_path = os.path.join(self._temporary_path, "Windows", "System")
        os.mkdir(system_path)
        with open(os.path.join(system_path, "kernel32.dll"), "wb") as file_object:
            file_object.write(test_lib.CreateVersionFile((4, 90, 0, 3000)))

        self.assertEqual(test_extractor._GetWindowsVersion(), "4.90.0.3000")

    def testOpenWindowsResourceFileByPathSpec(self):
        """Tests the _OpenWindowsResourceFileByPathSpec function."""
        test_extractor = self._CreateExtractor(
            system32_files={"test.dll": test_lib.CreateVersionFile((1, 2, 3, 4))}
        )
        file_path = os.path.join(
            self._temporary_path, "Windows", "System32", "test.dll"
        )
        path_spec = path_spec_factory.Factory.NewPathSpec(
            dfvfs_definitions.TYPE_INDICATOR_OS, location=file_path
        )
        test_extractor._path_resolver = TestPathResolver(test_extractor._path_resolver)

        with self.assertLogs(level="WARNING") as log_context:
            windows_resource_file = test_extractor._OpenWindowsResourceFileByPathSpec(
                path_spec
            )

        self.assertEqual(
            log_context.output, ["WARNING:root:Unable to retrieve Windows path."]
        )
        self.assertIsNone(windows_resource_file.windows_path)
        self.assertEqual(windows_resource_file.file_version, "1.2.3.4")
        windows_resource_file.Close()

    def testOpenWindowsResourceFileByPathSpecOpenError(self):
        """Tests the _OpenWindowsResourceFileByPathSpec function on errors."""
        test_extractor = self._CreateExtractor()
        test_extractor._path_resolver = TestPathResolver(test_extractor._path_resolver)
        path_spec = TestPathSpec()

        resolver_helper = TestResolverHelper()
        dfvfs_manager.ResolverHelperManager.RegisterHelper(resolver_helper)
        self.addCleanup(
            dfvfs_manager.ResolverHelperManager.DeregisterHelper, resolver_helper
        )

        with self.assertLogs(level="WARNING") as log_context:
            windows_resource_file = test_extractor._OpenWindowsResourceFileByPathSpec(
                path_spec
            )

        self.assertIsNone(windows_resource_file)
        self.assertEqual(
            log_context.output,
            [
                "WARNING:root:Unable to retrieve Windows path.",
                "WARNING:root:Unable to open: type: WINSHLRC_TEST\n with error: "
                "Test error.",
            ],
        )

    def testScanForWindowsVolumeWithoutWindowsDirectory(self):
        """Tests the ScanForWindowsVolume function without Windows directory."""
        test_extractor = extractor.WindowsShellExtractor()

        result = test_extractor.ScanForWindowsVolume(self._temporary_path)
        self.assertFalse(result)
        self.assertIsNone(test_extractor._registry)

    def testScanForWindowsVolumeOnMissingSource(self):
        """Tests the ScanForWindowsVolume function on a missing source."""
        test_extractor = extractor.WindowsShellExtractor()
        path = os.path.join(self._temporary_path, "missing")

        with self.assertRaises(dfvfs_errors.ScannerError):
            test_extractor.ScanForWindowsVolume(path)

        self.assertIsNone(test_extractor._registry)


if __name__ == "__main__":
    unittest.main()
