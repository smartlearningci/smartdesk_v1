"""Métricas agregadas do SmartDesk para o laboratório de observabilidade.

Não publica dados pessoais nem identificadores concretos de tickets.
O endpoint /metrics destina-se à rede Docker da demonstração local.
"""

from time import perf_counter

from fastapi import HTTPException, Request
from fastapi.responses import Response
from prometheus_client import (
    CONTENT_TYPE_LATEST,
    CollectorRegistry,
    Counter,
    Gauge,
    Histogram,
    generate_latest,
)


STATES = ("Aberto", "Em tratamento", "Resolvido", "Fechado")


def install_observability(app, connection):
    """Instala métricas isoladas por instância, incluindo os testes SQLite."""
    registry = CollectorRegistry(auto_describe=True)

    requests = Counter(
        "smartdesk_http_requests_total",
        "Pedidos HTTP recebidos pelo SmartDesk, por rota e codigo.",
        ("method", "route", "status"),
        registry=registry,
    )
    latency = Histogram(
        "smartdesk_http_request_duration_seconds",
        "Duracao dos pedidos HTTP em segundos.",
        ("method", "route"),
        buckets=(0.005, 0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1, 2.5, 5, 10),
        registry=registry,
    )
    tickets_by_state = Gauge(
        "smartdesk_tickets",
        "Quantidade atual de tickets por estado.",
        ("state",),
        registry=registry,
    )
    tickets_total = Gauge(
        "smartdesk_tickets_current",
        "Quantidade atual de tickets registados.",
        registry=registry,
    )

    @app.middleware("http")
    async def count_requests(request: Request, call_next):
        # A recolha de metricas nao deve aumentar artificialmente o trafego.
        if request.url.path == "/metrics":
            return await call_next(request)

        started = perf_counter()
        status = "500"
        try:
            response = await call_next(request)
            status = str(response.status_code)
            return response
        finally:
            # Usa o modelo de rota (ex.: /tickets/{ticket_id}), nunca o ID.
            route = request.scope.get("route")
            name = getattr(route, "path", None) or "rota_desconhecida"
            requests.labels(request.method, name, status).inc()
            latency.labels(request.method, name).observe(perf_counter() - started)

    @app.get("/metrics", include_in_schema=False)
    def metrics():
        try:
            with connection() as db:
                rows = db.execute(
                    "SELECT state, COUNT(*) AS total FROM tickets GROUP BY state"
                ).fetchall()
        except Exception as exc:
            # Não devolver ao exterior detalhes internos da base de dados.
            raise HTTPException(503, "Métricas temporariamente indisponíveis") from exc

        totals = {state: 0 for state in STATES}
        for row in rows:
            if row["state"] in totals:
                totals[row["state"]] = int(row["total"])

        for state, value in totals.items():
            tickets_by_state.labels(state).set(value)
        tickets_total.set(sum(totals.values()))

        return Response(generate_latest(registry), media_type=CONTENT_TYPE_LATEST)
