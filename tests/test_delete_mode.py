import filecmp

import yaml

from cli_helpers import FIXTURES, create_base, generate, library, library_bytes

DELETE_SPEC = FIXTURES / "delete" / "spec.yaml"


def test_delete_removes_listed_files_and_matches_golden_cmake(tmp_path):
    create_base(tmp_path)

    result = generate(tmp_path, DELETE_SPEC)

    assert result.returncode == 0, result.stderr
    assert filecmp.cmp(library(tmp_path) / "CMakeLists.txt", FIXTURES / "delete" / "expected" / "CMakeLists.txt", shallow=False)
    for name in ("include/mid.hpp", "mid.cpp", "alpha.hpp", "alpha.cpp"):
        assert not (library(tmp_path) / name).exists(), name


def test_delete_leaves_unlisted_files_untouched(tmp_path):
    create_base(tmp_path)
    before = library_bytes(tmp_path)

    assert generate(tmp_path, DELETE_SPEC).returncode == 0

    after = library_bytes(tmp_path)
    removed = {library(tmp_path) / p for p in ("include/mid.hpp", "mid.cpp", "alpha.hpp", "alpha.cpp")}
    assert set(after) == set(before) - removed
    for path, content in after.items():
        if path.name != "CMakeLists.txt":
            assert content == before[path], path


def test_delete_previews_each_removal_and_writes_nothing_when_declined(tmp_path):
    create_base(tmp_path)
    before = library_bytes(tmp_path)

    result = generate(tmp_path, DELETE_SPEC, answers="n\n" * 10)

    assert result.returncode == 0, result.stderr
    assert "delete    include/mid.hpp" in result.stdout
    assert "delete    alpha.cpp" in result.stdout
    assert library_bytes(tmp_path) == before


def test_delete_refuses_a_missing_library_and_writes_nothing(tmp_path):
    result = generate(tmp_path, DELETE_SPEC)

    assert result.returncode == 1
    assert "does not exist" in result.stderr
    assert not (tmp_path / "out").exists()


def test_delete_refuses_a_cmakelists_without_target_sources_and_writes_nothing(tmp_path):
    create_base(tmp_path)
    cmake = library(tmp_path) / "CMakeLists.txt"
    cmake.write_text(cmake.read_text().replace("target_sources(", "# target_sources("))
    before = library_bytes(tmp_path)

    result = generate(tmp_path, DELETE_SPEC)

    assert result.returncode == 1
    assert "target_sources" in result.stderr
    assert library_bytes(tmp_path) == before


def test_delete_does_not_need_a_namespace(tmp_path):
    create_base(tmp_path)
    spec = yaml.safe_load(DELETE_SPEC.read_text())
    del spec["namespace"]
    (tmp_path / "delete.yaml").write_text(yaml.safe_dump(spec, sort_keys=False))

    result = generate(tmp_path, tmp_path / "delete.yaml")

    assert result.returncode == 0, result.stderr
    assert not (library(tmp_path) / "mid.cpp").exists()


def test_delete_reports_a_listed_file_that_is_not_on_disk_as_unchanged(tmp_path):
    create_base(tmp_path)
    (library(tmp_path) / "mid.cpp").unlink()

    result = generate(tmp_path, DELETE_SPEC)

    assert result.returncode == 0, result.stderr
    assert "unchanged mid.cpp" in result.stdout
    assert "delete    alpha.cpp" in result.stdout


def test_delete_refuses_an_unreadable_cmakelists_and_writes_nothing(tmp_path):
    create_base(tmp_path)
    cmake = library(tmp_path) / "CMakeLists.txt"
    cmake.write_bytes(b"\xff\xfe not utf-8")
    before = library_bytes(tmp_path)

    result = generate(tmp_path, DELETE_SPEC)

    assert result.returncode == 1
    assert "CMakeLists.txt: cannot be read" in result.stderr
    assert library_bytes(tmp_path) == before
