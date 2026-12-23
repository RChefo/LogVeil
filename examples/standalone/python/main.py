import io
import json
import logging

from logveil_sdk import Redactor, log_event

sink = io.StringIO()
logger = logging.Logger("orders")
logger.addHandler(logging.StreamHandler(sink))
engine = Redactor(mode="strict", fields=["badge"])
assert log_event(logger, {"badge": "DEMO", "id": 1}, redactor=engine)
assert json.loads(sink.getvalue()) == {"badge": "[REDACTED]", "id": 1}
