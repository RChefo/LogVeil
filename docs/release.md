# Public preview release procedure

The only approved release in this procedure is **v0.1.0-rc.4**. The Python spelling is 0.1.0rc4. The numeric Marketplace prerelease is 0.1.4. Third-party terms still apply alongside [MIT OR Apache-2.0](../LICENSE). Earlier phase reports describe historical measurements and unpublished builds.

## Build and review

1. Review the full tree, staged changes, dependency changes, license inventory and notices. Confirm the repository, authorized account and author identity. Use an unmodified public main checkout and free standard GitHub runners.
2. Regenerate [the inventory](launch/dependencies.csv), [CycloneDX 1.6 SBOM](launch/sbom.cdx.json) and [optional notices](launch/optional-notices.txt) with the [contributor procedure](../CONTRIBUTING.md). Compare the reviewed snapshots after any dependency change. The catalog includes optional, test and development dependencies. Each native target also ships a narrower inventory.
3. Run [Checks](../.github/workflows/checks.yml) with target all and macos-latest. Require six native systems, both Linux images, the browser suite and distribution verification on the release SHA. Inspect the actual architecture, SDK discovery, install tests, licenses, archive contents and logs. Linux wheels pass through auditwheel before installation and validation. Run cargo package on a disposable publishable copy of four crates. Development packages remain private.
4. Read the manifest SHA-256 from the distribution job. Check the downloaded GitHub artifact digest against the API. Run the following on the clean source revision within the one-day retention window. Use the successful run ID, distribution attempt and independently reviewed digest.

```sh
gh run download "$RUN" -n "unsigned-preview-$ATTEMPT" -D target/review
python scripts/verify_preview.py target/review "$(git rev-parse HEAD)" "$RUN" "$MANIFEST_SHA256"
(cd target/review && sha256sum -c SHA256SUMS.txt)
python -m twine check --strict target/review/*.whl
```

## Signing and publication

Use an annotated tag only after the full gate passes. Protect that tag against updates and deletion. Restrict the logveil-provenance and logveil-containers environments to the exact tag with administrator bypass disabled. The github-pages environment only accepts main. The [shared gate](../.github/actions/checked-preview/action.yml) verifies repository, event, workflow path, SHA, successful jobs, run attempt, exact asset set and hashes.

Dispatch [Preview provenance](../.github/workflows/provenance.yml) on the protected tag with checks, attempt and digest. GitHub OIDC provides short-lived identities for [Sigstore](https://docs.sigstore.dev/cosign/signing/signing_with_blobs/) and [GitHub attestations](https://docs.github.com/en/actions/how-tos/secure-your-work/use-artifact-attestations/use-artifact-attestations). No private signing key is stored. The signer has no repository or package write permission. The attestation describes the verification and signing workflow that consumes the Checks artifacts. The build records identify the upstream run.

Independently verify both bundles and every subject outside Actions using the [install guide](../INSTALL.md). Check the issuer, workflow identity, source digest, ref, hosted runner requirement and certificate transparency evidence. Stage only reviewed files in a draft GitHub prerelease. Compare every uploaded digest against the verified local files. Publish only as a prerelease with latest disabled. Preserve the original tag and artifacts. Any correction to signed content requires a new version and approval.

Deploy the reviewed web ZIP through [Website](../.github/workflows/pages.yml) on the same main revision, supplying the same inputs. An empty checks input builds a site preview from source. Verify production asset bytes, local processing and browser behavior after deployment.

## Registry safeguards

Use the [protected distribution workflow and owner checklist](registry.md) with a signed GitHub prerelease. The default checks all four formats without writing to registries.

- Publish only after confirming the authenticated owner and current namespace state. A missing listing does not establish permission. Protect accounts with MFA and prefer trusted publishing over long-lived secrets. Never post tokens in issues or logs.
- [Containers](../.github/workflows/containers.yml) verifies the published prerelease and GitHub provenance before loading both tested Linux image archives. Only the RC4 version and architecture-specific prerelease tags are allowed. Verify the registry digest and public visibility separately. No latest tag.
- npm requires control of the rchefo scope. Only the staged six-target and WASM tarballs use public access with the next tag. Check both with `npm publish FILE --dry-run --ignore-scripts --access public --tag next`. The source workspace and unscoped compatibility shim stay private.
- PyPI requires the verified logveil-sdk project or a [pending trusted publisher](https://docs.pypi.org/trusted-publishers/). Use only the six verified wheels. Rust requires a verified crates.io account and first publication in dependency order, core, config, runtime and CLI. Run `python scripts/verify_crates.py --dry-run` first. Use exact prerelease dependencies.
- The rchefo Marketplace publisher must be verified before submitting the numeric VSIX with the prerelease option. The manual RC4 VSIX is a separate download. Avoid enabling paid services.
- The [old distribution template](../release/distribute.yml) is historical and inactive. Never activate it for this release. The public workflows and independent local review take precedence.

The installed application has no online signature check or telemetry. Verify outside the log-processing path. The preview is intended for feedback and has no independent certification.
