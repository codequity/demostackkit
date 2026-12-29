from __future__ import annotations

from pathlib import Path
from unittest.mock import MagicMock

import pytest

from demostackkit.core.exceptions import BenchError
from demostackkit.erpnext.bench import BenchClient


def test_database_client_tls_preflight_passes_when_skip_ssl_is_loaded() -> None:
    bench = BenchClient(container="backend", site="demo.localhost")
    bench._docker_exec = MagicMock(return_value="mariadb --user=root --skip-ssl")
    bench.verify_database_client_tls()
    bench._docker_exec.assert_called_once()


def test_database_client_tls_preflight_fails_with_actionable_message() -> None:
    bench = BenchClient(container="backend", site="demo.localhost")
    bench._docker_exec = MagicMock(return_value="mariadb --user=root")
    with pytest.raises(BenchError, match="did not load --skip-ssl"):
        bench.verify_database_client_tls()


def test_compose_mounts_database_client_defaults_system_wide() -> None:
    root = Path(__file__).resolve().parents[2]
    compose = (root / "infra" / "docker-compose.yml").read_text(encoding="utf-8")
    client_config = (root / "infra" / "frappe-my.cnf").read_text(encoding="utf-8")
    assert "./frappe-my.cnf:/etc/mysql/conf.d/zz-demostackkit-client.cnf:ro" in compose
    assert "[client]" in client_config
    assert "skip-ssl" in client_config
