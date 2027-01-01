#!/usr/bin/env python3
"""Tests for the Windows Registry volume scanner."""

import gc
import io
import os
import unittest
import warnings

from dfvfs.helpers import command_line as dfvfs_command_line
from dfvfs.helpers import volume_scanner as dfvfs_volume_scanner
from dfvfs.lib import errors as dfvfs_errors

from winshlrc import volume_scanner

from tests import test_lib


class TestMediator(volume_scanner.WindowsRegistryVolumeScannerMediator):
    """Volume scanner mediator that records the usernames for testing.

    Attributes:
      usernames (list[list[str]]): usernames per call of GetUsername.
    """

    def __init__(self, username=None):
        """Initializes a mediator.

        Args:
          username (Optional[str]): username to select, where None represents that
              the user aborts.
        """
        super().__init__()
        self._username = username
        self.usernames = []

    def GetUsername(self, usernames):
        """Retrieves a username.

        Args:
          usernames (list[str]): usernames.

        Returns:
          str: username.

        Raises:
          KeyboardInterrupt: if the user aborts.
        """
        self.usernames.append(sorted(usernames))
        if self._username is None:
            raise KeyboardInterrupt

        return self._username


class TestInputReader:
    """Input reader for testing."""

    def __init__(self, inputs):
        """Initializes an input reader.

        Args:
          inputs (list[str|BaseException]): input strings or errors to raise.
        """
        super().__init__()
        self._inputs = list(inputs)

    def Read(self):
        """Reads a string from the input.

        Returns:
          str: input string.

        Raises:
          BaseException: if the input is an error.
        """
        value = self._inputs.pop(0)
        if isinstance(value, BaseException):
            raise value

        return value


class TestOutputWriter:
    """Output writer for testing."""

    def __init__(self):
        """Initializes an output writer."""
        super().__init__()
        self._output = io.StringIO()

    def Write(self, string):
        """Writes a string to the output.

        Args:
          string (str): output.
        """
        self._output.write(string)

    def GetOutput(self):
        """Retrieves the output.

        Returns:
          str: output.
        """
        return self._output.getvalue()


class VolumeScannerOptionsTest(test_lib.BaseTestCase):
    """Tests for the volume scanner options."""

    def testInitialize(self):
        """Tests the __init__ function."""
        options = volume_scanner.VolumeScannerOptions()

        self.assertIsNone(options.username)
        self.assertEqual(options.partitions, [])


class SingleFileWindowsRegistryFileReaderTest(test_lib.BaseTestCase):
    """Tests for the single file Windows Registry file reader."""

    def testOpen(self):
        """Tests the Open function."""
        root_key = test_lib.TestRegistryKey({"Test": test_lib.TestRegistryKey()})
        with test_lib.TempDirectory() as temporary_directory:
            path = os.path.join(temporary_directory, "SYSTEM")
            with open(path, "wb") as file_object:
                file_object.write(test_lib.CreateREGFFile(root_key))

            file_reader = volume_scanner.SingleFileWindowsRegistryFileReader(path)
            registry_file = file_reader.Open("C:\\bogus")

            key_names = [key.name for key in registry_file.GetRootKey().GetSubkeys()]
            registry_file.Close()

        self.assertEqual(key_names, ["Test"])

    def testOpenUnsupportedFile(self):
        """Tests the Open function on files that are not Registry files."""
        with test_lib.TempDirectory() as temporary_directory:
            path = os.path.join(temporary_directory, "SYSTEM")
            # Data without a REGF signature is read as a CREG file.
            for data in (b"regf", b"CREG", b"bogus data"):
                with open(path, "wb") as file_object:
                    file_object.write(data)

                file_reader = volume_scanner.SingleFileWindowsRegistryFileReader(path)
                self.assertIsNone(file_reader.Open("C:\\bogus"))

    def testOpenClosesUnsupportedFile(self):
        """Tests that the Open function closes a file it cannot read."""
        with test_lib.TempDirectory() as temporary_directory:
            path = os.path.join(temporary_directory, "SYSTEM")
            with open(path, "wb") as file_object:
                file_object.write(b"regf")

            file_reader = volume_scanner.SingleFileWindowsRegistryFileReader(path)

            # A file object that is not closed emits a ResourceWarning, which
            # contains the representation of the path.
            with warnings.catch_warnings(record=True) as warning_messages:
                warnings.simplefilter("always", ResourceWarning)
                self.assertIsNone(file_reader.Open("C:\\bogus"))
                gc.collect()

        unclosed_files = [
            message
            for message in warning_messages
            if message.category is ResourceWarning
            and repr(path) in str(message.message)
        ]
        self.assertEqual(unclosed_files, [])

    def testOpenMissingFile(self):
        """Tests the Open function on a missing file."""
        with test_lib.TempDirectory() as temporary_directory:
            path = os.path.join(temporary_directory, "missing")
            file_reader = volume_scanner.SingleFileWindowsRegistryFileReader(path)

            with self.assertRaises(FileNotFoundError):
                file_reader.Open("C:\\bogus")


class WindowsRegistryVolumeScannerTest(test_lib.BaseTestCase):
    """Tests for the Windows Registry volume scanner."""

    # pylint: disable=protected-access

    def setUp(self):
        """Makes preparations before running an individual test."""
        self._temporary_path = self._CreateTempDirectory()

    def _CreateVolume(self, users_directory="Users", usernames=()):
        """Creates a test Windows volume.

        Args:
          users_directory (Optional[str]): name of the user profiles directory.
          usernames (Optional[tuple[str]]): names of the user profiles.
        """
        test_lib.CreateWindowsDirectory(self._temporary_path)

        if usernames:
            users_path = os.path.join(self._temporary_path, users_directory)
            os.mkdir(users_path)
            for username in usernames:
                os.mkdir(os.path.join(users_path, username))

            # A file is not a user profile.
            with open(os.path.join(users_path, "desktop.ini"), "wb"):
                pass

    def _Scan(self, options=None, mediator=None):
        """Scans the test volume.

        Args:
          options (Optional[VolumeScannerOptions]): volume scanner options.
          mediator (Optional[VolumeScannerMediator]): volume scanner mediator.

        Returns:
          WindowsRegistryVolumeScanner: volume scanner.
        """
        scanner = volume_scanner.WindowsRegistryVolumeScanner(mediator=mediator)
        result = scanner.ScanForWindowsVolume(self._temporary_path, options=options)

        self.assertTrue(result)
        self.assertFalse(scanner.IsSingleFileRegistry())

        return scanner

    def _GetUserProfilePath(self, scanner):
        """Retrieves the location that %UserProfile% resolves to.

        Args:
          scanner (WindowsRegistryVolumeScanner): volume scanner.

        Returns:
          str: path relative to the test volume or None if not available.
        """
        path_spec = scanner._path_resolver.ResolvePath("%UserProfile%")
        if not path_spec:
            return None

        return os.path.relpath(path_spec.location, self._temporary_path)

    def testScanForWindowsVolume(self):
        """Tests the ScanForWindowsVolume function."""
        self._CreateVolume()

        scanner = self._Scan()

        registry_key = scanner.registry.GetKeyByPath(
            "HKEY_LOCAL_MACHINE\\Software\\Classes"
        )
        self.assertEqual(registry_key.name, "Classes")
        self.assertIsNone(self._GetUserProfilePath(scanner))

    def testScanForWindowsVolumeWithSingleUser(self):
        """Tests the ScanForWindowsVolume function with a single user."""
        self._CreateVolume(usernames=("alice",))

        scanner = self._Scan()

        self.assertEqual(
            self._GetUserProfilePath(scanner), os.path.join("Users", "alice")
        )

    def testScanForWindowsVolumeOnSingleFile(self):
        """Tests the ScanForWindowsVolume function on a Registry file."""
        self._CreateVolume()
        path = os.path.join(
            self._temporary_path, "Windows", "System32", "config", "SOFTWARE"
        )

        scanner = volume_scanner.WindowsRegistryVolumeScanner()
        result = scanner.ScanForWindowsVolume(path)

        self.assertTrue(result)
        self.assertTrue(scanner.IsSingleFileRegistry())

        registry_key = scanner.registry.GetKeyByPath(
            "HKEY_LOCAL_MACHINE\\Software\\Classes"
        )
        self.assertEqual(registry_key.name, "Classes")

    def testScanForWindowsVolumeWithoutWindowsDirectory(self):
        """Tests the ScanForWindowsVolume function without Windows directory."""
        scanner = volume_scanner.WindowsRegistryVolumeScanner()
        result = scanner.ScanForWindowsVolume(self._temporary_path)

        self.assertFalse(result)
        self.assertFalse(scanner.IsSingleFileRegistry())
        self.assertIsNone(scanner.registry)

    def testScanForWindowsVolumeOnMissingSource(self):
        """Tests the ScanForWindowsVolume function on a missing source."""
        scanner = volume_scanner.WindowsRegistryVolumeScanner()
        path = os.path.join(self._temporary_path, "missing")

        with self.assertRaises(dfvfs_errors.ScannerError):
            scanner.ScanForWindowsVolume(path)

        self.assertFalse(scanner.IsSingleFileRegistry())
        self.assertIsNone(scanner.registry)

    def testGetUsernameWithoutUsers(self):
        """Tests the _GetUsername function without user profiles."""
        self._CreateVolume()
        scanner = self._Scan()

        self.assertIsNone(scanner._GetUsername(None))

    def testGetUsernameWithOptions(self):
        """Tests the _GetUsername function with options."""
        self._CreateVolume(
            users_directory="Documents and Settings", usernames=("alice", "bob")
        )
        options = volume_scanner.VolumeScannerOptions()
        options.username = "bob"

        scanner = self._Scan(options=options)

        self.assertEqual(
            self._GetUserProfilePath(scanner),
            os.path.join("Documents and Settings", "bob"),
        )
        self.assertEqual(scanner._GetUsername(options), "bob")

        options.username = ["none"]
        self.assertIsNone(scanner._GetUsername(options))

    def testGetUsernameWithMediator(self):
        """Tests the _GetUsername function with a mediator."""
        self._CreateVolume(usernames=("alice", "bob"))
        mediator = TestMediator(username="alice")
        options = volume_scanner.VolumeScannerOptions()
        options.username = "carol"

        scanner = self._Scan(options=options, mediator=mediator)

        self.assertEqual(
            self._GetUserProfilePath(scanner), os.path.join("Users", "alice")
        )
        self.assertEqual(mediator.usernames, [["alice", "bob"]])

        # Options of dfVFS have no username.
        username = scanner._GetUsername(dfvfs_volume_scanner.VolumeScannerOptions())
        self.assertEqual(username, "alice")
        self.assertEqual(len(mediator.usernames), 2)

    def testGetUsernameWithoutMediator(self):
        """Tests the _GetUsername function without a mediator."""
        self._CreateVolume(usernames=("alice", "bob"))
        scanner = volume_scanner.WindowsRegistryVolumeScanner()

        with self.assertRaises(dfvfs_errors.ScannerError):
            scanner.ScanForWindowsVolume(self._temporary_path)

        self.assertIsNone(scanner.registry)

    def testGetUsernameAbort(self):
        """Tests the _GetUsername function when the user aborts."""
        self._CreateVolume(usernames=("alice", "bob"))
        scanner = volume_scanner.WindowsRegistryVolumeScanner(mediator=TestMediator())

        with self.assertRaises(dfvfs_errors.UserAbort):
            scanner.ScanForWindowsVolume(self._temporary_path)

        self.assertIsNone(scanner.registry)


class WindowsRegistryVolumeScannerMediatorTest(test_lib.BaseTestCase):
    """Tests for the Windows Registry volume scanner mediator."""

    # pylint: disable=protected-access

    def _CreateMediator(self, inputs=()):
        """Creates a mediator with test input and output.

        Args:
          inputs (Optional[list[str|BaseException]]): input strings or errors to
              raise.

        Returns:
          tuple[WindowsRegistryVolumeScannerMediator, TestOutputWriter]: mediator
              and output writer.
        """
        output_writer = TestOutputWriter()
        mediator = volume_scanner.WindowsRegistryVolumeScannerMediator(
            input_reader=TestInputReader(inputs), output_writer=output_writer
        )
        self.assertIsInstance(mediator, dfvfs_command_line.CLIVolumeScannerMediator)

        return mediator, output_writer

    def testGetUsername(self):
        """Tests the GetUsername function."""
        mediator, output_writer = self._CreateMediator(
            inputs=["carol", ValueError(), " bob \n"]
        )

        username = mediator.GetUsername(["alice", "bob"])

        self.assertEqual(username, "bob")
        output = output_writer.GetOutput()
        self.assertEqual(output.count("Username: "), 3)
        self.assertEqual(output.count("Unsupported username"), 2)

    def testGetUsernameAbort(self):
        """Tests the GetUsername function when the user presses Ctrl^C."""
        mediator, output_writer = self._CreateMediator(inputs=[KeyboardInterrupt()])

        with self.assertRaises(KeyboardInterrupt):
            mediator.GetUsername(["alice"])

        self.assertNotIn("Unsupported username", output_writer.GetOutput())

    def testPrintUsernames(self):
        """Tests the _PrintUsernames function."""
        mediator, output_writer = self._CreateMediator()

        mediator._PrintUsernames(["bob", "Carol", "alice"])

        lines = output_writer.GetOutput().split("\n")
        self.assertEqual(lines[0], "The following usernames were found:")

        rows = [line.split() for line in lines if "C:\\Users\\" in line]
        self.assertEqual(
            rows,
            [
                ["alice", "C:\\Users\\alice"],
                ["bob", "C:\\Users\\bob"],
                ["Carol", "C:\\Users\\Carol"],
            ],
        )


if __name__ == "__main__":
    unittest.main()
