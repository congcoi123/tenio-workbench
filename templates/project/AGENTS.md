# Project guidance

Read [the selected skill](SKILL.md) before expanding this starter.
Follow [the shared TenIO implementation references](guides/architecture.md) and
[Java coding conventions](guides/coding-conventions.md). Run Maven validation before delivery.
Use [commands and events](docs/COMMANDS-AND-EVENTS.md) when adding client commands, login flow or event handlers.

Keep server rules authoritative and preserve one shared protocol across the SDK's desktop Zero path and browser
WebSocket/MessagePack. Verify changes with both clients in the same workspace. Follow the existing explicit imports,
braces, naming and JavaDoc style. Android and iOS are optional. Keep application services outside TenIO Core.

This starter uses a browser-native Canvas client. If migrating to a shared LibGDX renderer through TeaVM,
keep MessagePack over WebSocket and prove browser-to-Core interoperability before replacing the working client.
