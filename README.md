# TenIO Workbench

[Open TenIO Workbench](https://congcoi123.dev/tenio-workbench)

A static project generator for TenIO and LibGDX on desktop and web. Choose Applications, Games, or Development, try the interactive preview, and download a starter ZIP. The generator runs in the browser and does not require an account, AI service, or API key.

The three templates share a small authoritative server. Grid Studio paints and erases tiles, Checkpoint Relay accepts only the next checkpoint, and Connection Lab toggles signals. The generated Java code uses Checkstyle, explicit imports, constructor-owned instance initialization, guarded server diagnostics, and the TenIO Draw Maven layout. The bundled AGENTS.md and coding guide document the SDK/client logging exception. `shared` holds the protocol, `server` runs TenIO Core, and `client-core` holds the shared LibGDX app. `client-desktop` and `client-web` provide platform launchers and transport adapters. The browser client compiles with TeaVM and uses native WebSocket and MessagePack. Desktop clients use the official Java SDK with Zero.

## Choose the server mode

Select a server mode before downloading. The ZIP includes the matching Maven dependency, startup code, and run instructions. All modes use the TenIO 2.0.0 artifacts and Java 21. Until these artifacts are published, install the matching reactor and selected adapter into an isolated Maven repository.

| Mode | Server dependency | Startup and component registration |
| --- | --- | --- |
| Standalone TenIO (default) | `tenio-runtime` | `@Bootstrap` and TenIO component scanning |
| Spring Boot 4.2.0 | `tenio-spring-boot-starter` | Spring Boot lifecycle and TenIO's Spring annotation wrappers |
| Micronaut 4.9.4 | `tenio-micronaut` | Micronaut context and singleton beans |
| Quarkus 3.33.5 | `tenio-quarkus` | Quarkus JVM application and a CDI component list |
| Vert.x 5.0.12 | `tenio-vertx` | TenIO verticle with explicitly supplied components |

You can use any mode with any of the three recipes. The Spring Boot starter checks for Core registration annotations on application classes without a matching Spring bean at startup. The generated Spring Boot project uses the Spring wrappers. The desktop and web clients use the same protocol and transport settings across modes.

## Showcases

- [Game Box Online](https://game-box-online.com)
- [Gold Miner Online](https://www.youtube.com/watch?v=BBv5IQFHLjc)
- [Brick Game Online](https://www.youtube.com/watch?v=nojkJMAfG6Y)
- [TenIO Draw](https://github.com/tengames/tenio-draw), a vibe-coded collaborative drawing app. [Watch the demo](https://youtu.be/_4BLv9Fzpa4).

## Preview locally

```sh
python -m http.server 8000
```

Open http://localhost:8000.

## Publish on GitHub Pages

1. Push the contents of this folder to the root of a GitHub repository on branch `main`.
2. In **Settings → Pages → Build and deployment**, choose **GitHub Actions**.
3. Run **Deploy to GitHub Pages** from the **Actions** tab, or push another commit to `main`. Open the URL shown by the deployment job.

The generator site is static. Each downloaded starter runs its own Java server separately. For a remotely hosted starter web client running over HTTPS, configure a reachable WSS endpoint.

## Work with any coding model

Open the generated project's root `BUILD-WITH-AI.md`, `AGENTS.md`, and `SKILL.md`. They are plain Markdown. If your assistant cannot read files directly, attach them or paste the relevant sections into chat. The selected skill also appears under `.agents/skills/` for tools that discover skills automatically.

## Maintain the templates

Edit shared templates in `templates/project/` and server mode overrides in `templates/runtimes/` and `templates/runtimes.json`, then run `python scripts/build-manifest.py` before committing. Skill sources shipped with the site are under `templates/guides/`. The generated manifest is committed so GitHub Pages can publish the site without a build step. Run `node scripts/verify-starters.mjs` with Node.js 22+ to exercise the actual ZIP materializer for all three recipes and five server modes. The current generated ZIP contains only the shared, server, client-core, client-desktop and client-web modules; dormant alternate client templates are not exported. For live runtime verification, use Java 21, Maven, Node.js 22+ and Python 3.11+ with an isolated repository containing the matching Core, four adapters and SDK artifacts:

```sh
python scripts/check-live-starters.py --maven-repo PATH_TO_TENIO_M2
```

Optionally pass `--core-receipt PATH_TO_RECEIPT_JSON` to require and verify the exact eight Core JAR hashes from a passed release gate. The script generates and extracts real ZIPs, builds all five server modes plus the shared desktop and TeaVM client, uses the official SDK for Stream/Zero and the generated browser MessagePack functions for a real Message connection, and confirms that both peers receive two committed edits at revision 2. Results and logs remain in a unique temporary directory (or pass `--output` with a new directory). This is headless network/packaging verification, not graphical rendering or production capacity acceptance.

The vendored MessagePack library is `@msgpack/msgpack` 3.1.2. Its license is included with the generated browser client.
