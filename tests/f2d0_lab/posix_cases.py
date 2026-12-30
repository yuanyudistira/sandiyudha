"""Manual POSIX regression additions. Use only an approved disposable pytest basetemp."""

import os
import stat

import pytest

pytestmark = pytest.mark.skipif(os.name != "posix", reason="requires disposable POSIX lab")


def test_private_wal_permissive_umask(tmp_path):
    from sandiyudha.knowledge.durable import SQLiteRepository

    old = os.umask(0)
    try:
        state = tmp_path / "state"
        repo = SQLiteRepository(state)
        try:
            for name in (
                "",
                "owner.lock",
                "runtime.sqlite3",
                "runtime.sqlite3-wal",
                "runtime.sqlite3-shm",
            ):
                item = (state / name).lstat()
                assert item.st_uid == os.getuid()
                assert stat.S_IMODE(item.st_mode) & (0o077 if not name else 0o177) == 0
                if name:
                    assert stat.S_ISREG(item.st_mode) and item.st_nlink == 1
                else:
                    assert stat.S_ISDIR(item.st_mode)
        finally:
            repo.close()
    finally:
        os.umask(old)


@pytest.mark.parametrize("leaf", ["owner.lock", "runtime.sqlite3", "runtime.sqlite3-shm"])
@pytest.mark.parametrize("fault", ["symlink", "hardlink", "public"])
def test_existing_object_denied(tmp_path, leaf, fault):
    from sandiyudha.knowledge.durable import SQLiteRepository, StorageError

    state = tmp_path / "state"
    state.mkdir(mode=0o700)
    source = tmp_path / "sentinel"
    source.write_bytes(b"synthetic")
    source.chmod(0o600)
    obj = state / leaf
    if fault == "symlink":
        obj.symlink_to(source)
    elif fault == "hardlink":
        os.link(source, obj)
    else:
        obj.touch()
        obj.chmod(0o644)
    with pytest.raises(StorageError, match=r"^STORAGE_PATH$"):
        repo = SQLiteRepository(state)
        repo.close()
    assert source.read_bytes() == b"synthetic"
