from functools import wraps
import asyncio
import traceback
from datetime import datetime
from logger import Logger

logger = Logger().get_logger()
ERROR_FILE = "errors.log"

def handle_exceptions():
    def decorator(func):
        @wraps(func)
        async def wrapper(*args, **kwargs):
            try:
                return await func(*args, **kwargs)

            except asyncio.CancelledError as e:
                msg = f"[{datetime.now()}] [{func.__qualname__}] Task cancelled\n"
                logger.warning(msg.strip())
                _write_error(msg)

                raise e

            except Exception as e:
                error_text = (
                    f"\n[{datetime.now()}] "
                    f"[{func.__name__}]\n"
                    f"{traceback.format_exc()}\n"
                )

                logger.error(f"[{func.__name__}] Error swallowed: {e}")
                _write_error(error_text)
                return None
        return wrapper
    return decorator

def _write_error(text: str):
    try:
        with open(ERROR_FILE, "a", encoding="utf-8") as f:
            f.write(text)
    except Exception:

        pass