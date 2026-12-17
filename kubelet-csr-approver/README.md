# kubelet-csr-approver

Downstream rebuild of PostFinance kubelet-csr-approver v1.2.16 (Apache-2.0), pinned to upstream commit 789fb56500e575cbf8beef04aea7442b1775993a. This is a build recipe, not a separate GitHub fork.

## Security changes

- golang.org/x/net: v0.57.0 to v0.64.0 (seven findings reported by Trivy; the first rebuild's v0.62.0 still had findings in CI).
- golang.org/x/text: v0.40.0 to v0.44.0 (CVE-2026-56851; v0.44.0 is required by x/net v0.64.0).
- Go builder 1.27.5 (CVE-2026-97054; the first rebuild's 1.27.4 still had findings in CI); Trivy 0.77.0; distroless nonroot runtime.

The final module graph is resolved by Go. Inspect go version -m in the build log. No CVE exceptions are configured.

The Dockerfile dependency chain requires source, vet/tests (envtest), build, runtime candidate and rootfs scan to succeed before the final image can be exported. The existing publish workflow discovers the new directory, versions and publishes it to ghcr.io/fwfurtado/kubelet-csr-approver. It disables scan-stage cache for this image only.

## Validation before merge

Run on a trusted Linux amd64 builder:

```sh
docker build --no-cache --target test ./kubelet-csr-approver
docker build --no-cache -t kubelet-csr-approver:local ./kubelet-csr-approver
docker run --rm kubelet-csr-approver:local --help
trivy image --scanners vuln --severity MEDIUM,HIGH,CRITICAL --exit-code 1 kubelet-csr-approver:local
```

Verify image tags, setup-envtest version and test assets are available, all tests pass, and the final image scan finds no MEDIUM/HIGH/CRITICAL issues. The rootfs scan and image scan are not necessarily identical; validate both. The current publication workflow runs on main, not pull requests. Do not merge until local validation passes. Base image tags and Go dependency resolution are not fully digest/lock pinned. Record resolved digests and module graph before deployment.

Use the published image digest (not latest) in GitOps after validation. Verify GHCR access and Kubernetes 1.36.2 compatibility. This build does not fix upstream's IP-only CSR identity binding limitation. Do not enable Talos TLS bootstrap until the security review and positive/negative approval tests pass. No cluster changes are part of this PR.
