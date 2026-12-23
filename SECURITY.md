# Security and privacy

## Report privately

This checkout is an unpublished release candidate. No stable release is supported yet. Contact the maintainer RChefo via an established private channel. If GitHub private vulnerability reporting is enabled on the future official repository, use its Security tab to report privately. If neither route is available, request a private contact without including issue details. Never post sensitive material in a public issue.

Include the revision, operating system, runtime, affected adapter, expected behavior and a minimal synthetic reproduction. Remove all real identifiers, logs, headers and tokens. There is no public response-time commitment.

## Integration boundaries

Use strict mode and a trusted policy. Replace policy files atomically, validate before activating and keep the last known good revision if a reload is rejected. Monitor counts only. Ensure sinks can drain or close and apply deadlines at application boundaries. Never retry by logging a raw event. Keep exporter diagnostics isolated from telemetry processors. The Python guard handles reentry within one context. Other threads and transports require application controls.

Go and Java accept an absolute path to a trusted executable. A malicious executable can read all submitted records. Reject work from untrusted checkout directories. The editor extension processes selections locally. Its comparison intentionally opens the source alongside a processed copy. Other extensions, local history, clipboard managers and debugger capture are separate trust boundaries. Prefer synthetic events. Store working files on a private volume and set restrictive permissions on parent directories.

## Scope

The engine operates on structured object keys. It cannot detect arbitrary secrets, sanitize unknown fields, protect data in field names, eliminate application memory copies or stop other loggers from writing the original. Standard email masking exposes the domain and first local character. Custom mode replaces the default list. Explicit rules may disclose data even under strict mode. Review configurations like source code.

Load only trusted native binaries and locally built wheels. Unrelated registry packages share this name. Use a trusted executable and local configuration. Redact before formatting, exception handling, queues and transport fan-out. Never log parser details or the input on failure. Restrict file access and retention separately. Review terminal scrollback, clipboard history, browser extensions and saved downloads. See [limitations](docs/api.md#limits-and-failure-semantics).

Caller-supplied objects, iterators and serializers can execute application code. Use capped raw UTF-8 inputs for untrusted sources. Statistics count properties and bytes, which may reveal sizes and event volume. Never forward application exceptions or tracebacks containing locals.

## Before a public release

Confirm the official namespaces and reporting route. Review native dependencies, bundled licenses, the build environment and artifact integrity. Run workflows on each supported system and arrange independent review. Local tests do not certify compliance.
