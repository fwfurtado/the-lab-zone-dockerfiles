# Reloader

Downstream rebuild of Stakater Reloader v1.4.22 (Apache-2.0), pinned to
upstream commit 93bac9d625556bdbd7323616fe1b05072072cdda.
No application source patches or RBAC changes. Retain /manager entrypoint,
nonroot UID/GID 65532, port 9090 and OSS edition, matching upstream.
The chart remains 2.2.17 in GitOps; image replacement is a separate PR.

## Security gate

Operator Trivy scan on 2026-12-09 reported 23 findings (15 MEDIUM, 8 HIGH,
0 CRITICAL) in the official Go binary; Debian packages had zero findings.
The first rebuild's CI rootfs scan still found eight HIGH in the Go binary
with Go 1.27.4 and x/net v0.62.0; Debian again had zero findings.
Update Go 1.26.8 to 1.27.5, x/net v0.56.0 to v0.64.0 and x/text v0.39.0
to v0.44.0 (required by x/net v0.64.0). These target the reported fixes;
the actual resolved graph and scanner results determine acceptance.
No vulnerability exceptions. The build uses a distroless static nonroot
runtime, with the same binary path as upstream.

The upstream Makefile unit-test scope is ./internal/... ./pkg/...
./test/e2e/utils/... . The full E2E suite requires Kind and is separate. The unit-test scope also
uses a real API (leader election, namespace and Deployment operations).
The test stage starts a disposable envtest 1.36.0 control plane and passes
its private kubeconfig to the upstream suite; no existing cluster is used.
The helper has its own Go module so it does not change the runtime graph.
No CSI/Argo controllers, kubelet or scheduler are started; full E2E remains
necessary to validate those integrations.
The Dockerfile forces unit tests, build, and rootfs scan before final
image export; publication workflow reruns scan without cache.
The shared validate.yaml workflow builds and scans on PRs without push,
and runs the image-specific runtime contract check. Publication remains
separate; do not merge before CI validation passes. No cluster changes in this PR.

## Local validation

On trusted Linux amd64 builder:

```sh
docker build --platform linux/amd64 --no-cache --progress=plain -t reloader:local ./reloader
trivy image --scanners vuln --severity MEDIUM,HIGH,CRITICAL --ignore-unfixed=false --exit-code 1 reloader:local
docker image inspect reloader:local --format '{{json .Config}}' | jq '{User,Entrypoint,ExposedPorts}'
```

Expect tests pass, both scans zero MEDIUM/HIGH/CRITICAL, /manager,
65532:65532 and 9090/tcp. Check go version -m log, upstream commit,
resolved module graph and base image digests. Base image tags and
resolved Go graph are not fully lock/digest pinned; record evidence
before deployment. Do not use docker run --help as a functional gate:
controller may initialize Kubernetes client before parsing args.
Rootfs and image scanner results may differ; require both pass.

## Publication and deployment handoff

After authorized merge, existing publish workflow builds and publishes
ghcr.io/fwfurtado/reloader with semver tag and latest. Verify successful
workflow, exact published amd64 image digest, and scan the published
digest again. Do not deploy latest or guess the version/digest.
Use separate GitOps PR to override only image repository/digest in
chart 2.2.17. Preserve watchGlobally, explicit opt-in, annotations,
ignoreJobs, ignoreCronJobs, RBAC, and ServiceAccount.

Before GitOps merge, run isolated Kind functional tests using the
exact rendered chart and published image: two consecutive ConfigMap
updates and two Secret updates trigger rollouts of opted-in consumers,
no rollout without opt-in, opted-in Jobs/CronJobs remain unchanged,
no batch Forbidden errors; confirm batch RBAC absent and health probes
pass. Test Home Assistant Operator compatibility separately without
unapproved production restarts. Verify Management and Prod after merge.
No claim of zero vulnerabilities or runtime compatibility until tests
actually pass. Roll back via GitOps to the last reviewed image if needed;
official v1.4.22 has known findings, so rollback is a temporary risk decision.
