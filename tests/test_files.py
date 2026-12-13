import pytest

from script_reader.files import FileAccessError, list_dir, read_text, write_text


def test_list_dir_filters_and_orders(tmp_path):
    (tmp_path / "b").mkdir(); (tmp_path / "A").mkdir(); (tmp_path / ".hidden").mkdir()
    for n in ("z.txt", "a.md", "x.mp3"):
        (tmp_path / n).write_text("x")
    r = list_dir(None, tmp_path)
    assert [e["name"] for e in r["entries"]] == ["A", "b", "a.md", "z.txt"] and r["parent"] is None
    sub = list_dir(str(tmp_path / "b"), tmp_path)
    assert sub["parent"] == str(tmp_path.resolve())


def test_dotdot_and_absolute_outside_refused(tmp_path):
    for p in (str(tmp_path / ".." / "x.txt"), "/etc/passwd"):
        with pytest.raises(FileAccessError, match="outside"):
            read_text(p, tmp_path)
    with pytest.raises(FileAccessError):
        list_dir(str(tmp_path / ".."), tmp_path)


def test_symlink_out_of_root_refused(tmp_path):
    outside = tmp_path.parent / f"{tmp_path.name}-out.txt"
    outside.write_text("x")
    (tmp_path / "link.txt").symlink_to(outside)
    with pytest.raises(FileAccessError):
        read_text(str(tmp_path / "link.txt"), tmp_path)


def test_missing_and_binary_files_error(tmp_path):
    (tmp_path / "bin.txt").write_bytes(b"\xff\xfe\x00")
    for name in ("gone.txt", "bin.txt"):
        with pytest.raises(FileAccessError):
            read_text(str(tmp_path / name), tmp_path)


def test_write_round_trip_and_suffix_rule(tmp_path):
    p = write_text(str(tmp_path / "s.txt"), "Hé.\n", tmp_path)
    assert read_text(p, tmp_path) == "Hé.\n"
    with pytest.raises(FileAccessError):
        write_text(str(tmp_path / "s.py"), "x", tmp_path)
    with pytest.raises(FileAccessError):
        write_text(str(tmp_path / "nodir" / "s.txt"), "x", tmp_path)
