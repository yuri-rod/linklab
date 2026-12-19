import logging
import os
import signal
import sys
import time
from datetime import datetime, timezone

import psycopg2
import redis

logger = logging.getLogger(__name__)


def process_click(queue, conn):
    event = queue.brpop("clicks", timeout=5)
    if not event:
        return

    code = event[1].decode()
    with conn, conn.cursor() as cur:
        cur.execute(
            "INSERT INTO clicks (code, clicked_at) VALUES (%s, %s)",
            (code, datetime.now(timezone.utc)),
        )
    logger.info("Click registrado: %s", code)


def main():
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(message)s",
        stream=sys.stdout,
    )
    redis_url = os.environ.get("REDIS_URL")
    database_url = os.environ.get("DATABASE_URL")
    if not redis_url or not database_url:
        logger.error("REDIS_URL e DATABASE_URL são obrigatórios")
        return 1

    stop = False

    def handle_exit(signum, frame):
        nonlocal stop
        stop = True
        logger.info("Encerrando worker...")

    signal.signal(signal.SIGINT, handle_exit)
    signal.signal(signal.SIGTERM, handle_exit)

    with redis.from_url(redis_url) as queue:
        conn = psycopg2.connect(database_url)
        try:
            logger.info("Worker iniciado. Aguardando eventos na lista 'clicks'...")
            while not stop:
                try:
                    process_click(queue, conn)
                except (psycopg2.Error, redis.RedisError, UnicodeDecodeError) as exc:
                    logger.error("Erro ao processar clique: %s", exc)
                    time.sleep(1)
        finally:
            conn.close()
    logger.info("Worker finalizado")
    return 0


if __name__ == "__main__":
    sys.exit(main())
