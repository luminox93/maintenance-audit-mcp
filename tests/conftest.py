"""시험 공통 준비: 임시 폴더에 가짜 자료를 새로 만들어 쓴다(저장소 안 파일을 건드리지 않음)."""

import pytest

from maintenance_audit.db import connect_readonly, connect_writable
from maintenance_audit.sample.output import write_outputs


@pytest.fixture(scope="session")
def generated(tmp_path_factory):
    base = tmp_path_factory.mktemp("generated")
    planted = write_outputs(base / "fixtures", base / "maintenance.db")
    return {"dir": base / "fixtures", "db": base / "maintenance.db", "planted": planted}


@pytest.fixture(scope="session")
def planted(generated):
    return generated["planted"]


@pytest.fixture
def conn(generated):
    connection = connect_readonly(generated["db"])
    yield connection
    connection.close()


@pytest.fixture
def scratch_conn(generated, tmp_path):
    """쓰기 시험용 복사본 연결."""
    copy = tmp_path / "copy.db"
    copy.write_bytes(generated["db"].read_bytes())
    connection = connect_writable(copy)
    yield connection
    connection.close()
