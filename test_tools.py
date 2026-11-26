"""Tool tests — no API key needed. Run: python test_tools.py"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import tools  # noqa: E402


def test_list_inputs():
    files = tools.list_inputs()
    assert "pix-charge-api-sample.md" in files, files
    assert "reference-psp-mapping-sample.md" in files, files


def test_read_doc_ok():
    text = tools.read_doc("pix-charge-api-sample.md")
    assert "txid" in text
    assert "ATIVA" in text


def test_read_refund_table():
    text = tools.read_doc("pix-refund-mapping-approved.md")
    for expected in (
        "processor ref id",
        "EM_PROCESSAMENTO",
        "REFUND_FAILED",
        "PixDevolucaoNaoEncontrada",
    ):
        assert expected in text, expected


def test_read_doc_rejects_escape():
    for bad in ("../agent.py", "/etc/passwd", "..\\agent.py"):
        try:
            tools.read_doc(bad)
        except (ValueError, FileNotFoundError):
            continue
        raise AssertionError(f"read_doc allowed {bad!r}")


def test_write_file_md_draft_ok():
    path = tools.write_file("test-table.md", "# test\n", approved=False)
    assert os.path.isfile(path)
    os.remove(path)


def test_write_file_java_blocked_in_draft():
    try:
        tools.write_file("Test.java", "class Test {}", approved=False)
    except ValueError:
        return
    raise AssertionError("draft mode allowed .java")


def test_write_file_java_ok_when_approved():
    path = tools.write_file("TestMapper.java", "class TestMapper {}", approved=True)
    assert os.path.isfile(path)
    os.remove(path)


def test_write_file_rejects_directories():
    for bad in ("sub/file.md", "../evil.md"):
        try:
            tools.write_file(bad, "x", approved=True)
        except ValueError:
            continue
        raise AssertionError(f"write_file allowed {bad!r}")


TESTS = [
    test_list_inputs,
    test_read_doc_ok,
    test_read_refund_table,
    test_read_doc_rejects_escape,
    test_write_file_md_draft_ok,
    test_write_file_java_blocked_in_draft,
    test_write_file_java_ok_when_approved,
    test_write_file_rejects_directories,
]


def main():
    passed = 0
    for test in TESTS:
        try:
            test()
            print(f"PASS {test.__name__}")
            passed += 1
        except Exception as exc:
            print(f"FAIL {test.__name__}: {exc}")
    print(f"\n{passed}/{len(TESTS)} passed")
    return 0 if passed == len(TESTS) else 1


if __name__ == "__main__":
    sys.exit(main())
