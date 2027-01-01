#!/usr/bin/env python3
"""Tests for the Windows shell resources."""

import unittest

from winshlrc import resources

from tests import test_lib


class ControlPanelItemDefinitionTest(test_lib.BaseTestCase):
    """Tests for the Windows control panel item definition."""

    def testInitialize(self):
        """Tests the __init__ function."""
        definition = resources.ControlPanelItemDefinition()

        self.assertEqual(definition.alternate_module_names, [])
        self.assertIsNone(definition.identifier)
        self.assertIsNone(definition.module_name)
        self.assertIsNone(definition.name)
        self.assertEqual(definition.windows_versions, [])


class KnownFolderDefinitionTest(test_lib.BaseTestCase):
    """Tests for the Windows known folder definition."""

    _IDENTIFIER = "0762d272-c50a-4bb0-a382-697dcd729b80"

    _STRING_ATTRIBUTES = (
        "default_path",
        "display_name",
        "legacy_default_path",
        "legacy_display_name",
        "name",
    )

    def _CreateDefinition(self, **attributes):
        """Creates a known folder definition for testing.

        Args:
          attributes (dict[str, object]): values per attribute name.

        Returns:
          KnownFolderDefinition: known folder definition.
        """
        definition = resources.KnownFolderDefinition()
        definition.identifier = self._IDENTIFIER
        for name, value in attributes.items():
            setattr(definition, name, value)

        return definition

    def testMergeIdentifierMismatch(self):
        """Tests the Merge function on a different identifier."""
        definition = self._CreateDefinition()
        other = self._CreateDefinition(name="Other")
        other.identifier = "1c2ac1dc-4358-4b6c-9733-af21156576f0"

        with self.assertRaisesRegex(ValueError, "identifier mismatch"):
            definition.Merge(other)

        self.assertIsNone(definition.name)

    def testMergeIntoEmpty(self):
        """Tests the Merge function on a definition without values."""
        definition = self._CreateDefinition()
        other = self._CreateDefinition(
            alternate_display_names=["Alternate"],
            csidl=["CSIDL_PROFILE"],
            default_path="path",
            display_name="display",
            legacy_default_path="legacy path",
            legacy_display_name="legacy display",
            name="name",
            windows_versions=["Windows 7"],
        )

        definition.Merge(other)

        for attribute in self._STRING_ATTRIBUTES:
            self.assertEqual(getattr(definition, attribute), getattr(other, attribute))

        self.assertEqual(definition.alternate_display_names, ["Alternate"])
        self.assertEqual(definition.csidl, ["CSIDL_PROFILE"])
        self.assertEqual(definition.windows_versions, ["Windows 7"])

    def testMergeKeepsValues(self):
        """Tests the Merge function with equal or missing other values."""
        values = {
            "default_path": "path",
            "display_name": "display",
            "legacy_default_path": "legacy path",
            "legacy_display_name": "legacy display",
            "name": "name",
        }
        for other in (self._CreateDefinition(), self._CreateDefinition(**values)):
            definition = self._CreateDefinition(**values)

            definition.Merge(other)

            for attribute, value in values.items():
                self.assertEqual(getattr(definition, attribute), value)

    def testMergeLists(self):
        """Tests the Merge function on list values."""
        definition = self._CreateDefinition(
            alternate_display_names=["a", "b"],
            csidl=["CSIDL_A"],
            display_name="display",
            windows_versions=["Windows 7", "Windows 8.0"],
        )
        other = self._CreateDefinition(
            alternate_display_names=["b", "c"],
            csidl=["CSIDL_A", "CSIDL_B"],
            display_name="other display",
            windows_versions=["Windows 8.0", "Windows 95"],
        )

        definition.Merge(other)

        self.assertEqual(definition.display_name, "display")
        self.assertEqual(
            sorted(definition.alternate_display_names),
            ["a", "b", "c", "other display"],
        )
        self.assertEqual(sorted(definition.csidl), ["CSIDL_A", "CSIDL_B"])
        self.assertEqual(
            sorted(definition.windows_versions),
            ["Windows 7", "Windows 8.0", "Windows 95"],
        )

        # An already known alternate display name is not added again.
        definition.Merge(self._CreateDefinition(display_name="other display"))

        self.assertEqual(
            sorted(definition.alternate_display_names),
            ["a", "b", "c", "other display"],
        )

    def testMergeMismatch(self):
        """Tests the Merge function on conflicting values."""
        for attribute, error_message in (
            ("default_path", "Known folder default path mismatch"),
            ("legacy_default_path", "Known folder legacy default path mismatch"),
            ("legacy_display_name", "Known folder legacy display name mismatch"),
            ("name", "Known folder name mismatch"),
        ):
            definition = self._CreateDefinition(**{attribute: "first"})
            other = self._CreateDefinition(**{attribute: "second"})

            with self.assertRaisesRegex(ValueError, error_message):
                definition.Merge(other)

            self.assertEqual(getattr(definition, attribute), "first")


class ShellFolderDefinitionTest(test_lib.BaseTestCase):
    """Tests for the Windows shell folder definition."""

    def testInitialize(self):
        """Tests the __init__ function."""
        definition = resources.ShellFolderDefinition()

        self.assertEqual(definition.alternate_names, [])
        self.assertIsNone(definition.class_name)
        self.assertIsNone(definition.identifier)
        self.assertIsNone(definition.name)
        self.assertEqual(definition.windows_versions, [])


if __name__ == "__main__":
    unittest.main()
