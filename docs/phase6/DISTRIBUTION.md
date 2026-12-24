# RC4 distribution rehearsal

> Historical pre-launch record. Use the [release procedure](../release.md) and [installation guide](../../INSTALL.md) for the public preview.

LogVeil remains a source preview. Registry installs, distribution rights, publisher permissions and signing are pending. The [active workflows](../../.github/workflows) have read-only repository permissions. Use the full **Checks** workflow on a clean revision in the public repository. Select **all**. The native, browser, container and distribution jobs must all succeed. The runner labels are [standard hosted images](https://docs.github.com/en/actions/reference/runners/github-hosted-runners). Xcode 27 is the default Apple Silicon image. The apple_silicon choice also accepts macos-latest, macos-26 and macos-15 during capacity shortages. Always keep the full matrix for final validation. The checks assert architecture and resolve the installed SDK before every macOS build.

Hosted Linux client tests use the [Google mirror of Maven Central](https://docs.cloud.google.com/dataflow/docs/guides/common-errors) with strict checksum checks. The settings apply only to the Maven invocation in the hosted check. Local Maven settings remain untouched. The [first consolidation run](https://github.com/RChefo/LogVeil/actions/runs/51581278485) received HTTP 429 on the Linux x64 runner. The Linux ARM64 CLI test exposed a race when the child rejected configuration before the parent wrote to stdin. The harness now writes the complete small fixture to a pipe before launch. Exit codes, rejection messages and the empty output check remain mandatory.

## Verify the unsigned artifacts

The distribution job takes only artifacts from its own run. It checks the revision, dependency locks, all six targets, native hashes, wheel records and the four matching browser modules. It packages one local npm loader with six addons and no install script. Windows and macOS support x64 and arm64. Linux requires glibc. The separate scratch images use musl. The source and documentation ZIP files come directly from the Git revision. The CLI and Node archive for each target has a separate native CycloneDX inventory. The broader dependency inventory can be regenerated with the [contributor procedure](../../CONTRIBUTING.md).

Download the temporary unsigned preview within one day. Set RUN, ATTEMPT and MANIFEST_SHA256 from the reviewed workflow, including its logged manifest digest. Use a clean checkout at the same revision, Node 24 and Python 3.11 or newer. Use Python 3.14 for the hosted wheels. Run the following commands from a POSIX shell.

```sh
gh run view "$RUN" --repo RChefo/LogVeil --json headSha,conclusion,jobs
gh run download "$RUN" -n "unsigned-preview-$ATTEMPT" -D target/preview
python scripts/verify_preview.py target/preview "$(git rev-parse HEAD)" "$RUN" "$MANIFEST_SHA256"
(cd target/preview && sha256sum --check SHA256SUMS.txt)
python -m twine check --strict target/preview/*.whl
```

The manifest is unsigned. Confirm the download digest against the GitHub artifact API independently. A checksum from the same untrusted download is insufficient. Reject mixed runs, modified inputs and unexpected files. The scripts [assemble.py](../../scripts/assemble.py) and [verify_preview.py](../../scripts/verify_preview.py) require the exact source revision. Offline package installation and the synthetic consistency test run in the distribution job. No tarball is an official release.

## Distribution gates

[Read-only probes](registry.json) recorded 24 December 2026 show no public listing at the checked npm, PyPI, crates.io, Docker Hub or Marketplace package URLs. GHCR and npm account queries required authentication. A missing listing cannot establish ownership or reserve a name. The authenticated GitHub account has repository write access. Neither repository access nor a successful dry run grants any publisher permissions.

| Destination | Rehearsal and remaining gate |
| --- | --- |
| npm | Validate both scoped tarballs with offline install, then run npm publish with --dry-run, --offline and --ignore-scripts against a loopback registry in a disposable copy. The checked-in private flags stay set. Approve the scope, six-addon package size, [trusted publisher](https://docs.npmjs.com/trusted-publishers/) and next tag first. |
| PyPI | Check wheel metadata with Twine, install the matching wheel without an index, then run SDK and logging tests. Configure a [trusted publisher](https://docs.pypi.org/trusted-publishers/) for logveil-sdk. The private classifier, interpreter coverage and Linux wheel policy must be addressed before upload. Audit the actual wheels with auditwheel and test repaired wheels on the claimed baseline. |
| crates.io | Run `python scripts/verify_crates.py` with a primed Cargo cache or add `--dry-run` to check the registry index. Only a disposable copy enables packaging of the four selected crates. It includes provisional license files. Confirm namespace ownership, final terms, crate contents and initial publication requirements for [short-lived credentials](https://github.com/rust-lang/crates-io-auth-action). Keep the binding crates private. |
| VS Code | Run npm ci and npm run package in extensions/vscode after building WASM. Test the installed VSIX. The local RC suffix requires a separate numeric extension version and a pre-release flag for Marketplace. Verify rchefo.logveil and [Marketplace publisher trust](https://code.visualstudio.com/api/working-with-extensions/publishing-extension). |
| GHCR | Load the matching tested Docker archive locally and run [the isolated tests](../../integrations/docker/README.md). Confirm ownership, public visibility, retention, storage allowance and [package permissions](https://docs.github.com/en/packages/working-with-a-github-packages-registry/working-with-the-container-registry) before pushing anything. Keep Docker Hub separate. |
| GitHub | Review the complete artifact list, license notices, supported platforms, release notes, changelog and owner-approved protected tag. Never use a draft release as a dry run. |

## Signing plan awaiting approval

The [inactive template](../../release/distribute.yml) is outside the workflow directory. Validate it with `actionlint release/distribute.yml`. It cannot run in the current location. Do not activate it before license approval, a clean release build with approved publishable manifests and release notices, independent review and explicit distribution authorization. Resolve registry-specific requirements first. Recheck dependency pins and avoid enabling any paid service.

1. Protect release tags and the branch containing the workflow. Require reviewers, restricted deployment tags and separate environments named provenance, npm, pypi, crates, marketplace, ghcr and github-release. Configure trusted publishers only for the intended repository, environment and workflow.
2. After approval, review and copy the template to .github/workflows/distribute.yml. Run Checks on the exact protected tag. Verify all digests and select the exact run, attempt and manifest hash. The template rejects a mismatched tag or failed workflow. Every destination gets its own manual dispatch and gate.
3. For the provenance channel, use GitHub's short-lived OIDC identity with [GitHub artifact attestations](https://docs.github.com/en/actions/how-tos/secure-your-work/use-artifact-attestations/use-artifact-attestations) and [Sigstore](https://docs.sigstore.dev/cosign/signing/overview/). This is a release verification attestation on already built files. Preserve the producing Checks run ID and native build records. For direct build provenance, move the attestation step into a separately approved protected build job at the point of generation. Public attestations create public transparency records. No long-lived key is required.
4. Verify the checksum manifest and individual files independently with GitHub CLI. The registry jobs require verified manifest provenance. Container tar checksums cover the saved artifacts only. At distribution time separately attest the actual OCI index digest. Review installer trust separately for Gatekeeper and Windows signing. Sigstore does not grant Apple notarization or Authenticode trust.

```sh
gh attestation verify target/preview/SHA256SUMS.txt --repo RChefo/LogVeil \
  --source-digest "$(git rev-parse HEAD)" \
  --signer-workflow RChefo/LogVeil/.github/workflows/distribute.yml
```

The signing and distribution steps are unexecuted. No permanent credential, tag, registry entry, release or deployment has been created by this procedure.
