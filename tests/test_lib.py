"""Shared test case."""

import contextlib
import io
import logging
import os
import runpy
import shutil
import struct
import sys
import tempfile
import unittest

import winshlrc

# The path to top of the winsps-kb source tree.
PROJECT_PATH = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))

# The paths below are all derived from the project path directory.
# They are enumerated explicitly here so that they can be overwritten for
# compatibility with different build systems.
TEST_DATA_PATH = os.path.join(PROJECT_PATH, "test_data")

# Windows Registry value data types.
REG_SZ = 1
REG_BINARY = 3


class BaseTestCase(unittest.TestCase):
    """The base test case."""

    # Show full diff results, part of TestCase so does not follow our naming
    # conventions.
    maxDiff = None

    def _CreateTempDirectory(self):
        """Creates a temporary directory that is removed after the test.

        Returns:
          str: path of the temporary directory.
        """
        path = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, path, True)
        return path

    def _GetTestFilePath(self, path_segments):
        """Retrieves the path of a test file in the test data directory.

        Args:
          path_segments (list[str]): path segments inside the test data directory.

        Returns:
          str: path of the test file.
        """
        # Note that we need to pass the individual path segments to os.path.join
        # and not a list.
        return os.path.join(TEST_DATA_PATH, *path_segments)

    def _SkipIfPathNotExists(self, path):
        """Skips the test if the path does not exist.

        Args:
          path (str): path of a test file.

        Raises:
          SkipTest: if the path does not exist and the test should be skipped.
        """
        if not os.path.exists(path):
            filename = os.path.basename(path)
            raise unittest.SkipTest(f"missing test file: {filename:s}")


class TempDirectory:
    """Class that implements a temporary directory."""

    def __init__(self):
        """Initializes a temporary directory."""
        super().__init__()
        self.name = ""

    def __enter__(self):
        """Make this work with the 'with' statement."""
        self.name = tempfile.mkdtemp()
        return self.name

    def __exit__(self, unused_type, unused_value, unused_traceback):
        """Make this work with the 'with' statement."""
        shutil.rmtree(self.name, True)


def RunMain(main_function, arguments):
    """Runs the entry point of a console script.

    The command line arguments and the logging configuration are restored
    afterwards.

    Args:
      main_function (function): entry point of the console script.
      arguments (list[str]): command line arguments.

    Returns:
      tuple[int, str]: exit code and output written to stdout.
    """
    original_arguments = sys.argv
    root_logger = logging.getLogger()
    original_handlers = list(root_logger.handlers)
    original_level = root_logger.level

    sys.argv = ["script"] + arguments
    try:
        with contextlib.redirect_stdout(io.StringIO()) as output:
            exit_code = main_function()

    finally:
        sys.argv = original_arguments
        root_logger.handlers = original_handlers
        root_logger.setLevel(original_level)

    return exit_code, output.getvalue()


def RunScript(path, arguments):
    """Runs a console script as the main module.

    Args:
      path (str): path of the script.
      arguments (list[str]): command line arguments.

    Returns:
      tuple[int, str]: exit code and output written to stdout.
    """

    def _Run():
        """Runs the script.

        Returns:
          int: exit code or None if the script did not exit explicitly.
        """
        try:
            runpy.run_path(path, run_name="__main__")
        except SystemExit as exception:
            return exception.code

        return None

    return RunMain(_Run, arguments)


@contextlib.contextmanager
def TestPackageData(files):
    """Replaces the data files of the winshlrc package with test data files.

    Args:
      files (dict[str, str]): content of the data files per name.

    Yields:
      str: path of the temporary package directory.
    """
    original_path = winshlrc.__file__
    with TempDirectory() as temporary_directory:
        data_path = os.path.join(temporary_directory, "data")
        os.mkdir(data_path)

        for name, content in files.items():
            path = os.path.join(data_path, name)
            with open(path, "w", encoding="utf-8") as file_object:
                file_object.write(content)

        winshlrc.__file__ = os.path.join(temporary_directory, "__init__.py")
        try:
            yield temporary_directory

        finally:
            winshlrc.__file__ = original_path


def CreateStringTableData(strings):
    """Creates the data of a string table block.

    A block consists of 16 strings, each stored as a 16-bit character count
    followed by the UTF-16 little-endian characters.

    Args:
      strings (dict[int, str]): strings per index in the block (0 to 15).

    Returns:
      bytes: string table data.
    """
    data = []
    for index in range(16):
        string = strings.get(index, "")
        data.append(struct.pack("<H", len(string)))
        data.append(string.encode("utf-16-le"))

    return b"".join(data)


def CreateMUIData(language):
    """Creates the data of a MUI resource.

    Args:
      language (str): language name.

    Returns:
      bytes: MUI resource data.
    """
    encoded_language = f"{language:s}\x00".encode("utf-16-le")

    # The header is followed by the language name. The (offset, size) pair of
    # the language name is stored at offset 124.
    header_size = 132
    data = bytearray(header_size)
    struct.pack_into(
        "<III",
        data,
        0,
        0xFECDFECD,
        header_size + len(encoded_language),
        0x00010000,
    )
    struct.pack_into("<II", data, 124, header_size, len(encoded_language))

    return bytes(data) + encoded_language


def CreateVersionInformationData(file_version, product_version):
    """Creates the data of a version information resource.

    Args:
      file_version (tuple[int, int, int, int]): file version.
      product_version (tuple[int, int, int, int]): product version.

    Returns:
      bytes: version information resource data.
    """
    fixed_file_information = struct.pack(
        "<IIHHHHHHHHIIIIIII",
        0xFEEF04BD,
        0x00010000,
        file_version[1],
        file_version[0],
        file_version[3],
        file_version[2],
        product_version[1],
        product_version[0],
        product_version[3],
        product_version[2],
        0x3F,
        0,
        0x00040004,
        2,
        0,
        0,
        0,
    )

    def CreateNode(name, value, children=b""):
        """Creates a node of the version information tree.

        Args:
          name (str): name of the node.
          value (bytes): value data.
          children (Optional[bytes]): data of the child nodes.

        Returns:
          bytes: node data.
        """
        node = bytearray(6) + f"{name:s}\x00".encode("utf-16-le")
        node.extend(bytes(-len(node) % 4))
        node.extend(value + children)
        struct.pack_into("<HHH", node, 0, len(node), len(value), 0)
        node.extend(bytes(-len(node) % 4))
        return bytes(node)

    string_table = CreateNode("040904b0", b"")
    string_file_information = CreateNode("StringFileInfo", b"", string_table)
    translation = CreateNode("Translation", struct.pack("<HH", 0x0409, 1200))
    variable_file_information = CreateNode("VarFileInfo", b"", translation)
    return CreateNode(
        "VS_VERSION_INFO",
        fixed_file_information,
        string_file_information + variable_file_information,
    )


def CreateVersionFile(version):
    """Creates a PE/COFF file with version information.

    Args:
      version (tuple[int, int, int, int]): file and product version.

    Returns:
      bytes: PE/COFF file data.
    """
    resource_data = CreateVersionInformationData(version, version)
    return CreatePEFile({16: {1: {1033: resource_data}}})


def _CreateResourceSectionData(resources, virtual_address):
    """Creates the data of a PE/COFF resource (.rsrc) section.

    Args:
      resources (dict[int|str, dict[int, dict[int, bytes]]]): resource data per
          language identifier, per item identifier, per type (name or
          identifier).
      virtual_address (int): virtual address of the section.

    Returns:
      bytes: resource section data.
    """
    data = bytearray()

    def AddDirectory(entries):
        """Adds a resource directory.

        Args:
          entries (dict[int|str, dict|bytes]): sub directory or resource data per
              name or identifier.

        Returns:
          int: offset of the directory.
        """
        offset = len(data)
        named_entries = sorted(key for key in entries if isinstance(key, str))
        numbered_entries = sorted(key for key in entries if isinstance(key, int))
        data.extend(
            struct.pack(
                "<IIHHHH", 0, 0, 0, 0, len(named_entries), len(numbered_entries)
            )
        )
        entries_offset = len(data)
        data.extend(bytes(8 * len(entries)))

        for index, key in enumerate(named_entries + numbered_entries):
            name = key
            if isinstance(key, str):
                name = 0x80000000 | len(data)
                data.extend(struct.pack("<H", len(key)) + key.encode("utf-16-le"))
                data.extend(bytes(-len(data) % 4))

            value = entries[key]
            if isinstance(value, dict):
                value_offset = 0x80000000 | AddDirectory(value)
            else:
                value_offset = len(data)
                data_offset = virtual_address + value_offset + 16
                data.extend(struct.pack("<IIII", data_offset, len(value), 0, 0))
                data.extend(value)
                data.extend(bytes(-len(data) % 4))

            struct.pack_into(
                "<II", data, entries_offset + index * 8, name, value_offset
            )

        return offset

    AddDirectory(resources)

    return bytes(data)


def CreatePEFile(resources):
    """Creates a minimal PE/COFF (DLL) file with a resource section.

    Args:
      resources (dict[int|str, dict[int, dict[int, bytes]]]): resource data per
          language identifier, per item identifier, per type (name or
          identifier).

    Returns:
      bytes: PE/COFF file data.
    """
    virtual_address = 0x1000
    section_data = _CreateResourceSectionData(resources, virtual_address)
    raw_size = len(section_data) + (-len(section_data) % 512)

    dos_header = bytearray(64)
    dos_header[0:2] = b"MZ"
    # A relocation table offset of 64 indicates there is an extended header.
    struct.pack_into("<H", dos_header, 24, 64)
    struct.pack_into("<I", dos_header, 60, 64)

    coff_header = struct.pack(
        "<4sHHIIIHH", b"PE\x00\x00", 0x14C, 1, 0, 0, 0, 224, 0x2102
    )

    optional_header = bytearray(224)
    struct.pack_into("<H", optional_header, 0, 0x10B)
    struct.pack_into("<II", optional_header, 32, 0x1000, 512)
    struct.pack_into("<I", optional_header, 92, 16)
    struct.pack_into("<II", optional_header, 112, virtual_address, len(section_data))

    section_header = struct.pack(
        "<8sIIIIIIHHI",
        b".rsrc",
        len(section_data),
        virtual_address,
        raw_size,
        512,
        0,
        0,
        0,
        0,
        0x40000040,
    )
    headers = b"".join(
        [bytes(dos_header), coff_header, bytes(optional_header), section_header]
    )
    return b"".join(
        [
            headers.ljust(512, b"\x00"),
            section_data.ljust(raw_size, b"\x00"),
        ]
    )


class TestRegistryKey:
    """Windows Registry key to write into a test REGF file.

    Attributes:
      subkeys (dict[str, TestRegistryKey]): sub keys per name.
      values (list[tuple[str, int, bytes]]): name, data type and data of values.
    """

    def __init__(self, subkeys=None, values=None):
        """Initializes a Windows Registry key.

        Args:
          subkeys (Optional[dict[str, TestRegistryKey]]): sub keys per name.
          values (Optional[list[tuple[str, int, bytes]]]): name, data type and data
              of values.
        """
        super().__init__()
        self.subkeys = subkeys or {}
        self.values = values or []


def EncodeRegistryString(string):
    """Encodes a string as Windows Registry string value data.

    Args:
      string (str): string.

    Returns:
      bytes: value data.
    """
    return f"{string:s}\x00".encode("utf-16-le")


def CreateShellFolderKey(name=None, localized_string=None):
    """Creates a class identifier key of a shell folder.

    Args:
      name (Optional[str]): data of the default value.
      localized_string (Optional[str]): data of the LocalizedString value.

    Returns:
      TestRegistryKey: class identifier key.
    """
    values = []
    if name is not None:
        values.append(("", REG_SZ, EncodeRegistryString(name)))

    if localized_string is not None:
        values.append(
            ("LocalizedString", REG_SZ, EncodeRegistryString(localized_string))
        )

    return TestRegistryKey({"ShellFolder": TestRegistryKey()}, values)


def CreateREGFFile(root_key):
    """Creates a minimal Windows NT Registry (REGF) file.

    Args:
      root_key (TestRegistryKey): root key.

    Returns:
      bytes: REGF file data.
    """
    # Cell offsets are relative to the start of the first hive bin, which
    # starts with a 32 byte header.
    cells = bytearray(32)

    def AddCell(cell_data):
        """Adds a cell.

        Args:
          cell_data (bytes): data of the cell.

        Returns:
          int: offset of the cell.
        """
        offset = len(cells)
        size = len(cell_data) + 4
        size += -size % 8
        cells.extend(struct.pack("<i", -size))
        cells.extend(cell_data.ljust(size - 4, b"\x00"))
        return offset

    def AddValue(name, data_type, data):
        """Adds a value key.

        Args:
          name (str): name of the value.
          data_type (int): data type.
          data (bytes): value data.

        Returns:
          int: offset of the value key.
        """
        data_size = len(data)
        if data_size <= 4:
            data_size |= 0x80000000
            data_offset = struct.unpack("<I", data.ljust(4, b"\x00"))[0]
        else:
            data_offset = AddCell(data)

        encoded_name = name.encode("ascii")
        value_data = struct.pack(
            "<2sHIIIHH",
            b"vk",
            len(encoded_name),
            data_size,
            data_offset,
            data_type,
            1,
            0,
        )
        return AddCell(value_data + encoded_name)

    def AddKey(name, key, flags):
        """Adds a named key, its values and sub keys.

        Args:
          name (str): name of the key.
          key (TestRegistryKey): key.
          flags (int): named key flags.

        Returns:
          int: offset of the named key.
        """
        value_offsets = [AddValue(*value) for value in key.values]
        values_list_offset = 0xFFFFFFFF
        if value_offsets:
            values_list_offset = AddCell(
                struct.pack(f"<{len(value_offsets):d}I", *value_offsets)
            )

        subkey_entries = []
        for subkey_name, subkey in sorted(
            key.subkeys.items(), key=lambda item: item[0].upper()
        ):
            subkey_offset = AddKey(subkey_name, subkey, 0x0020)
            name_hint = subkey_name.encode("ascii")[:4].ljust(4, b"\x00")
            subkey_entries.append(struct.pack("<I4s", subkey_offset, name_hint))

        subkeys_list_offset = 0xFFFFFFFF
        if subkey_entries:
            subkeys_list_offset = AddCell(
                struct.pack("<2sH", b"lf", len(subkey_entries))
                + b"".join(subkey_entries)
            )

        encoded_name = name.encode("ascii")
        key_data = struct.pack(
            "<2sHQIIIIIIIIIIIIIIIHH",
            b"nk",
            flags,
            0,
            0,
            0,
            len(subkey_entries),
            0,
            subkeys_list_offset,
            0xFFFFFFFF,
            len(value_offsets),
            values_list_offset,
            0xFFFFFFFF,
            0xFFFFFFFF,
            0,
            0,
            0,
            0,
            0,
            len(encoded_name),
            0,
        )
        return AddCell(key_data + encoded_name)

    root_key_offset = AddKey("ROOT", root_key, 0x002C)

    hive_bin_size = len(cells) + (-len(cells) % 4096)
    if len(cells) < hive_bin_size:
        cells.extend(struct.pack("<i", hive_bin_size - len(cells)))
    cells.extend(bytes(hive_bin_size - len(cells)))
    struct.pack_into("<4sII", cells, 0, b"hbin", 0, hive_bin_size)

    base_block = bytearray(4096)
    struct.pack_into(
        "<4sIIQIIIIIII",
        base_block,
        0,
        b"regf",
        1,
        1,
        0,
        1,
        5,
        0,
        1,
        root_key_offset,
        hive_bin_size,
        1,
    )
    checksum = 0
    for (value_32bit,) in struct.iter_unpack("<I", bytes(base_block[:508])):
        checksum ^= value_32bit

    struct.pack_into("<I", base_block, 508, checksum)

    return bytes(base_block) + bytes(cells)


def CreateWindowsDirectory(
    path, class_identifier_keys=None, current_version_values=None, system32_files=None
):
    """Creates a minimal Windows directory with a SOFTWARE Registry file.

    Args:
      path (str): path of the directory in which to create the Windows directory.
      class_identifier_keys (Optional[dict[str, TestRegistryKey]]): sub keys of
          the Classes\\CLSID key, where None represents there is no such key.
      current_version_values (Optional[list[tuple[str, int, bytes]]]): values of
          the Windows NT\\CurrentVersion key.
      system32_files (Optional[dict[str, bytes]]): data of files in the System32
          directory per name.
    """
    system32_path = os.path.join(path, "Windows", "System32")
    os.makedirs(os.path.join(system32_path, "config"))

    # The App Paths key identifies the Registry file as a SOFTWARE file.
    current_version_key = TestRegistryKey({"App Paths": TestRegistryKey()})

    classes_key = TestRegistryKey()
    if class_identifier_keys is not None:
        classes_key.subkeys["CLSID"] = TestRegistryKey(class_identifier_keys)

    root_key = TestRegistryKey(
        {
            "Classes": classes_key,
            "Microsoft": TestRegistryKey(
                {
                    "Windows": TestRegistryKey({"CurrentVersion": current_version_key}),
                    "Windows NT": TestRegistryKey(
                        {
                            "CurrentVersion": TestRegistryKey(
                                values=current_version_values
                            )
                        }
                    ),
                }
            ),
        }
    )
    with open(os.path.join(system32_path, "config", "SOFTWARE"), "wb") as file_object:
        file_object.write(CreateREGFFile(root_key))

    for name, data in (system32_files or {}).items():
        with open(os.path.join(system32_path, name), "wb") as file_object:
            file_object.write(data)
