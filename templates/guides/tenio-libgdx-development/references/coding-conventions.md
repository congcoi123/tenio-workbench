# Java coding conventions and enforcement

## Apply a concrete Java standard

Use these enterprise-style Java conventions for newly generated projects. There is no single universal enterprise Java style; apply this explicit baseline consistently and preserve an existing project's enforced style unless a migration is requested.

| Element | Convention |
| --- | --- |
| Packages | Lowercase domain-oriented names, such as `com.tenio.example.server.command`; do not use underscores or mixed case. |
| Classes, interfaces, records and enums | Descriptive UpperCamelCase names, such as `MoveTokenCommand`, `CanvasSnapshot`, `RoomRepository` and `MatchPhase`. |
| Methods, fields, locals and parameters | Descriptive lowerCamelCase names; verb-led methods and `is`/`has`/`can` for boolean queries. Avoid cryptic abbreviations and single-letter names outside tiny conventional loops. |
| Constants and enum values | UPPER_SNAKE_CASE; keep constants private unless they form a deliberate shared/public contract. Name protocol codes, keys, limits, timeouts, dimensions and thresholds. |
| Implementation classes | Use role-specific names such as `JdbcRoomRepository` or `DesktopNetworkTransport`; add `Impl` only when the project convention and responsibility justify it. |
| Dependencies/imports | Declare every used type/import explicitly. Ban normal and static wildcard imports and remove unused imports. Do not replace imports with fully qualified names throughout method bodies. |
| Layout | Four-space indentation, eight-space continuation, 120-column lines, one statement per line, one top-level type per file and braces on all control-flow bodies. |
| Types | Use explicit types in public APIs. Prefer explicit local types unless `var` is already conventional and the inferred type is immediately clear. Respect the target Java version. |
| Documentation | Document public/protected types, constructors and methods, parameters, returns and relevant exceptions. Explain ownership, thread safety and ordering when material. Use inherited docs for true overrides where appropriate. |
| Design | Keep fields private, initialize instance-owned state in constructors, use constructor injection where supported, prefer immutable values, and separate handler/service/domain/transport/persistence responsibilities. Do not add framework-incompatible constructors. |
| Errors/logging | Use TenIO Common AbstractLogger/SystemLogger where appropriate; guard the matching log level before constructing arguments. Retain causes, close resources and log actionable lifecycle/failure information without credentials or per-frame noise. |

Keep framework imports explicit, including annotation classes and SDK event types. Use explicit named static imports only when they improve clarity. Keep Java 7 SDK-compatible code free of records, pattern matching, lambdas and newer standard-library APIs; do not force Java 7 on a Java 21 server application.

## Constructor initialization and logging

- Initialize instance-owned fields in constructors, including test fixtures and generated
  examples. Keep field declarations separate from assignment. A delegating constructor uses
  `this(...)` and the terminal constructor initializes the fields exactly once, in their original
  initialization order after superclass construction. Static constants and class-owned shared
  state remain static; interface constants, implicit JVM defaults and anonymous classes that
  cannot declare constructors are not violations.
- Prefer constructor injection, while respecting the host container's injection contract.
  Do not move resources that require an active lifecycle into constructors: for example,
  LibGDX GPU resources still initialize in `create()`, socket connections open in the
  connection lifecycle, and framework-managed fields initialize through their documented hook.
- For server/framework diagnostics, extend TenIO Common `AbstractLogger` or `SystemLogger`
  when the type can appropriately inherit; otherwise compose a dedicated instance. A serialized
  value or an enum must not inherit logger getters merely to log a failure. The common backend
  itself encapsulates logging-provider creation.
- Check `isDebugEnabled()`, `isTraceEnabled()`, `isInfoEnabled()`, `isWarnEnabled()` or
  `isErrorEnabled()` before preparing arguments, concatenating/formatting messages, constructing
  diagnostic objects or acquiring pooled log builders. Internal logger checks are a second
  defense, not a substitute for guarding the call site. Do not hide required work, counters,
  callbacks, exception recovery, shutdown or resource release inside a diagnostic guard.
- Do not use `System.getLogger()`, raw platform logger factories or `printStackTrace()` in
  TenIO server/framework production classes. Deliberate user-facing command output and
  test/benchmark evidence are not diagnostic logs. Do not log untrusted payloads, credentials,
  recovery tokens or arbitrary exception content in network diagnostics.
- The Java Client SDK itself retains its independent logging approach and Java 7 compatibility;
  apply the constructor convention there, but do not add a TenIO Common or server Log4j dependency
  for logging. Desktop/mobile/browser client adapters use a supported platform logging mechanism
  where needed, checking its level when available. Do not force server logging dependencies into
  TeaVM/LibGDX clients.

For example, a server component can defer diagnostic construction:

```java
if (isDebugEnabled()) {
    debug("BOARD_UPDATE", "Revision: ", state.revision());
}
```

This is separate from incrementing the revision or committing the update, which must happen
independently of log settings. The bundled Checkstyle MatchXpath rule rejects named-class or enum instance-field initializers
and instance initializer blocks. Include an appropriate source guard check in the server
verification lifecycle, and verify meaningful behavior with diagnostics disabled. Checkstyle
alone is not proof of correct guard control flow or initialization order.

## TenIO Draw formatting reference

Use four-space member indentation, explicit imports, braces, and a 120-column limit for new Java
project code. Separate JDK imports from project and dependency imports with a blank line and
leave a blank line after the class declaration before the member block. Prefer direct boolean
expressions and returns, add a default to switch statements, and explain intentionally empty blocks
where Checkstyle requires it. The starter keeps its existing JavaDoc and named-constant checks.

The public TenIO Draw snapshot at commit `3504be1` is the reference. Some existing Draw web adapter
classes use two spaces. Follow the local file style when editing those classes and apply the
four-space baseline when generating Workbench Java sources.

## Include executable style enforcement

Copy the bundled `assets/checkstyle.xml` and `assets/.editorconfig` into a new project's root as `checkstyle.xml` and `.editorconfig`. Keep the two configurations aligned. It enforces naming, explicit imports, braces, indentation, constants, whitespace and public/protected JavaDocs. Use a root Maven property resolving the configuration consistently from all modules. Keep source encoding UTF-8.

For a newly generated root POM, define:

```xml
<properties>
    <project.build.sourceEncoding>UTF-8</project.build.sourceEncoding>
    <checkstyle.config.location>${maven.multiModuleProjectDirectory}/checkstyle.xml</checkstyle.config.location>
</properties>
```

Add the plugin under `build/plugins`, not only `pluginManagement`, so checks actually run. Configure a version that supports the project's Java syntax. This is a known pinned baseline; verify availability and test it when generating a project:

```xml
<plugin>
    <groupId>org.apache.maven.plugins</groupId>
    <artifactId>maven-checkstyle-plugin</artifactId>
    <version>3.6.0</version>
    <dependencies>
        <dependency>
            <groupId>com.puppycrawl.tools</groupId>
            <artifactId>checkstyle</artifactId>
            <version>10.21.4</version>
        </dependency>
    </dependencies>
    <configuration>
        <configLocation>${checkstyle.config.location}</configLocation>
        <encoding>UTF-8</encoding>
        <consoleOutput>true</consoleOutput>
        <failOnViolation>true</failOnViolation>
        <includeTestSourceDirectory>true</includeTestSourceDirectory>
    </configuration>
    <executions>
        <execution>
            <id>check-java-style</id>
            <phase>validate</phase>
            <goals>
                <goal>check</goal>
            </goals>
        </execution>
    </executions>
</plugin>
```

For independent POMs without a shared root, resolve the config from that project's own base directory. For multi-module projects with a shared Checkstyle file, run Maven from the root directory. Use `-pl` to select a module and `-am` to include its dependencies. Preserve existing Gradle/Maven style enforcement when it already meets the requirement. Use a Gradle Checkstyle task instead of introducing Maven into an existing Gradle project.

Run `mvn validate` and appropriate compilation/tests. Do not suppress entire checks or relax rules merely to get a green build. Use a narrowly documented suppression only for generated/vendor code or a justified compatibility requirement. Add formatter/EditorConfig configuration only when it agrees with Checkstyle; do not add competing formatters or auto-reformat unrelated files.

Checkstyle covers mechanical rules, not semantic naming quality, correct abstractions, threading or full documentation accuracy. Review these explicitly. Never claim that a passing style check proves architecture or runtime correctness.
