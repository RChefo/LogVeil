# Distribute a signed preview

[Distribution workflow](../.github/workflows/publish.yml) · [Consumer installation](../INSTALL.md) · [Signing](release.md)

Only the repository owner can start or rerun this manual workflow from `main`. Use a signed, public GitHub prerelease that already passed consolidated Checks. Confirm the tag and full source commit separately. The workflow verifies the release tag, the checksum signature from the tag's provenance workflow, its GitHub attestation and the exact package hashes. It rejects stable versions. The upload job repeats verification in a fresh workspace and receives OIDC permission only for an explicitly selected channel.

Run verification first. This command checks **all four** formats, tests installed Linux wheels and Node/WASM packages, and makes no registry writes.

```sh
gh workflow run publish.yml --repo RChefo/LogVeil --ref main \
  -f tag=v0.1.0-rc.4 -f revision=8e3e29aaa046f297e82681d24a986c375011a573 \
  -f channel=pypi -f publish=false
```

## Trust setup

Use the publisher accounts that control the identifiers below. Set the GitHub owner to `RChefo`, repository to `LogVeil`, workflow to `publish.yml` and environment to the exact channel. Restrict each environment to the main branch. Never accept an owner change, fork, workflow rename or environment mismatch without a new review.

| Channel | First publication | Later previews |
| --- | --- | --- |
| npm | Verify `npm whoami` is `rchefo`. Use interactive web MFA to publish each verified scoped tarball with `--access public --tag next --ignore-scripts`. | Configure [trusted publishing](https://docs.npmjs.com/trusted-publishers/) on both packages. Check the next tag and tarball integrity. |
| pypi | Add a [pending publisher](https://docs.pypi.org/trusted-publishers/creating-a-project-through-oidc/) for `logveil-sdk` through the owner's account. | Use the same publisher for all six CPython ABI3 wheels. Check PyPI file hashes and attestations. |
| crates | Initial uploads require an expiring publish-new token for the verified owner. From a fresh directory run the verification script below first. Revoke the initial token immediately after use. | Configure [trusted publishing](https://crates.io/docs/trusted-publishing/) separately for core, config, runtime and CLI. The uploader uses the [Cargo registry protocol](https://doc.rust-lang.org/cargo/reference/registry-web-api.html) to preserve signed bytes. |
| marketplace | Create the [Marketplace publisher and trust policy](https://code.visualstudio.com/api/working-with-extensions/publishing-extension) for `rchefo`. | Submit the pre-release VSIX, never the local sideload version. Verify the numeric version is unused and higher than previous uploads. |

For a first upload verify the account in the official control panel. Use an empty directory, Python 3.11+, GitHub CLI and Cosign 3. Point `SCRIPTS` at the reviewed checkout's scripts directory. Pass the exact tag and SHA above as TAG and REVISION.

```sh
python "$SCRIPTS/registry.py" "$TAG" "$REVISION"
python "$SCRIPTS/crate_upload.py" "$TAG" "$REVISION"
```

The second command only checks upload metadata. For an authorized first upload, supply CARGO_REGISTRY_TOKEN through a secure process environment, append `--first` to the second command, then clear it. Do not store credentials in the repository, CI variables, logs or command history.

## Upload and verify

After approval dispatch the reviewed workflow separately for each configured channel with publish enabled. Check the source commit, environment and destination again. The current version scheme supports X.Y.0-rc.N, PEP 440 X.Y.0rcN and Marketplace X.Y.N. Never use a stable tag or npm latest. A registry upload can partially succeed. Inspect live metadata and compare hashes before retrying. Never delete a signed tag, replace released files or overwrite a different registry artifact.

Install the exact prerelease from the public registry in a clean consumer. Exercise a strict policy, a malformed input and a nested synthetic event. Confirm the extension is marked pre-release. Update consumer documentation only for packages that pass these checks. Retain the GitHub RC as the independently verifiable fallback.
