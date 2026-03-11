from __future__ import annotations

import logging
import signal
import socket
import threading
import time

from prometheus_client import start_http_server
from rq import Queue, Worker

from perfscope.jobs import WORKER_QUEUE_DEPTH
from perfscope.logging_utils import setup_logging
from perfscope.queue import get_redis_connection
from perfscope.settings import get_settings

settings = get_settings()
setup_logging(settings.log_level, service="worker")
logger = logging.getLogger(__name__)

shutdown_event = threading.Event()


def queue_depth_updater(queue: Queue) -> None:
    while not shutdown_event.is_set():
        try:
            WORKER_QUEUE_DEPTH.set(queue.count)
        except Exception as exc:  # pragma: no cover - infrastructure issue
            logger.warning("queue-depth-update-failed", extra={"error": str(exc)})
        shutdown_event.wait(settings.worker_queue_depth_poll_seconds)


def handle_signal(signum: int, _frame) -> None:
    logger.info("received-signal", extra={"signal": signum})
    shutdown_event.set()


def run() -> None:
    redis_conn = get_redis_connection(settings)
    queue = Queue(name=settings.queue_name, connection=redis_conn, default_timeout=180)

    signal.signal(signal.SIGTERM, handle_signal)
    signal.signal(signal.SIGINT, handle_signal)

    start_http_server(settings.worker_metrics_port)
    logger.info("worker-metrics-server-started", extra={"port": settings.worker_metrics_port})

    updater_thread = threading.Thread(target=queue_depth_updater, args=(queue,), daemon=True)
    updater_thread.start()

    worker_name = f"worker-{socket.gethostname()}"
    logger.info("worker-starting", extra={"queue": settings.queue_name, "worker_name": worker_name})

    worker = Worker([queue], name=worker_name, connection=redis_conn)
    worker.work()

    shutdown_event.set()
    time.sleep(0.2)


if __name__ == "__main__":
    run()
