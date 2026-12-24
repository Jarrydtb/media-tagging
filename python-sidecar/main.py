import logging
import os
from pathlib import Path
from application.app import Application
from application.rpc.dispatcher import RpcDispatcher
from application.rpc.server import RpcServer

"""Logging"""
APP_DATA_DIR = Path(os.environ["APP_DATA_DIR"])
APP_DATA_DIR.mkdir(parents=True, exist_ok=True)


def configure_logging() -> None:
  # stdout is reserved exclusively for JSON-RPC messages.
  fmt = "%(asctime)s [%(levelname)s] %(message)s"
  logging.basicConfig(
    filename=APP_DATA_DIR / "sidecar_debug.log", level=logging.DEBUG, format=fmt
  )
  logging.info("Python sidecar process starting up...")


def main() -> None:
  configure_logging()

  logger = logging.getLogger(__name__)

  database_path = APP_DATA_DIR / "faces.db"

  application = Application(
    database_path=database_path,
    workers=1,
  )

  try:
    dispatcher = RpcDispatcher(application)

    server = RpcServer(
      dispatcher=dispatcher,
    )

    logger.info("Python sidecar started")

    server.serve()

  except KeyboardInterrupt:
    logger.info("Sidecar interrupted")

  except Exception:
    logger.exception("Sidecar encountered an error")
    raise

  finally:
    logger.info("Shutting down sidecar")
    application.shutdown()
    logger.info("Sidecar stopped")


if __name__ == "__main__":
  main()