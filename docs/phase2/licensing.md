# Licensing options

> Historical comparison. The owner selected [MIT OR Apache-2.0](../../LICENSE) for the public preview.

This is an unpublished evaluation tree. The inherited LICENSE, Cargo and npm metadata reflect the **provisional MIT choice from rc.1**. They do not document owner approval. Do not distribute, create a release, accept external contributions under a chosen license or publish packages until RChefo decides. This note leaves the inherited text intact.

| Option | Benefits for LogVeil | Obligations and considerations |
| --- | --- | --- |
| [MIT](https://opensource.org/license/mit) | Short text, low integration cost in applications and SDKs. | Preserve the copyright and permission notices in copies or substantial portions. No express patent license in the text. |
| [Apache-2.0](https://www.apache.org/licenses/LICENSE-2.0) | Express contributor patent grant within its defined scope and patent-litigation termination provision. Particularly useful for companies integrating native code. | Supply license text, mark changed files, retain relevant notices and handle any upstream NOTICE under section 4. More process for redistributors. No general right to the brand. |
| [MIT OR Apache-2.0](https://doc.rust-lang.org/cargo/reference/manifest.html#the-license-and-license-file-fields) | Recipients choose either option. Familiar to Rust integrators. Offers an Apache route to users concerned about patents. | Maintain both license texts, consistent SPDX metadata and clear inbound contribution terms allowing both. Check third-party terms separately. Choosing MIT does not automatically confer the other option's express patent terms. |

**Recommendation to consider** — dual MIT OR Apache-2.0 for first-party code if the owner is comfortable licensing contributions under both. Apache-2.0 alone fits a preference for one explicit patent framework. MIT alone fits a preference for the shortest notice workflow. This is a technical licensing comparison, not jurisdiction-specific legal advice.

After approval, align Cargo, npm and Python metadata, README, contributing policy, site footer, release staging, notices and historical release notes. Recheck the dependency inventory in each distribution, including fonts. No upstream license can be replaced by the first-party choice.
