"""Demonstra que Grafana recebera as mudancas feitas no SmartDesk real."""

from .conftest import login, person
from src.database import connect


def test_metricas_refletem_criacao_e_resolucao_de_tickets(env):
    client, path = env

    initial = client.get("/metrics")
    assert initial.status_code == 200
    assert "smartdesk_tickets_current 0.0" in initial.text

    login(client, "ana@test")
    assert client.get("/tickets").status_code == 200
    created = client.post(
        "/tickets/new",
        data={"title": "Impressora", "description": "Sem papel", "category": "Equipamento"},
        follow_redirects=False,
    )
    assert created.status_code == 303

    metrics = client.get("/metrics").text
    assert "smartdesk_tickets_current 1.0" in metrics
    assert 'smartdesk_tickets{state="Aberto"} 1.0' in metrics
    assert 'route="/tickets/new",status="303"' in metrics
    assert "smartdesk_http_request_duration_seconds_sum" in metrics
    assert 'route="/metrics"' not in metrics

    with connect(path) as db:
        ticket_id = db.execute("SELECT id FROM tickets").fetchone()["id"]
        technician_id = person(db, "miguel@test")["id"]

    client.post("/logout")
    login(client, "sofia@test")
    assert client.post(
        f"/api/tickets/{ticket_id}/assign",
        data={"technician_id": technician_id},
        follow_redirects=False,
    ).status_code == 303

    client.post("/logout")
    login(client, "miguel@test")
    assert client.post(
        f"/api/tickets/{ticket_id}/start", follow_redirects=False
    ).status_code == 303
    assert client.post(
        f"/api/tickets/{ticket_id}/resolve",
        data={"resolution": "Papel reposto"},
        follow_redirects=False,
    ).status_code == 303

    metrics = client.get("/metrics").text
    assert 'smartdesk_tickets{state="Aberto"} 0.0' in metrics
    assert 'smartdesk_tickets{state="Resolvido"} 1.0' in metrics
    assert 'route="/api/tickets/{ticket_id}/resolve",status="303"' in metrics


def test_erro_http_fica_visivel_sem_expor_identificador(env):
    client, _ = env
    login(client, "sofia@test")
    assert client.get("/tickets/987654321").status_code == 404

    metrics = client.get("/metrics").text
    assert 'route="/tickets/{ticket_id}",status="404"' in metrics
    assert "987654321" not in metrics
