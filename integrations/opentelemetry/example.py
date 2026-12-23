from logveil_sdk import Redactor
from logveil_sdk.telemetry import RedactingExporter
from opentelemetry.sdk.logs import LoggerProvider
from opentelemetry.sdk.logs.export import (
    InMemoryLogRecordExporter,
    SimpleLogRecordProcessor,
)

provider = LoggerProvider(shutdown_on_exit=False)
destination = InMemoryLogRecordExporter()
filtered = RedactingExporter(destination, Redactor(mode="strict", fields=["badge"]))
provider.add_log_record_processor(SimpleLogRecordProcessor(filtered))
provider.get_logger("orders").emit(body={"id": 1, "badge": "DEMO"})
(event,) = destination.get_finished_logs()
assert event.log_record.body == {"id": 1, "badge": "[REDACTED]"}
print(event.log_record.body)
provider.shutdown()
