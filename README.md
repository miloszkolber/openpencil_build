# openpencil_build

The custom Cloud and MCP image publication workflows are paused. For new self-hosted deployments, use the [official Cloud image and setup guide](https://github.com/open-pencil/open-pencil/tree/v0.18.0/packages/docs/cloud/self-hosting). The recipes below remain available for reference and recovery. Native Cloud MCP replaces the bridge for interactive editing, not for headless design work.

The downstream OpenPencil image was built from upstream mainline release source and published to GHCR as `latest` plus version tags.

| Deliverable | Source | Image |
| --- | --- | --- |
| OpenPencil | [`cloud/Dockerfile`](cloud/Dockerfile), upstream release archive | `ghcr.io/miloszkolber/openpencil` |
| Local stack | [`deploy/compose.yaml`](deploy/compose.yaml) | PostgreSQL, SeaweedFS, bucket initializer, Mailpit |
| MCP bridge | [`mcp/`](mcp/README.md) | Live Cloud collaboration MCP for remote agents |

## Former build and release policy

Before publication was paused, the image workflow checked for new upstream releases daily and built on relevant pushes, pull requests and manual dispatch. The retained workflow implements the checks described below. Scheduled Dependabot version updates are no longer configured.

Each check resolves the newest non-draft OpenPencil release by semver across stable and prerelease tags, then downloads that release commit's source archive. A beta newer than the latest stable is eligible. A scheduled run rebuilds only when that release's version or `latest` tag is missing; an unchanged release is reported and skipped. Manual dispatch can pin any published tag, including a beta, and always rebuilds on request.

The source extractor copies relative links to regular files inside the archive, including the release's crate license links, without creating symlinks on disk. It rejects escaping links, hard links and special files.

The build refreshes dependencies instead of trusting the release lockfile alone. It runs `bun update` within the release's declared ranges, builds the packages and their generated assets, then runs the Cloud unit tests before bundling the final server and site. Base images are resolved to linux/amd64 digests on every build.

A candidate must pass the Cloud unit tests and a real smoke stack with PostgreSQL, SeaweedFS and the built server before publication. The smoke stack checks `/health`, `/ready` and the `/welcome` page.

Publication writes the exact release version (`0.17.0-beta.2`, for example) and moves `latest` to the newest mainline release, including a beta. A manual build of an older release publishes only its version tag and never moves `latest` backwards. The runtime is a distroless Node 22 image with no shell or package manager.

Pull requests build and smoke-test without logging in or publishing. Publication is not deployment.

## MCP bridge

[`mcp/`](mcp/README.md) is a long-running MCP service that joins a Cloud document's collaboration room as an editing peer. It exposes the OpenPencil tool registry to remote MCP clients such as opencode, and edits appear live in the browser. It authenticates through Cloud device authorization and saves revisions after a quiet period or on request.

## Self-hosting

[`deploy/`](deploy/README.md) starts the image with preconfigured PostgreSQL, SeaweedFS, bucket initialization and Mailpit. [`cloud/configuration.md`](cloud/configuration.md) documents the startup variables, secrets and TOML sections.

## Local build

```sh
python3 scripts/resolve_release.py --output .build/release.json
python3 scripts/fetch_source.py --release .build/release.json --destination .build/source
python3 scripts/bases.py --dockerfile cloud/Dockerfile \
  --output .build/bases.json --rewrite .build/Dockerfile
docker build --pull --file .build/Dockerfile \
  --tag ghcr.io/miloszkolber/openpencil:local .build/source
bash cloud/smoke.sh ghcr.io/miloszkolber/openpencil:local
```

`.build/` is generated and ignored. Never commit a release archive or a refreshed lockfile. The upstream project owns OpenPencil behavior; this repository owns only the build recipe, resolved inputs, checks and publication.

## Documentation

[`openspec/`](openspec/README.md) is the planning tree: implemented contracts, deferred work and maintenance notes. [`cloud/README.md`](cloud/README.md) owns image and build details.
