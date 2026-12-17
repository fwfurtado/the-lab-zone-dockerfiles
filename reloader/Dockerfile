# syntax=docker/dockerfile:1
ARG GO_VERSION=1.27.5
ARG TRIVY_VERSION=0.77.0
ARG UPSTREAM_COMMIT=93bac9d625556bdbd7323616fe1b05072072cdda

FROM golang:${GO_VERSION}-bookworm AS source
ARG UPSTREAM_COMMIT
ENV GOTOOLCHAIN=local CGO_ENABLED=0
WORKDIR /src
RUN git init \
    && git remote add origin https://github.com/stakater/Reloader.git \
    && git fetch --depth=1 origin "${UPSTREAM_COMMIT}" \
    && git checkout --detach FETCH_HEAD \
    && test "$(git rev-parse HEAD)" = "${UPSTREAM_COMMIT}"
RUN go get golang.org/x/net@v0.64.0 golang.org/x/text@v0.44.0 \
    && go get github.com/go-openapi/swag/yamlutils@v0.27.1 \
    && go mod tidy \
    && go mod verify \
    && go list -m all

FROM source AS test
# Upstream unit tests include real API operations (leader election, watches).
# Run a disposable API server and etcd, not a mock kubeconfig or live cluster.
RUN go install sigs.k8s.io/controller-runtime/tools/setup-envtest@v0.25.2
COPY test-harness /test-harness
RUN cd /test-harness && go mod tidy && go mod verify \
    && go build -o /tmp/reloader-test-harness .
RUN KUBEBUILDER_ASSETS="$(setup-envtest use -p path 1.36.0)" \
    /tmp/reloader-test-harness

FROM test AS build
ARG UPSTREAM_COMMIT
RUN go build -mod=readonly -trimpath \
    -ldflags="-s -w -X github.com/stakater/Reloader/pkg/common.Version=v1.4.22 -X github.com/stakater/Reloader/pkg/common.Commit=${UPSTREAM_COMMIT} -X github.com/stakater/Reloader/pkg/common.Edition=oss" \
    -o /out/manager . \
    && go version -m /out/manager

FROM gcr.io/distroless/static-debian12:nonroot AS candidate
WORKDIR /
COPY --from=build /out/manager /manager
COPY --from=source /src/LICENSE /LICENSE
USER 65532:65532
EXPOSE 9090
ENTRYPOINT ["/manager"]

FROM aquasec/trivy:${TRIVY_VERSION} AS scan
COPY --from=candidate / /rootfs/
RUN trivy rootfs --scanners vuln \
    --severity MEDIUM,HIGH,CRITICAL \
    --ignore-unfixed=false --exit-code 1 --no-progress /rootfs \
    && touch /scan-passed

FROM candidate AS runtime
LABEL org.opencontainers.image.title="reloader" \
      org.opencontainers.image.authors="The Lab Zone; upstream Stakater contributors" \
      org.opencontainers.image.vendor="The Lab Zone" \
      org.opencontainers.image.licenses="Apache-2.0" \
      org.opencontainers.image.url="https://github.com/stakater/Reloader"
COPY --from=scan /scan-passed /scan-passed
