"""Keep an SDK worker alive; management commands run separately."""
import signal
from threading import Event


def serve(runtime):
    stopped = Event()
    for sig in (signal.SIGINT, signal.SIGTERM):
        signal.signal(sig, lambda _sig, _frame: stopped.set())
    runtime.start()
    try:
        stopped.wait()
    finally:
        runtime.shutdown()
