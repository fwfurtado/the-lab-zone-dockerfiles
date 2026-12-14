# Home Assistant

Temporary derivative of the official Home Assistant Container image, for Fire OS 8 and exact foreground media-session matching.

- Base: `ghcr.io/home-assistant/home-assistant:2026.10.3`.
- Package: `androidtv==0.0.75+tido.7` (fork of TiDo12345).
- Source: [fwfurtado/python-androidtv@0b293ec](https://github.com/fwfurtado/python-androidtv/commit/0b293ec20a53994b70ae4f80dff3ccf0635985d0).
- Contribution: [media-session isolation PR](https://github.com/fwfurtado/python-androidtv/pull/1).

The Dockerfile verifies the Git commit and installs only the patched package with `--no-deps`. Home Assistant's existing ADB dependencies and native integration are retained. The official entrypoint, command and config location are inherited. The local version satisfies the integration's `androidtv==0.0.75` requirement.

## Build and validation

```sh
docker build -t local/home-assistant:validation home-assistant
bash home-assistant/validate-image.sh local/home-assistant:validation
```

The validation script reuses the [successful sandbox harness](https://github.com/fwfurtado/python-androidtv/blob/be9981ff4df5b8c3b415670b75389278a75f3cff/sandbox/validate_homeassistant.py). It starts a disposable Home Assistant with synthetic ADB replies and an internal Docker network, checks config flow, entities, playback states, cross-package isolation, and playback/power service dispatch. It does not contact a real Fire TV. The upstream contribution CI and sandbox passed previously; the image has its own PR build and replay gate.

The existing publish workflow publishes `ghcr.io/fwfurtado/home-assistant` with repository SemVer and `latest` tags on main. Use the versioned tag or digest for deployment, not latest. The Home Assistant base version is separate from the repository SemVer. No changes to production GitOps are included.

## Limitations and rollback

The base is pinned by version tag, not digest. A blocking vulnerability scan is not enabled for this image (consistent with the non-hardened catalog entries). Physical-device validation remains pending. A missing media session can still produce `paused` under the existing Fire TV wake-lock heuristic. Once the fix is available in official Home Assistant, revert to its official image; keep configuration and data volumes unchanged. When changing the base or the patch, recheck the native integration requirement and rerun the replay.
