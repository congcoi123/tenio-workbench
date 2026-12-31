# Server and protocol patterns

## Startup, components and scheduling

Follow the server mode recorded in the project README and AGENTS.md.

| Mode | Register server components |
| --- | --- |
| Standalone | Start with `ApplicationLauncher.run` and `@Bootstrap`. Put TenIO components, factories, handlers and commands inside the bootstrap scan path. |
| Spring Boot | Start through the TenIO Spring Boot starter. Use the role annotations in `com.tenio.spring.boot.annotation` so Spring discovers the components and the starter registers them with TenIO. |
| Micronaut | Use TenIO role annotations on Micronaut singletons and keep Micronaut annotation processing enabled. |
| Quarkus | Use TenIO role annotations on CDI beans and include the beans in the `TenioComponents` producer. |
| Vert.x | Use TenIO role annotations and supply the component instances when constructing the `TenioVerticle`. |

In Spring Boot mode, import class-level annotations such as `@EventHandler` and `@ClientCommand` from `com.tenio.spring.boot.annotation`. The starter fails startup if it discovers a class that directly uses a Core registration annotation without a matching Spring bean. Explicitly registered Spring singletons can use the Core annotations. Use `tenio.validation-packages` to include additional application packages outside the defaults.

For each overridden extension point, register one active implementation. Check the startup extension-point and client command listings to confirm the registration.

Use profile constants already exposed by the project. Core's known built-in profiles include `monitor`, `metrics`, `history` and `performance`; verify current behavior before enabling them. Treat a name such as `default` as an ordinary application profile, not an implicit restriction on unrestricted components. Core XML requires a nonempty profile selection; annotation profile restrictions default to unrestricted. Selection is startup configuration, not runtime toggling.

Use public, parameterless instance methods on managed beans for `@Scheduled`. The known annotation supports `intervalSeconds`, `initialDelaySeconds`, five-field numeric `cron`, `zone`, optional `threadName`, and `profile`. An interval is a delay after the previous invocation completes. Define scheduling values as private static constants. Do not invent a `name` parameter, resurrect XML schedules, or create a `SchedulerService`/executor per task. Inspect the current annotation before use.

## Named listeners and authentication

Start with `Server schemaVersion="2"` XML and `<Network><Transports>`: use a named `nio-tcp`
provider for Stream, `netty-websocket` for Message and an optional `nio-udp` Datagram provider
with `depends-on="game"`. Provider-specific options belong to that listener. Reject unknown or
invalid configuration before startup; use the current Core configuration reference for defaults.

The `EventConnectionEstablishedResult<DataCollection>` handler receives `ConnectionAdmission<DataCollection>`.
A refusal (including address, player capacity or concurrent-admission capacity) must not authenticate;
pre-registration refusal exposes peer metadata only. For accepted admission, validate both the initial
message and registered Connection, authenticate the application identity, then `api().login(identity, connection)`.
Do not derive account identity from a transport or a display name. Demo guests may deliberately use
an unshared Connection ID for an ephemeral identity. Retained Player recovery uses an application-issued
credential, not a duplicate name. Core's Player lifecycle owns the authenticated incarnation;
Connection owns the physical reliable endpoint. Use `connectionResponse()` for explicit authentication
and recovery replies; use `response()` with Player recipients for authenticated gameplay.

## Application-owned wire protocol

Use one schema with named command/key constants. Specify numeric widths, required/optional fields and size bounds. Keep `op` an application convention, not a reserved framework field. SDK `sendCommand(short, DataMap)` copies top-level fields and sets a short `op`; `send(DataMap)` preserves an application's supplied envelope. Match the installed SDK's behavior against the server policy.

Keep SDK `DataMap`/`DataArray` on clients and Common `ZeroMap`/`ZeroArray` or MessagePack types on the server. Use the official SDK codecs; do not recreate `WireMap`, `WireArray`, `WireCodec` or conversion layers without a demonstrated missing requirement. Check optional SDK fields with `contains()` before strict getters. Server typed Zero getters require the encoded width; accept only the widths deliberately included in the protocol.

Zero-only resolver example for a protocol permitting a byte or short opcode (extend the format dispatch before using this in a desktop/web application):

```java
import com.tenio.common.data.DataCollection;
import com.tenio.common.data.zero.ZeroMap;
import com.tenio.core.bootstrap.annotation.Component;
import com.tenio.core.command.client.ClientCommandPolicy;

/**
 * Resolves the application's explicitly supported opcode widths.
 */
@Component
public final class ApplicationCommandPolicy implements ClientCommandPolicy {
    private static final String OPERATION = "op";

    @Override
    public CommandRequest applyPolicy(DataCollection message) {
        if (!(message instanceof ZeroMap map) || !map.containsKey(OPERATION)) {
            return null;
        }
        Object value = map.getZeroElement(OPERATION).getData();
        if (!(value instanceof Byte) && !(value instanceof Short)) {
            return null;
        }
        return new CommandRequest(((Number) value).shortValue(), map);
    }
}
```

Narrow opcode widths if the schema requires short only. Reject malformed payloads without treating display names as authentication. This example alone does not support the required browser MessagePack path.

For the default desktop/web application, resolve both Common Zero and MessagePack inputs. Validate MessagePack's normalized numeric values and range deliberately, then convert field values into application request/domain values without reserializing the payload or duplicating SDK containers. Do not pass a MessagePack object into a handler typed exclusively as `ZeroMap`. Use format-neutral handlers or explicit per-format adapters into shared services.

Keep response encoding compatible with each recipient. Inspect Core's encoder and negotiated/application format selection; construct appropriate Zero or MessagePack payloads per recipient/group where required. Do not assume broadcasting one `ZeroMap` automatically produces MessagePack for browser participants. Test mixed-format room broadcasts, snapshots, errors and recovery.

## Commands and ordering

Choose command mode deliberately. Core automatic routing requires both registered `@ClientCommand` handlers and a `ClientCommandPolicy` bean. Do not simultaneously implement gameplay dispatch through `EventReceivedMessageFromPlayer` and expect both paths to run. Keep initial login, UDP registration and connection/recovery lifecycle on the relevant event interfaces.

Use named handlers extending `AbstractClientCommandHandler<Player, PayloadType>`. Include short descriptions and choose modes from actual domain requirements:

| Mode | Choose for | Constraint |
| --- | --- | --- |
| INLINE | Short validated input or inexpensive heartbeat work. | Execute on the caller; avoid blocking or expensive work. |
| PLAYER | Ordered requests belonging to one authenticated Player, such as lobby membership operations. | Shared FIFO mailbox across PLAYER commands of the same incarnation; requires a current admitted Connection. |
| ROOM | Mutations needing one room's ordered execution, such as turn commits or canvas clear/fill. | Require current room membership; revalidate at commit. |
| CONCURRENT | Independent bounded work that does not assume Player/Room FIFO ordering. | Protect shared state and reject stale asynchronous results. |

Do not infer authorization or room identity checks from execution mode. Validate them explicitly. Different modes do not create a universal order: INLINE drawing can overtake queued ROOM work. Use one authoritative mutation/revision lock where modes share state, or route all conflicting mutations through one lane. Do not hold that lock during network or database I/O.

Configure `max-pending-player-commands` (default 100) and `max-pending-room-commands` (default 64) in XML; all participating commands share their lane, and a full mailbox rejects the new request without disconnecting the Player. In `@ClientCommand`, `requestsPerSecond = 0` disables its optional limiter; with a positive rate, omitted/zero `burst` uses that rate as capacity. Enforce room-wide bulk limits separately when a per-player limit is insufficient. Prevent a secondary opcode from bypassing an operation's limits. Implement optional `EventPlayerRequestRejected` to observe `MAILBOX_FULL` or `RATE_LIMITED`; the application chooses a protocol response, and the framework leaves the connection open. Define bounded client timeout/feedback.

## Transports and admission

Use reliable TCP/TLS/WebSocket for login, ownership, turns, bulk operations and snapshots. Use UDP for replaceable high-frequency updates only when the application tolerates loss, duplication and reordering. Never claim UDP provides delivery guarantees.

With the standard SDK envelope, register UDP through the `d` payload and apply the application-authenticated routing ID using `setUdpRoutingId(connectionId, udpId, routingId)` before associated sends; the standard envelope uses integer `u`. Match `DatagramPacketPolicy` with the client envelope. Issue registration credentials over authenticated reliable transport. Keep primary reliable-read heartbeats separate from UDP NAT keepalives. The configured Datagram companion must explicitly `depends-on` an eligible named Stream or Message listener (comma-separated names are OR alternatives); authenticate each association against the exact current reliable Connection. A Player has one replaceable primary reliable Connection, which may be absent during recovery.

Inspect current `OutboundQueuePolicy` and `DeliveryOptions` before selecting admission/replacement/expiry behavior. Use provider-neutral `DeliveryRoute` and `DeliveryOptions` to express reliable delivery or a preference for a Datagram route. Never bake provider names or policy-specific thresholds into shared application queues; inspect the actual queue policy and artifact.

Keep hard queue bounds general. Distinguish policy rejection, capacity rejection and unexpected exceptions; preserve diagnostics for unexpected failures. Use current transport-independent outbound admission and the exact selected owner, never redirect uncertain writes across routes. Delivery admission is not end-to-end acknowledgement.
