# Policy presets

Each JSON file is a complete strict configuration. Every preset covers the [built-in names](../crates/logveil-core/src/policy.rs) and fully replaces the additional keys in the file, wherever they occur. None establishes legal or regulatory compliance. Unknown aliases, arbitrary text, object keys and encoded strings can contain private data. Prefer emitting an allowlisted event in the first place.

| Preset | Additional coverage | Example gaps |
| --- | --- | --- |
| [rest-api](rest-api.json) | Gateway metadata, request body and query string | Unlisted header names and URL paths |
| [authentication](authentication.json) | Login challenges and recovery material | Free text in authentication errors |
| [web](web.json) | Browser request context and form data | URLs embedded in messages |
| [finance](finance.json) | Banking and card fields | Amounts and unknown transaction references |
| [healthcare](healthcare.json) | Patient objects, clinical notes and identifiers | Other narrative text and inferred conditions |
| [ecommerce](ecommerce.json) | Delivery, order notes and payment information | Order IDs and custom fulfillment data |
| [discord](discord.json) | Bot credentials, messages and user IDs | Unlisted embed and channel fields |
| [cloud-native](cloud-native.json) | Cloud credentials, environment blocks and annotations | Workload names and custom labels |
| [development](development.json) | Common diagnostic snapshots, headers and query data | Unlisted debug fields and free text |
| [strict-privacy](strict-privacy.json) | Broad context subtrees and identifiers | Unknown keys, root array strings and identifiers in property names |

From a trusted checkout, run `cargo run --locked -p logveil-cli -- redact examples/events.ndjson --config presets/rest-api.json`. Copy a policy to your own project, extend redaction.fields, or add ordered redaction.rules with a field or path selector and action. Verify with `logveil validate-config -c policy.json`. Explicit actions can override strict defaults. For a watched file, validate a complete replacement before an atomic swap. See [selector rules](../docs/api.md).
