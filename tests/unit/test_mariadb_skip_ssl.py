"""Unit tests for MariaDB client skip-ssl config (ERPNext v16.61+).

Recent Frappe images ship MariaDB clients that require TLS by default. The
bundled MariaDB service does not provide TLS, so a system-wide client option
file disables TLS for local Compose-network connections.
"""

from __future__ import annotations

from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
MY_CNF = REPO_ROOT / "infra" / "frappe-my.cnf"
COMPOSE = REPO_ROOT / "infra" / "docker-compose.yml"


def test_frappe_my_cnf_sets_skip_ssl() -> None:
    text = MY_CNF.read_text(encoding="utf-8")
    assert "[client]" in text
    assert "skip-ssl" in text


def test_compose_mounts_my_cnf_system_wide_into_erpnext_containers() -> None:
    text = COMPOSE.read_text(encoding="utf-8")
    assert "./frappe-my.cnf:/etc/mysql/conf.d/zz-demostackkit-client.cnf:ro" in text
