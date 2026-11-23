"""Do not confuse OS-inapplicable security cases with skipped applicable coverage."""

import sys
from pathlib import Path
from xml.etree.ElementTree import Element, SubElement

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from tools.plan_acceptance import check_test_cases


def case(name, reason, *, classname="tests.test_dxf_file_job", outcome="skipped"):
    value = Element("testcase", name=name, classname=classname)
    SubElement(value, outcome, message=reason)
    return value


def test_only_exact_windows_cases_are_inapplicable_on_linux():
    value = case("test_directory_junction_is_rejected", "Windows directory reparse point")
    assert check_test_cases([value], platform="linux") == [value.get("name")]
    with pytest.raises(AssertionError):
        check_test_cases([value], platform="win32")


@pytest.mark.parametrize("value", [
    case("test_symlinks_are_rejected[False]", "Symbolic links unavailable"),
    case("test_other", "Windows mandatory sharing"),
    case("test_directory_junction_is_rejected", "unexpected reason"),
    case("test_directory_junction_is_rejected", "Windows directory reparse point",
         classname="tests.test_other"),
    case("test_directory_junction_is_rejected", "Windows directory reparse point",
         outcome="failure"),
])
def test_applicable_skips_and_failures_still_fail(value):
    with pytest.raises(AssertionError):
        check_test_cases([value], platform="linux")
