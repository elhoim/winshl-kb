#!/usr/bin/env python3
"""Tests for the Windows versions."""

import unittest

from winshlrc import versions

from tests import test_lib


class WindowsVersionsTest(test_lib.BaseTestCase):
    """Tests for the Windows versions."""

    def testKeyFunction(self):
        """Tests the KeyFunction function."""
        sort_key = versions.WindowsVersions.KeyFunction("Windows 95")
        self.assertEqual(sort_key, (1995, "Windows 95"))

        sort_key = versions.WindowsVersions.KeyFunction("Bogus")
        self.assertEqual(sort_key, (9999, "Bogus"))

        windows_versions = [
            "Bogus",
            "Windows 10",
            "Windows 2008 R2",
            "Windows 7",
            "Windows XP 32-bit",
            "Windows 2000",
        ]
        self.assertEqual(
            sorted(windows_versions, key=versions.WindowsVersions.KeyFunction),
            [
                "Windows 2000",
                "Windows XP 32-bit",
                "Windows 2008 R2",
                "Windows 7",
                "Windows 10",
                "Bogus",
            ],
        )


if __name__ == "__main__":
    unittest.main()
