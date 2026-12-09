import logging
import threading

import requests
from dishka import make_container
from dishka.integrations.flask import FromDishka, inject, setup_dishka
from flask import Flask, Response, jsonify, request

from app.config import settings
from app.di import AppProvider
from app.health_checker import run_health_checks
from app.registry import InstanceRegistry

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] [%(name)s] %(message)s",
)
logger = logging.getLogger("balancer")

# Заголовки, которые нельзя слепо копировать при проксировании запроса/ответа.
HOP_BY_HOP = {
    "connection",
    "keep-alive",
    "proxy-authenticate",
    "proxy-authorization",
    "te",
    "trailers",
    "transfer-encoding",
    "upgrade",
    "host",
    "content-length",
}


def _filtered_headers(items) -> dict[str, str]:
    return {k: v for k, v in items if k.lower() not in HOP_BY_HOP}


def create_app() -> Flask:
    app = Flask(__name__)

    container = make_container(AppProvider())
    setup_dishka(container=container, app=app)

    registry = container.get(InstanceRegistry)

    stop_event = threading.Event()
    hc_thread = threading.Thread(
        target=run_health_checks,
        args=(registry, settings.HEALTHCHECK_INTERVAL, stop_event),
        daemon=True,
        name="health-checker",
    )
    hc_thread.start()

    @app.get("/instances")
    @inject
    def list_instances(registry: FromDishka[InstanceRegistry]):
        return jsonify(
            [
                {
                    "host": inst.host,
                    "port": inst.port,
                    "status": "up" if inst.healthy else "down",
                }
                for inst in registry.snapshot()
            ]
        )

    @app.post("/instances")
    @inject
    def add_instance(registry: FromDishka[InstanceRegistry]):
        data = request.get_json(force=True, silent=True) or {}
        host = data.get("host")
        port = data.get("port")
        if not host or port is None:
            return jsonify(error="host and port are required"), 400
        registry.add(host, int(port))
        logger.info("instance %s:%s added to pool", host, port)
        return jsonify(status="added", host=host, port=int(port)), 201

    @app.delete("/instances/<hostport>")
    @inject
    def delete_instance(hostport: str, registry: FromDishka[InstanceRegistry]):
        try:
            host, port_s = hostport.rsplit(":", 1)
        except ValueError:
            return jsonify(error="expected <host>:<port>"), 400
        removed = registry.remove(host, int(port_s))
        if not removed:
            return jsonify(error="instance not found"), 404
        logger.info("instance %s removed from pool", hostport)
        return jsonify(status="removed", host=host, port=port_s)

    @app.route(
        "/<path:path>", methods=["GET", "POST", "PUT", "PATCH", "DELETE"]
    )
    @inject
    def proxy(path: str, registry: FromDishka[InstanceRegistry]):
        instance = registry.next_active()
        if instance is None:
            return jsonify(error="no active instances available"), 503

        url = f"{instance.base_url}/{path}"
        try:
            headers = dict(request.headers)
            upstream = requests.request(
                method=request.method,
                url=url,
                params=request.args,
                data=request.get_data(),
                headers=_filtered_headers(headers.items()),
                timeout=settings.REQUEST_TIMEOUT,
                allow_redirects=False,
            )
        except requests.RequestException as exc:
            logger.warning("proxy error to %s: %s", instance.key, exc)
            registry.set_health(instance.host, instance.port, False)
            return jsonify(error="upstream unavailable", instance=instance.key), 502

        return Response(
            upstream.content,
            status=upstream.status_code,
            headers=_filtered_headers(upstream.headers.items()),
        )

    logger.info(
        "balancer started, initial instances: %s",
        [i.key for i in registry.snapshot()],
    )

    return app


app = create_app()

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=settings.BALANCER_PORT, threaded=True)