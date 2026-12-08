# syntax=docker/dockerfile:1
ARG GO_VERSION=1.27.3
ARG TRIVY_VERSION=0.77.0
ARG UPSTREAM_COMMIT=789fb56500e575cbf8beef04aea7442b1775993a

FROM golang:${GO_VERSION}-bookworm AS source
ARG UPSTREAM_COMMIT
ENV GOTOOLCHAIN=local CGO_ENABLED=0
WORKDIR /src
RUN git init \
    && git remote add origin https://github.com/postfinance/kubelet-csr-approver.git \
    && git fetch --depth=1 origin "${UPSTREAM_COMMIT}" \
    && git checkout --detach FETCH_HEAD \
    && test "$(git rev-parse HEAD)" = "${UPSTREAM_COMMIT}"
RUN go get golang.org/x/net@v0.62.0 golang.org/x/text@v0.43.0 \
    && go mod tidy \
    && go mod verify

FROM source AS test
RUN go vet ./...
RUN go install sigs.k8s.io/controller-runtime/tools/setup-envtest@v0.25.2
RUN KUBEBUILDER_ASSETS="$(setup-envtest use -p path 1.30.x)" \
    go test -count=1 ./...

FROM test AS build
RUN go build -trimpath -ldflags="-s -w" \
    -o /out/kubelet-csr-approver ./cmd/kubelet-csr-approver/
RUN go version -m /out/kubelet-csr-approver

FROM gcr.io/distroless/static-debian12:nonroot AS candidate
COPY --from=build /out/kubelet-csr-approver /ko-app/kubelet-csr-approver
COPY --from=source /src/LICENSE /LICENSE

FROM aquasec/trivy:${TRIVY_VERSION} AS scan
COPY --from=candidate / /rootfs/
RUN trivy rootfs --scanners vuln \
    --severity MEDIUM,HIGH,CRITICAL \
    --ignore-unfixed=false --exit-code 1 --no-progress /rootfs \
    && touch /scan-passed

FROM candidate AS runtime
LABEL org.opencontainers.image.title="kubelet-csr-approver" \
      org.opencontainers.image.authors="The Lab Zone; upstream PostFinance contributors" \
      org.opencontainers.image.vendor="The Lab Zone" \
      org.opencontainers.image.licenses="Apache-2.0" \
      org.opencontainers.image.url="https://github.com/postfinance/kubelet-csr-approver"
COPY --from=scan /scan-passed /scan-passed
USER 65532:65532
ENTRYPOINT ["/ko-app/kubelet-csr-approver"]
