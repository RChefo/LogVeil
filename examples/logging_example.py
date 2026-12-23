import logging
from logveil_local import log_event

logging.basicConfig(level=logging.INFO)
log_event(logging.getLogger("demo"), {"name": "RChefo", "token": "DEMO"})
