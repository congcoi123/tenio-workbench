# @TITLE@

@DESCRIPTION@

This starter shares one in-memory board among local demo guests. The server owns edits and publishes revisioned
snapshots. Desktop uses LibGDX and the official TenIO SDK with Zero. Web uses Canvas and native WebSocket with
MessagePack, with the codec included locally.

## Run locally

Install JDK 21, Maven 3.9 or newer, and Python 3. From the project root:

```sh
mvn clean install
mvn -pl server exec:java
```

When Core is running, open two terminals in the project root:

```sh
# Terminal 2
mvn -pl desktop exec:java

# Terminal 3
python -m http.server 8080 --directory web
```

On macOS, set `MAVEN_OPTS="-XstartOnFirstThread"` for the desktop command. Open http://localhost:8080 and click
**Connect**, using `ws://127.0.0.1:8033/`. Both clients should show revision 0 on a new server.
@ACTION@. Verify both clients update. Press **R** on desktop or **Connect** in the browser to rejoin and get a
fresh snapshot.

The Maven build uses Core 1.1.0 and SDK 1.0.0. If Maven Central is unavailable or the artifacts have not propagated,
install the matching releases from the [Core](https://github.com/congcoi123/tenio-core) and
[SDK](https://github.com/congcoi123/tenio-java-client-sdk) repositories locally. The SDK has its own `sdk/pom.xml`.

## Build further

See [Commands and events](docs/COMMANDS-AND-EVENTS.md) for the bootstrap, routing policy and manual SDK listeners.

Read [AGENTS.md](AGENTS.md) and the included **@SKILL@** skill. Start by implementing one additional interaction and
trying it in both clients. Source for the browser client is under `web/`. Maven `validate` runs Checkstyle.

The server binds to loopback by default. Before hosting remotely, add application authentication and authorization,
choose durable persistence and recovery semantics, and configure TLS/WSS. GitHub Pages can serve the static browser
files over HTTPS. The Java server needs its own host.
