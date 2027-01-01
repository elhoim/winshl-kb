#!/usr/bin/env python3
"""Tests for the Windows Resource (WRC) file class."""

import io
import unittest

from winshlrc import resource_file

from tests import test_lib


class TestWrcResource:
    """Windows Resource Compiler (WRC) resource for testing.

    Attributes:
      items (list[TestWrcResourceItem]): resources items.
    """

    def __init__(self):
        """Initializes a resource."""
        super().__init__()
        self.items = []

    # pylint: disable=invalid-name

    def get_number_of_items(self):
        """Retrieves the number of resource items.

        Returns:
          int: number of resource items.
        """
        return len(self.items)

    def get_item_by_index(self, index):
        """Retrieves a specific resource item.

        Args:
          index (int): index.

        Returns:
          TestWrcResourceItem: resource item.
        """
        return self.items[index]


class TestWrcResourceItem:
    """Windows Resource Compiler (WRC) resource item for testing.

    Attributes:
      identifier (int]): identifier.
      sub_items (list[TestWrcResourceItem]): resources sub items.
    """

    def __init__(self, identifier):
        """Initializes a resource item.

        Args:
          identifier (int]): identifier.
        """
        super().__init__()
        self.identifier = identifier
        self.resource_data = None
        self.sub_items = []

    # pylint: disable=invalid-name

    def get_number_of_sub_items(self):
        """Retrieves the number of resource sub items.

        Returns:
          int: number of resource sub items.
        """
        return len(self.sub_items)

    def get_sub_item_by_index(self, index):
        """Retrieves a specific resource sub item.

        Args:
          index (int): index.

        Returns:
          TestWrcResourceItem: resource item.
        """
        return self.sub_items[index]

    def read(self):
        """Reads the resource data.

        Returns:
          bytes: resource data.
        """
        return self.resource_data


class TestWrcStream:
    """Windows Resource Compiler (WRC) stream for testing.

    Attributes:
      resources (dict[int|str, object]): resources per identifier.
    """

    def __init__(self):
        """Initializes a stream."""
        super().__init__()
        self.resources = {}

    # pylint: disable=invalid-name

    def get_resource_by_identifier(self, identifier):
        """Retrieves a specific resource by identifier.

        Args:
          identifier (int): identifier.

        Returns:
          object: resource or None.
        """
        return self.resources.get(identifier)

    def get_resource_by_name(self, name):
        """Retrieves a specific resource by name.

        Args:
          name (str): name.

        Returns:
          object: resource or None.
        """
        return self.resources.get(name)


class TestFailingWrcStream(TestWrcStream):
    """Windows Resource Compiler (WRC) stream that fails for testing."""

    # pylint: disable=invalid-name

    def get_resource_by_identifier(self, identifier):
        """Fails to retrieve a specific resource by identifier.

        Args:
          identifier (int): identifier.

        Raises:
          OSError: always.
        """
        raise OSError(f"unable to retrieve resource: {identifier:d}")


class WindowsResourceFileTest(test_lib.BaseTestCase):
    """Tests for the Windows Resource file object."""

    # pylint: disable=protected-access

    _VERSION_INFORMATION_RESOURCE_DATA = bytes(
        bytearray(
            [
                0xFC,
                0x02,
                0x34,
                0x00,
                0x00,
                0x00,
                0x56,
                0x00,
                0x53,
                0x00,
                0x5F,
                0x00,
                0x56,
                0x00,
                0x45,
                0x00,
                0x52,
                0x00,
                0x53,
                0x00,
                0x49,
                0x00,
                0x4F,
                0x00,
                0x4E,
                0x00,
                0x5F,
                0x00,
                0x49,
                0x00,
                0x4E,
                0x00,
                0x46,
                0x00,
                0x4F,
                0x00,
                0x00,
                0x00,
                0x00,
                0x00,
                0xBD,
                0x04,
                0xEF,
                0xFE,
                0x00,
                0x00,
                0x01,
                0x00,
                0x00,
                0x00,
                0x00,
                0x00,
                0x00,
                0x00,
                0x00,
                0x00,
                0x00,
                0x00,
                0x02,
                0x00,
                0x00,
                0x00,
                0x00,
                0x00,
                0x3F,
                0x00,
                0x00,
                0x00,
                0x00,
                0x00,
                0x00,
                0x00,
                0x04,
                0x00,
                0x00,
                0x00,
                0x02,
                0x00,
                0x00,
                0x00,
                0x00,
                0x00,
                0x00,
                0x00,
                0x00,
                0x00,
                0x00,
                0x00,
                0x00,
                0x00,
                0x00,
                0x00,
                0x5C,
                0x02,
                0x00,
                0x00,
                0x01,
                0x00,
                0x53,
                0x00,
                0x74,
                0x00,
                0x72,
                0x00,
                0x69,
                0x00,
                0x6E,
                0x00,
                0x67,
                0x00,
                0x46,
                0x00,
                0x69,
                0x00,
                0x6C,
                0x00,
                0x65,
                0x00,
                0x49,
                0x00,
                0x6E,
                0x00,
                0x66,
                0x00,
                0x6F,
                0x00,
                0x00,
                0x00,
                0x38,
                0x02,
                0x00,
                0x00,
                0x01,
                0x00,
                0x30,
                0x00,
                0x34,
                0x00,
                0x30,
                0x00,
                0x39,
                0x00,
                0x30,
                0x00,
                0x34,
                0x00,
                0x65,
                0x00,
                0x34,
                0x00,
                0x00,
                0x00,
                0x2A,
                0x00,
                0x09,
                0x00,
                0x01,
                0x00,
                0x43,
                0x00,
                0x6F,
                0x00,
                0x6D,
                0x00,
                0x6D,
                0x00,
                0x65,
                0x00,
                0x6E,
                0x00,
                0x74,
                0x00,
                0x73,
                0x00,
                0x00,
                0x00,
                0x43,
                0x00,
                0x6F,
                0x00,
                0x6D,
                0x00,
                0x6D,
                0x00,
                0x65,
                0x00,
                0x6E,
                0x00,
                0x74,
                0x00,
                0x73,
                0x00,
                0x00,
                0x00,
                0x00,
                0x00,
                0x5E,
                0x00,
                0x1B,
                0x00,
                0x01,
                0x00,
                0x46,
                0x00,
                0x69,
                0x00,
                0x6C,
                0x00,
                0x65,
                0x00,
                0x44,
                0x00,
                0x65,
                0x00,
                0x73,
                0x00,
                0x63,
                0x00,
                0x72,
                0x00,
                0x69,
                0x00,
                0x70,
                0x00,
                0x74,
                0x00,
                0x69,
                0x00,
                0x6F,
                0x00,
                0x6E,
                0x00,
                0x00,
                0x00,
                0x00,
                0x00,
                0x57,
                0x00,
                0x69,
                0x00,
                0x6E,
                0x00,
                0x64,
                0x00,
                0x6F,
                0x00,
                0x77,
                0x00,
                0x73,
                0x00,
                0x20,
                0x00,
                0x52,
                0x00,
                0x65,
                0x00,
                0x73,
                0x00,
                0x6F,
                0x00,
                0x75,
                0x00,
                0x72,
                0x00,
                0x63,
                0x00,
                0x65,
                0x00,
                0x20,
                0x00,
                0x74,
                0x00,
                0x65,
                0x00,
                0x73,
                0x00,
                0x74,
                0x00,
                0x20,
                0x00,
                0x66,
                0x00,
                0x69,
                0x00,
                0x6C,
                0x00,
                0x65,
                0x00,
                0x00,
                0x00,
                0x00,
                0x00,
                0x2C,
                0x00,
                0x06,
                0x00,
                0x01,
                0x00,
                0x46,
                0x00,
                0x69,
                0x00,
                0x6C,
                0x00,
                0x65,
                0x00,
                0x56,
                0x00,
                0x65,
                0x00,
                0x72,
                0x00,
                0x73,
                0x00,
                0x69,
                0x00,
                0x6F,
                0x00,
                0x6E,
                0x00,
                0x00,
                0x00,
                0x00,
                0x00,
                0x31,
                0x00,
                0x2E,
                0x00,
                0x30,
                0x00,
                0x2E,
                0x00,
                0x30,
                0x00,
                0x00,
                0x00,
                0x3A,
                0x00,
                0x0D,
                0x00,
                0x01,
                0x00,
                0x49,
                0x00,
                0x6E,
                0x00,
                0x74,
                0x00,
                0x65,
                0x00,
                0x72,
                0x00,
                0x6E,
                0x00,
                0x61,
                0x00,
                0x6C,
                0x00,
                0x4E,
                0x00,
                0x61,
                0x00,
                0x6D,
                0x00,
                0x65,
                0x00,
                0x00,
                0x00,
                0x77,
                0x00,
                0x72,
                0x00,
                0x63,
                0x00,
                0x5F,
                0x00,
                0x74,
                0x00,
                0x65,
                0x00,
                0x73,
                0x00,
                0x74,
                0x00,
                0x2E,
                0x00,
                0x64,
                0x00,
                0x6C,
                0x00,
                0x6C,
                0x00,
                0x00,
                0x00,
                0x00,
                0x00,
                0x84,
                0x00,
                0x30,
                0x00,
                0x01,
                0x00,
                0x4C,
                0x00,
                0x65,
                0x00,
                0x67,
                0x00,
                0x61,
                0x00,
                0x6C,
                0x00,
                0x43,
                0x00,
                0x6F,
                0x00,
                0x70,
                0x00,
                0x79,
                0x00,
                0x72,
                0x00,
                0x69,
                0x00,
                0x67,
                0x00,
                0x68,
                0x00,
                0x74,
                0x00,
                0x00,
                0x00,
                0x28,
                0x00,
                0x43,
                0x00,
                0x29,
                0x00,
                0x20,
                0x00,
                0x32,
                0x00,
                0x30,
                0x00,
                0x31,
                0x00,
                0x37,
                0x00,
                0x2C,
                0x00,
                0x20,
                0x00,
                0x4A,
                0x00,
                0x6F,
                0x00,
                0x61,
                0x00,
                0x63,
                0x00,
                0x68,
                0x00,
                0x69,
                0x00,
                0x6D,
                0x00,
                0x20,
                0x00,
                0x4D,
                0x00,
                0x65,
                0x00,
                0x74,
                0x00,
                0x7A,
                0x00,
                0x20,
                0x00,
                0x3C,
                0x00,
                0x6A,
                0x00,
                0x6F,
                0x00,
                0x61,
                0x00,
                0x63,
                0x00,
                0x68,
                0x00,
                0x69,
                0x00,
                0x6D,
                0x00,
                0x2E,
                0x00,
                0x6D,
                0x00,
                0x65,
                0x00,
                0x74,
                0x00,
                0x7A,
                0x00,
                0x40,
                0x00,
                0x67,
                0x00,
                0x6D,
                0x00,
                0x61,
                0x00,
                0x69,
                0x00,
                0x6C,
                0x00,
                0x2E,
                0x00,
                0x63,
                0x00,
                0x6F,
                0x00,
                0x6D,
                0x00,
                0x3E,
                0x00,
                0x00,
                0x00,
                0x42,
                0x00,
                0x0D,
                0x00,
                0x01,
                0x00,
                0x4F,
                0x00,
                0x72,
                0x00,
                0x69,
                0x00,
                0x67,
                0x00,
                0x69,
                0x00,
                0x6E,
                0x00,
                0x61,
                0x00,
                0x6C,
                0x00,
                0x46,
                0x00,
                0x69,
                0x00,
                0x6C,
                0x00,
                0x65,
                0x00,
                0x6E,
                0x00,
                0x61,
                0x00,
                0x6D,
                0x00,
                0x65,
                0x00,
                0x00,
                0x00,
                0x77,
                0x00,
                0x72,
                0x00,
                0x63,
                0x00,
                0x5F,
                0x00,
                0x74,
                0x00,
                0x65,
                0x00,
                0x73,
                0x00,
                0x74,
                0x00,
                0x2E,
                0x00,
                0x64,
                0x00,
                0x6C,
                0x00,
                0x6C,
                0x00,
                0x00,
                0x00,
                0x00,
                0x00,
                0x32,
                0x00,
                0x09,
                0x00,
                0x01,
                0x00,
                0x50,
                0x00,
                0x72,
                0x00,
                0x6F,
                0x00,
                0x64,
                0x00,
                0x75,
                0x00,
                0x63,
                0x00,
                0x74,
                0x00,
                0x4E,
                0x00,
                0x61,
                0x00,
                0x6D,
                0x00,
                0x65,
                0x00,
                0x00,
                0x00,
                0x00,
                0x00,
                0x77,
                0x00,
                0x72,
                0x00,
                0x63,
                0x00,
                0x5F,
                0x00,
                0x74,
                0x00,
                0x65,
                0x00,
                0x73,
                0x00,
                0x74,
                0x00,
                0x00,
                0x00,
                0x00,
                0x00,
                0x30,
                0x00,
                0x06,
                0x00,
                0x01,
                0x00,
                0x50,
                0x00,
                0x72,
                0x00,
                0x6F,
                0x00,
                0x64,
                0x00,
                0x75,
                0x00,
                0x63,
                0x00,
                0x74,
                0x00,
                0x56,
                0x00,
                0x65,
                0x00,
                0x72,
                0x00,
                0x73,
                0x00,
                0x69,
                0x00,
                0x6F,
                0x00,
                0x6E,
                0x00,
                0x00,
                0x00,
                0x31,
                0x00,
                0x2E,
                0x00,
                0x30,
                0x00,
                0x2E,
                0x00,
                0x30,
                0x00,
                0x00,
                0x00,
                0x44,
                0x00,
                0x00,
                0x00,
                0x01,
                0x00,
                0x56,
                0x00,
                0x61,
                0x00,
                0x72,
                0x00,
                0x46,
                0x00,
                0x69,
                0x00,
                0x6C,
                0x00,
                0x65,
                0x00,
                0x49,
                0x00,
                0x6E,
                0x00,
                0x66,
                0x00,
                0x6F,
                0x00,
                0x00,
                0x00,
                0x00,
                0x00,
                0x24,
                0x00,
                0x04,
                0x00,
                0x00,
                0x00,
                0x54,
                0x00,
                0x72,
                0x00,
                0x61,
                0x00,
                0x6E,
                0x00,
                0x73,
                0x00,
                0x6C,
                0x00,
                0x61,
                0x00,
                0x74,
                0x00,
                0x69,
                0x00,
                0x6F,
                0x00,
                0x6E,
                0x00,
                0x00,
                0x00,
                0x00,
                0x00,
                0x09,
                0x04,
                0xE4,
                0x04,
            ]
        )
    )

    def _OpenTestResourceFile(self, resources, **kwargs):
        """Opens a Windows Resource file created from resource data.

        Args:
          resources (dict[int|str, dict[int, dict[int, bytes]]]): resource data
              per language identifier, per item identifier, per type.
          kwargs (dict[str, object]): keyword arguments of WindowsResourceFile.

        Returns:
          WindowsResourceFile: Windows Resource file.
        """
        windows_resource_file = resource_file.WindowsResourceFile(
            "C:\\Windows\\System32\\test.dll", **kwargs
        )
        file_object = io.BytesIO(test_lib.CreatePEFile(resources))
        windows_resource_file.OpenFileObject(file_object)
        self.addCleanup(windows_resource_file.Close)

        return windows_resource_file

    def testGetVersionInformationNoWrc(self):
        """Tests the _GetVersionInformation function."""
        test_file_path = self._GetTestFilePath(["nowrc_test.dll"])
        self._SkipIfPathNotExists(test_file_path)

        windows_resource_file = resource_file.WindowsResourceFile(
            "C:\\Windows\\System32\\nowrc_test.dll"
        )

        with open(test_file_path, "rb") as file_object:
            windows_resource_file.OpenFileObject(file_object)

            try:
                resource = windows_resource_file._GetVersionInformation()
                self.assertIsNone(resource)

            finally:
                windows_resource_file.Close()

    def testGetVersionInformationWrc(self):
        """Tests the _GetVersionInformation function."""
        test_file_path = self._GetTestFilePath(["wrc_test.dll"])
        self._SkipIfPathNotExists(test_file_path)

        windows_resource_file = resource_file.WindowsResourceFile(
            "C:\\Windows\\System32\\wrc_test.dll"
        )

        with open(test_file_path, "rb") as file_object:
            windows_resource_file.OpenFileObject(file_object)

            windows_resource_file._GetVersionInformation()

            self.assertEqual(windows_resource_file.file_version, "1.0.0.0")
            self.assertEqual(windows_resource_file.product_version, "1.0.0.0")

            windows_resource_file.Close()

        windows_resource_file = resource_file.WindowsResourceFile(
            "C:\\Windows\\System32\\test.dll"
        )

        # Test with an empty WRC stream.
        wrc_stream = TestWrcStream()
        windows_resource_file._wrc_stream = wrc_stream

        windows_resource_file._GetVersionInformation()
        self.assertIsNone(windows_resource_file.file_version)
        self.assertIsNone(windows_resource_file.product_version)

        # Test with empty version information.
        wrc_resource = TestWrcResource()
        wrc_stream.resources[0x10] = wrc_resource

        wrc_resource_item = TestWrcResourceItem(1)
        wrc_resource.items.append(wrc_resource_item)

        wrc_resource_sub_item = TestWrcResourceItem(0x409)
        wrc_resource_item.sub_items.append(wrc_resource_sub_item)

        wrc_resource_sub_item.resource_data = self._VERSION_INFORMATION_RESOURCE_DATA

        windows_resource_file._GetVersionInformation()
        self.assertEqual(windows_resource_file.file_version, "0.0.0.0")
        self.assertEqual(windows_resource_file.product_version, "2.0.0.0")

    def testFileVersionProperty(self):
        """Tests the file_version property."""
        test_file_path = self._GetTestFilePath(["wrc_test.dll"])
        self._SkipIfPathNotExists(test_file_path)

        windows_resource_file = resource_file.WindowsResourceFile(
            "C:\\Windows\\System32\\wrc_test.dll"
        )

        with open(test_file_path, "rb") as file_object:
            windows_resource_file.OpenFileObject(file_object)

            self.assertEqual(windows_resource_file.file_version, "1.0.0.0")

            windows_resource_file.Close()

    def testGetVersionInformationResourceNoWrc(self):
        """Tests the _GetVersionInformationResource function."""
        test_file_path = self._GetTestFilePath(["nowrc_test.dll"])
        self._SkipIfPathNotExists(test_file_path)

        windows_resource_file = resource_file.WindowsResourceFile(
            "C:\\Windows\\System32\\nowrc_test.dll"
        )

        with open(test_file_path, "rb") as file_object:
            windows_resource_file.OpenFileObject(file_object)

            version_information_resource = (
                windows_resource_file._GetVersionInformationResource()
            )

            self.assertIsNone(version_information_resource)

            windows_resource_file.Close()

    def testGetVersionInformationResourceWrc(self):
        """Tests the _GetVersionInformationResource function."""
        test_file_path = self._GetTestFilePath(["wrc_test.dll"])
        self._SkipIfPathNotExists(test_file_path)

        windows_resource_file = resource_file.WindowsResourceFile(
            "C:\\Windows\\System32\\wrc_test.dll"
        )

        with open(test_file_path, "rb") as file_object:
            windows_resource_file.OpenFileObject(file_object)

            version_information_resource = (
                windows_resource_file._GetVersionInformationResource()
            )

            self.assertIsNotNone(version_information_resource)

            windows_resource_file.Close()

    def testProductVersionProperty(self):
        """Tests the product_version property."""
        test_file_path = self._GetTestFilePath(["wrc_test.dll"])
        self._SkipIfPathNotExists(test_file_path)

        windows_resource_file = resource_file.WindowsResourceFile(
            "C:\\Windows\\System32\\wrc_test.dll"
        )

        with open(test_file_path, "rb") as file_object:
            windows_resource_file.OpenFileObject(file_object)

            self.assertEqual(windows_resource_file.product_version, "1.0.0.0")

            windows_resource_file.Close()

    def testGetVersionInformationMismatch(self):
        """Tests the _GetVersionInformation function on differing versions."""
        resource_data = test_lib.CreateVersionInformationData(
            (10, 1, 19041, 65535), (10, 2, 300, 4)
        )
        windows_resource_file = self._OpenTestResourceFile(
            {16: {1: {1033: resource_data}}}
        )

        with self.assertLogs(level="WARNING") as log_context:
            windows_resource_file._GetVersionInformation()

        self.assertEqual(windows_resource_file.file_version, "10.1.19041.65535")
        self.assertEqual(windows_resource_file.product_version, "10.2.300.4")
        self.assertEqual(
            log_context.output,
            [
                "WARNING:root:Mismatch between file version: 10.1.19041.65535 and "
                "product version: 10.2.300.4 in resource file: "
                "C:\\Windows\\System32\\test.dll."
            ],
        )

    def testGetVersionInformationResourceLanguage(self):
        """Tests the _GetVersionInformationResource function on languages."""
        german_data = test_lib.CreateVersionInformationData((1, 0, 0, 0), (1, 0, 0, 0))
        english_data = test_lib.CreateVersionInformationData((2, 0, 0, 0), (2, 0, 0, 0))
        other_data = test_lib.CreateVersionInformationData((3, 0, 0, 0), (3, 0, 0, 0))
        resources = {
            16: {1: {1031: german_data, 1033: english_data}, 2: {1033: other_data}}
        }

        # The first sub item with the preferred language is used.
        windows_resource_file = self._OpenTestResourceFile(resources)
        self.assertEqual(windows_resource_file.file_version, "2.0.0.0")

        windows_resource_file = self._OpenTestResourceFile(
            resources, preferred_language_identifier=0x0407
        )
        self.assertEqual(windows_resource_file.file_version, "1.0.0.0")

        # Without the preferred language the first sub item is used.
        windows_resource_file = self._OpenTestResourceFile(
            resources, preferred_language_identifier=0x0411
        )
        self.assertEqual(windows_resource_file.file_version, "1.0.0.0")

    def testCloseNotOpened(self):
        """Tests the Close function on a file that is not open."""
        windows_resource_file = resource_file.WindowsResourceFile("test.dll")

        with self.assertRaisesRegex(OSError, "Not opened"):
            windows_resource_file.Close()

        file_object = io.BytesIO(test_lib.CreatePEFile({6: {1: {1033: b""}}}))
        windows_resource_file.OpenFileObject(file_object)
        windows_resource_file.Close()

        with self.assertRaisesRegex(OSError, "Not opened"):
            windows_resource_file.Close()

    def testGetMUILanguage(self):
        """Tests the GetMUILanguage function."""
        resources = {
            "MUI": {
                1: {
                    1031: test_lib.CreateMUIData("de-DE"),
                    1033: test_lib.CreateMUIData("en-US"),
                },
                2: {1033: test_lib.CreateMUIData("en-GB")},
            }
        }

        windows_resource_file = self._OpenTestResourceFile(resources)
        self.assertEqual(windows_resource_file.GetMUILanguage(), "en-US")

        windows_resource_file = self._OpenTestResourceFile(
            resources, preferred_language_identifier=0x0407
        )
        self.assertEqual(windows_resource_file.GetMUILanguage(), "de-DE")

        windows_resource_file = self._OpenTestResourceFile(
            resources, preferred_language_identifier=0x0411
        )
        self.assertEqual(windows_resource_file.GetMUILanguage(), "de-DE")

        windows_resource_file = self._OpenTestResourceFile({6: {1: {1033: b""}}})
        self.assertIsNone(windows_resource_file.GetMUILanguage())

    def testGetMUIResource(self):
        """Tests the GetMUIResource function."""
        windows_resource_file = self._OpenTestResourceFile(
            {"MUI": {1: {1033: test_lib.CreateMUIData("nl-NL")}}}
        )
        mui_resource = windows_resource_file.GetMUIResource()
        self.assertEqual(mui_resource.language, "nl-NL")

        windows_resource_file = self._OpenTestResourceFile({6: {1: {1033: b""}}})
        self.assertIsNone(windows_resource_file.GetMUIResource())

    def testGetStringTableResource(self):
        """Tests the GetStringTableResource function."""
        windows_resource_file = self._OpenTestResourceFile(
            {6: {2: {1033: b""}, 70: {1033: b""}}}
        )
        wrc_resource = windows_resource_file.GetStringTableResource()
        self.assertEqual([item.identifier for item in wrc_resource.items], [2, 70])

        windows_resource_file = self._OpenTestResourceFile({16: {1: {1033: b""}}})
        self.assertIsNone(windows_resource_file.GetStringTableResource())

    def testHasStringTableResource(self):
        """Tests the HasStringTableResource function."""
        windows_resource_file = self._OpenTestResourceFile({6: {1: {1033: b""}}})
        self.assertTrue(windows_resource_file.HasStringTableResource())

        windows_resource_file = self._OpenTestResourceFile({16: {1: {1033: b""}}})
        self.assertFalse(windows_resource_file.HasStringTableResource())

        windows_resource_file = resource_file.WindowsResourceFile("test.dll")
        for wrc_stream in (TestFailingWrcStream(), None):
            windows_resource_file._wrc_stream = wrc_stream
            self.assertFalse(windows_resource_file.HasStringTableResource())

    # TODO: add open/close test on non PE/COFF file.

    def testOpenFileObjectAndCloseNoWrc(self):
        """Tests the OpenFileObject and Close functions."""
        test_file_path = self._GetTestFilePath(["nowrc_test.dll"])
        self._SkipIfPathNotExists(test_file_path)

        windows_resource_file = resource_file.WindowsResourceFile(
            "C:\\Windows\\System32\\nowrc_test.dll"
        )

        with open(test_file_path, "rb") as file_object:
            windows_resource_file.OpenFileObject(file_object)

            with self.assertRaises(OSError):
                windows_resource_file.OpenFileObject(file_object)

            windows_resource_file.Close()

    def testOpenFileObjectAndCloseWrc(self):
        """Tests the OpenFileObject and Close functions."""
        test_file_path = self._GetTestFilePath(["wrc_test.dll"])
        self._SkipIfPathNotExists(test_file_path)

        windows_resource_file = resource_file.WindowsResourceFile(
            "C:\\Windows\\System32\\wrc_test.dll"
        )

        with open(test_file_path, "rb") as file_object:
            windows_resource_file.OpenFileObject(file_object)

            with self.assertRaises(OSError):
                windows_resource_file.OpenFileObject(file_object)

            windows_resource_file.Close()


if __name__ == "__main__":
    unittest.main()
