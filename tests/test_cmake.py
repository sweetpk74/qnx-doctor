"""Tests for the CMake / toolchain checks (CM rules)."""

import unittest

from qnx_doctor.cmake import check_cmakelists, check_toolchain

# A toolchain modelled on the real one shipped by gitlab.com/qnx/projects/rpi-gpio.
GOOD_TOOLCHAIN = """
set(CMAKE_SYSTEM_PROCESSOR "aarch64le")
set(CMAKE_SYSROOT $ENV{QNX_TARGET})
set(CMAKE_SYSTEM_NAME QNX)
set(CMAKE_SYSTEM_VERSION 800)
set(CMAKE_C_COMPILER qcc)
set(CMAKE_C_COMPILER_TARGET gcc_ntoaarch64le)
set(CMAKE_CXX_COMPILER QCC)
set(CMAKE_CXX_COMPILER_TARGET gcc_ntoaarch64le)
add_definitions(-D_QNX_SOURCE)
"""

GOOD_CMAKELISTS = """
cmake_minimum_required(VERSION 3.25.1)
project(rpi_gpio DESCRIPTION "GPIO resource manager")
add_executable(${PROJECT_NAME} main.c)
install(TARGETS ${PROJECT_NAME} DESTINATION sbin)
"""


def _rules(findings) -> set:
    return {f.rule for f in findings}


class TestGoodCMake(unittest.TestCase):
    def test_good_toolchain_is_clean(self):
        self.assertEqual(check_toolchain("aarch64-qnx.cmake",
                                         GOOD_TOOLCHAIN), [])

    def test_good_cmakelists_with_toolchain_is_clean(self):
        self.assertEqual(
            check_cmakelists("CMakeLists.txt", GOOD_CMAKELISTS, True), [])


class TestBadCMake(unittest.TestCase):
    def test_toolchain_wrong_system(self):
        text = GOOD_TOOLCHAIN.replace("set(CMAKE_SYSTEM_NAME QNX)",
                                      "set(CMAKE_SYSTEM_NAME Linux)")
        self.assertIn("CM002", _rules(check_toolchain("x.cmake", text)))

    def test_toolchain_missing_version(self):
        text = GOOD_TOOLCHAIN.replace(
            "set(CMAKE_SYSTEM_VERSION 800)\n", "")
        self.assertIn("CM003", _rules(check_toolchain("x.cmake", text)))

    def test_toolchain_host_compiler(self):
        text = GOOD_TOOLCHAIN.replace("set(CMAKE_C_COMPILER qcc)",
                                      "set(CMAKE_C_COMPILER gcc)")
        self.assertIn("CM004", _rules(check_toolchain("x.cmake", text)))

    def test_cmakelists_mentions_qnx_without_toolchain(self):
        # The QNX mention must be in real code, not a comment: qnx-doctor
        # strips CMake comments before looking for QNX markers.
        text = ("cmake_minimum_required(VERSION 3.25.1)\n"
                "message(STATUS \"Building for QNX 8.0\")\n"
                "project(myapp)\n"
                "add_executable(myapp main.c)\n"
                "install(TARGETS myapp DESTINATION bin)\n")
        findings = check_cmakelists("CMakeLists.txt", text, False)
        self.assertIn("CM001", _rules(findings))

    def test_cmakelists_without_install(self):
        findings = check_cmakelists("CMakeLists.txt", GOOD_CMAKELISTS
                                    .replace("install(TARGETS ${PROJECT_NAME} "
                                             "DESTINATION sbin)\n", ""), True)
        self.assertIn("CM005", _rules(findings))

    def test_cmakelists_sets_system_name_directly(self):
        # Setting CMAKE_SYSTEM_NAME QNX in the CMakeLists itself also counts.
        text = ("cmake_minimum_required(VERSION 3.25.1)\n"
                "set(CMAKE_SYSTEM_NAME QNX)\n"
                "project(myapp)\n"
                "add_executable(myapp main.c)\n"
                "install(TARGETS myapp DESTINATION bin)\n")
        findings = check_cmakelists("CMakeLists.txt", text, False)
        self.assertNotIn("CM001", _rules(findings))


if __name__ == "__main__":
    unittest.main()
