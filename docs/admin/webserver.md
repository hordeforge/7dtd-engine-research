# Web admin server (dedicated V3.2.0)

**Owns:** the managed `Webserver.*` surface, the HTTP admin/API server a dedicated
server runs when the web dashboard is enabled: request pipeline, session auth,
permission model, REST API host, and Server-Sent Events (SSE) push.
**Not:** `SpaceWizards.HttpListener` internals are managed and mapped in §1.1
(closed 2026-08-12); Steam
OpenID's remote verification (external); the web UI assets (content).
**Evidence:** `Webserver.*` IL (72 types / 413 methods; dump locally with
`tools/src/DumpAll Webserver`, git-ignored). **Hub:** [`INDEX.md`](../INDEX.md).
**Method:** [`re-methodology.md`](../meta/re-methodology.md).

This is a real dedicated-server codepath (the game hosts it in-process on the
admin/web port), distinct from the game wire protocol ([`protocol.md`](../network/protocol.md)).

---

## 1. Architecture

`Webserver.Web` owns a `SpaceWizards.HttpListener.HttpListener` (a third-party
managed HttpListener, not `System.Net`). Requests are pumped **asynchronously**:
each `HandleRequest` callback ends the current `GetContext`, immediately re-arms
`BeginGetContext` (so the accept loop never blocks), then processes the one
request. URL routing is a list of **path handlers** (`AbsHandler` subclasses),
each registered under a URL base path.

```mermaid
flowchart TB
  L[SpaceWizards HttpListener] -->|BeginGetContext loop| HR[Web.HandleRequest]
  HR --> W{GameManager.World ready?}
  W -->|no| S503[503 Service Unavailable]
  W -->|yes| AUTH[Web.DoAuthentication -> permission level]
  AUTH --> COOK[set sid session cookie<br/>HttpOnly, path=/]
  COOK --> APH[Web.ApplyPathHandler: match urlBasePath]
  APH --> RW1[RewriteHandler / -> /files/]
  APH --> RW2[RewriteHandler /app -> /files/index.html]
  APH --> SES[SessionHandler /session/]
  APH --> USR[UserStatusHandler /userstatus]
  APH --> SSE[SseHandler /sse/]
  APH --> FILE[StaticHandler /files/]
  APH --> ICON[ItemIconHandler /itemicons/]
  APH --> API[ApiHandler /api/]
```

Handlers (registered in `RegisterDefaultHandlers`, IL=60, in this order):

| # | Handler | Base path | Role |
|---|---|---|---|
| 1 | `RewriteHandler` | `/` | Rewrites the root to `/files/` (so `/` serves the dashboard) |

### 1.1 `SpaceWizards.HttpListener` internals (managed, closed 2026-08-12)

`SpaceWizards_HttpListener.dll` is a **managed .NET assembly** (88 types, the
classic Mono `System.Net.HttpListener` fork) - the earlier "native/socket
internals" residual label is retracted, same mislabel pattern as the LiteNetLib
row. Dumped surface (algorithm level):

- `HttpListener` (226 methods): `AddPrefix` (IL=168) registers a URI prefix
  with `HttpEndPointManager`; `Start` opens the endpoint listeners; the pump is
  `GetContextAsync` (IL=22) -> `BeginGetContext`/`EndGetContext`; `Close` tears
  down.
- `HttpEndPointManager`: `AddListener`/`AddPrefix` (IL=59/79) route a prefix to
  a per-endpoint `HttpEndPointListener` (host:port) - the **accept loop** that
  spins `Socket.AcceptAsync` and hands each connection to `HttpConnection`.
- `HttpConnection` (30 methods): per-socket state machine - ctor(Socket, epl,
  secure, cert), `Init` (IL=32, optional TLS), the request-head read/parse
  (`ReadRequest`) producing `HttpListenerContext`, keep-alive reuse
  (`get_Reuses`), timeout, and the response write.
- `ChunkStream` / `ChunkedInputStream`: chunked transfer-encoding framing
  (`Chunk` + state machines) for request/response bodies.
- The only native layer underneath is the OS socket behind
  `System.Net.Sockets.Socket` (the same for any .NET socket); that is not
  game logic and stays out of the corpus.

The game's `Webserver.Web` drives only `AddPrefix` + the `BeginGetContext`
pump (above); it does not touch the listener's internals directly, so the
dedicated behavior of the web API is fully captured by the `Web` layer docs.

| 2 | `RewriteHandler` | `/app` | Rewrites `/app` to `/files/index.html` (SPA entry) |
| 3 | `SessionHandler` | `/session/` | Login / logout (userpass, Steam OpenID, userId) |
| 4 | `UserStatusHandler` | `/userstatus` | Current session's identity + permission status |
| 5 | `SseHandler` | `/sse/` | Server-Sent Events push stream |
| 6 | `StaticHandler` | `/files/` | Dashboard static assets (`DirectAccess` + `SimpleCache`); this is the real static mount, reached via the two rewrites |
| 7 | `ItemIconHandler` | `/itemicons/` | Serves generated item icons |
| 8 | `ApiHandler` | `/api/` | Hosts REST APIs (reflection-discovered `AbsRestApi`) |

Constants observed: session cookie name `sid`; unauthorized `403`; bad request
`400`; handler exception `500`; world-not-ready `503`. `Web` also exposes
`ServerInitialized`, a `LogBuffer` fed by `SendLog` (for the log API/SSE), and
three `CustomSampler`s (auth / cookie / handler) for profiling.

---

## 2. Authentication and session (state machine)

`ConnectionHandler` holds a `Dictionary<sessionId, connection>`. A session is
established by one of three login routes on `SessionHandler`, keyed by the `sid`
cookie and **validated against the client IP** (`IsLoggedIn(sessionId, ip)`).
`DoAuthentication` resolves each request to a **permission level** (lower = more
privileged, the 7DTD admin-level convention); handlers compare it via
`IsAuthorizedForHandler`.

```mermaid
stateDiagram-v2
  [*] --> Anonymous
  Anonymous --> Anonymous: request<br/>(default/public permission level)
  Anonymous --> UserPass: POST /session (user+pass)
  Anonymous --> SteamRedirect: GET /session Steam login
  Anonymous --> UserId: userId login (platform identifier)
  SteamRedirect --> SteamVerify: return from Steam OpenID
  UserPass --> Authenticated: credentials ok -> ConnectionHandler.LogIn
  SteamVerify --> Authenticated: OpenID.Validate ok -> LogIn
  UserId --> Authenticated: identifier accepted -> LogIn
  UserPass --> Anonymous: fail -> login-failed page
  SteamVerify --> Anonymous: assertion invalid
  Authenticated --> Authenticated: request with valid sid + matching IP
  Authenticated --> Anonymous: sid/IP mismatch (re-auth)
  Authenticated --> Anonymous: GET /session logout -> ConnectionHandler.LogOut
```

`LogIn(ip, username, userId, crossUserId)` records the platform identity (and an
optional cross-play identity) for the session; the resulting permission level
comes from the permission model (§4). The `sid` cookie is set `HttpOnly` with
path `/`.

**Registration tokens (`UserRegistrationTokens`):** the one-time token
store behind the `RegisterUser` API. `CreateToken(playerName, platformId,
crossPlatformId)` (IL=31) first purges expired entries
(`RemoveAll` on `ExpiryTime < Now`), builds a `RegistrationData` carrying
the player identity plus the expiry, and keys it by `Utils.GenerateGuid()`.
`TryValidate(token, out data)` (IL=13) is a `TryGetValue` plus
`ExpiryTime > Now` check - the browser's register page exchanges a valid
token for a real account.

### 2.1 Steam OpenID sub-flow

`SessionHandler.HandleSteamLogin` redirects the browser to Steam's OpenID
endpoint; the return hits `HandleSteamVerification`, which calls
`OpenID.Validate(request)`.

```mermaid
sequenceDiagram
  participant B as Browser
  participant W as Web (SessionHandler)
  participant S as Steam OpenID
  B->>W: GET /session (steam login)
  W->>B: 302 to OpenID.GetOpenIdLoginUrl(returnHost, returnUrl)
  B->>S: authenticate at Steam
  S->>B: 302 back to verification callback (assertion params)
  B->>W: GET callback (openid.* params)
  W->>S: OpenID.Validate: check_authentication (verify assertion)
  S->>W: is_valid:true/false
  W->>W: steamIdUrlMatcher regex -> steamID64
  W->>B: valid gives LogIn + sid cookie, else login-failed page
```

`OpenID` pins Steam's CA + intermediate `X509Certificate2` and matches the
returned identity URL with `steamIdUrlMatcher` to extract the SteamID. The remote
`check_authentication` round-trip to Steam is external (residual).

---

## 3. REST API host and dispatch

`ApiHandler` discovers every `AbsWebAPI` -> `AbsRestApi` subclass by **reflection**
at startup (`apiFoundCallback` matches a ctor taking the parent, else an empty
ctor) and registers each under its route. Per request it runs CORS handling then
dispatches by path and HTTP method.

```mermaid
flowchart LR
  REQ[/api/... request/] --> CORS[ApiHandler.HandleCors]
  CORS --> P{permission level<br/>>= api requirement?}
  P -->|no| F403[403]
  P -->|yes| M{HTTP method}
  M --> GET[AbsRestApi GET handler]
  M --> POST[POST handler]
  M --> OTHER[PUT/DELETE/...]
  GET --> J[JsonCommons -> response]
  POST --> J
```

**Request plumbing:** `RequestContext` is the per-request record
(`RequestPath`, `Method`, the `HttpListenerRequest`/`Response`, plus the
lazily-parsed `QueryParameters` NameValueCollection). `WebUtils` is the
response helper: `WriteText` / `WriteJsonData` (IL=40/26) write a status
code with the right mime, `SendEnvelopedResult` (IL=70) wraps JSON into the
standard envelope, `IsSslRedirected` (IL=15) enforces HTTPS when enabled,
and `GenerateGuid` (IL=6) is the token/id source. `MimeType.GetMimeType(ext)`
(IL=22) resolves file extensions to content types from the static
`mappings` table.

`OpenApiHelpers` + `JsonCommons` render OpenAPI metadata and JSON bodies.
Complete set of concrete APIs under `Webserver.WebAPI.APIs` (each an `AbsRestApi`;
enumerated from the type list, not sampled):

| API group (namespace) | Endpoints |
|---|---|
| `ServerState` | `ServerStats`, `ServerInfo`, `GamePrefs`, `GameStats`, `SandboxSettings` (all four of the preceding extend the abstract base `KeyValueListAbs`, which is **not** itself an endpoint) |
| `WorldState` | `Player`, `Animal`, `Bloodmoon`, `Hostile` (online players / animals / blood-moon state / hostiles; `LiveData.Animals` and `LiveData.Hostiles` feed these) |
| `GameData` | `Item`, `Mods`, `EntityClass` |
| `Permissions` | `WebUsers`, `WebModules`, `WebApiTokens`, `UserPermissions`, `CommandPermissions`, `Whitelist`, `Blacklist`, `RegisterUser` |
| (top-level) | `Command` (run a console command over HTTP; `Webserver.WebAPI.APIs.Command`), `LogApi` (recent log lines from `LogBuffer`), `OpenAPI` (serves the OpenAPI/Swagger spec) |

---

## 4. Permission model

Access is a numeric **permission level** per session (admin-level convention:
lower = more power). Each handler/API/command declares a required level; a request
passes when the session's level is at least as privileged.

```mermaid
flowchart TB
  U[Session identity<br/>username / platform userId] --> WU[WebUsers / UserPermissions]
  T[API token<br/>WebApiTokens / AdminApiTokens] --> LV
  WU --> LV[resolved permission level]
  WL[Whitelist / Blacklist] --> GATE
  LV --> GATE{level <= required?}
  GATE -->|yes| ALLOW[handler runs]
  GATE -->|no| DENY[403]
  WM[WebModules / CommandPermissions] -->|declares required level| GATE
```

- `WebUsers` / `UserPermissions`: map identities to levels.
- `WebApiTokens` / `AdminApiTokens`: token-based access (non-browser clients).
- `WebModules` / `CommandPermissions`: per-module / per-console-command required
  level.
- `Whitelist` / `Blacklist`: allow/deny lists.
- `AdminWebModules` / `AdminWebUsers` (`Webserver.Permissions`): the admin-section
  management surface for the above (per-module records are the nested
  `AdminWebModules/WebModule`: module name + required level, round-tripped via
  `ParseElement` / `Save`).

---

## 5. Server-Sent Events (SSE) lifecycle (state machine)

`SseHandler` keeps a `Dictionary<eventName, AbsEvent>` and a list of `SseClient`s,
plus one **queue thread** (`QueueProcessThread`) woken by an `AutoResetEvent`. A
client opens a long-lived `GET /sse?events=<name>`; the handler registers an
`SseClient` as a listener on the named `AbsEvent`; producers enqueue and signal;
the queue thread flushes to each client's stream.

```mermaid
stateDiagram-v2
  [*] --> Opening
  Opening --> BadRequest: no 'events' query param (400)
  Opening --> NotFound: event name not in dict (400)
  Opening --> Subscribed: AbsEvent.AddListener(SseClient)
  Subscribed --> Streaming: SignalSendQueue -> QueueProcessThread flushes
  Streaming --> Streaming: new event enqueued + signalled
  Streaming --> Closed: client disconnects -> ClientClosed
  Streaming --> Closed: handler throws (500) / Shutdown
  Closed --> [*]
```

`AbsEvent.AddListener` / listener removal on `ClientClosed` manage per-event
subscriptions; `Shutdown` drains the thread. Concrete events subclass `AbsEvent`
(e.g. log stream), each fanning out to its subscribed clients.

---

## 6. Console commands (`Webserver.Commands` + others)

### 6.0 HTTP Command API (`Webserver.WebAPI.APIs.Command`)

REST surface for the same `SdtdConsole` dispatcher used by telnet/stdin
([console-commands.md](../admin/console-commands.md)):

| Method | Handler | Role |
|---|---|---|
| GET | `HandleRestGet` | list known commands / metadata (`writeCommandJson`) |
| POST | `HandleRestPost` | execute a command line under the session's permission level |

Session identity is a `Webserver.WebConnection` (username, endpoint IP, platform
user ids) produced by `Web.DoAuthentication` / `ConnectionHandler.LogIn`. Output
returns through `WebCommandResult` (`SendLine` / `SendLines` / `SendLog`), which
implements the console connection contract so permission gating matches
`AdminTools.CommandAllowedFor` for the bound web user.

Cross-check: in-game package path is `NetPackageConsoleCmdServer` →
`ConnectionManager.ServerConsoleCommand`; web path never uses those packages.


| Command | Type | Role |
|---|---|---|
| `webtokens` | `Webserver.Commands.WebTokens` | Manage web tokens |
| `webpermission` | `WebPermissionsCmd` | Manage web permission levels |
| `invalidatecaches` | `InvalidateCachesCmd` (`Webserver.FileCache`) | Invalidate the web file caches |
| `createwebuser` | `ConsoleCmdCreateWebUser` | Create a web dashboard user account |
| `openiddebug` | `Webserver.Commands.EnableOpenIDDebug` | Enable/disable OpenID debugging |

All five are concrete `ConsoleCmdAbstract` subclasses in the **base
`Assembly-CSharp`** (not mod-added), counted in the 187 total
([console-commands.md](../admin/console-commands.md)). They run through the normal
console/telnet command system, so they are reachable on a headless server without
the browser.

---

## 7. Dedicated relevance and residuals

- **Runs on dedicated** in-process when the web dashboard is enabled; the console
  commands run regardless.
- **Residual (external/black box):** Steam OpenID `check_authentication` (remote
  service); TLS/X509 verification primitives; the dashboard's static web assets
  (content, not loop IL). The `SpaceWizards.HttpListener` internals are managed
  and closed (§1.1).
- **Content:** `WebModules` / permission defaults are config-driven.

---

## Related docs

| Doc | Role |
|---|---|
| [full-surface.md](../meta/full-surface.md) | Where this sits in the whole-assembly map |
| [protocol.md](../network/protocol.md) | The game wire protocol (separate from this HTTP surface) |
| [managers.md](../loop/managers.md) | Other in-process managers |
| [re-methodology.md](../meta/re-methodology.md) | How this was reversed |
| [residuals.md](../meta/residuals.md) | Native/external residuals |

**Newly-reached webserver leaves (2026-08-08 reachability-seed pass):** the call-graph
seeds now include `WebServer.Init` / `GameStartDone` / `WorldShuttingDown` (the
`GameManager.Awake` -> ModEvent-handler boot), so the HTTP stack is reached. Roles are
dump-derived.

| Type | base | key methods |
|---|---|---|
| `ApiToken` | ValueType | TryParse, ToXml |
| `CommandInstance` | Object | console command wrapper |
| `LogEntry` | Object | web log entry record |
| `OpenApiSpec` | ValueType | OpenAPI document builder |
| `WebModule` | ValueType | TryParse, ToXml, FixPermissionLevelsFromKnownModule |
| `WebUser` | ValueType | TryParse, ToXml, ValidatePassword |
| `Map` | Object | MapRendering.Api live map render entry |
| `ResourceHelpers` | Object | OpenManifestResource, GetManifestResourceText |
| `WebMod` | Object | mod web registration record |
| `WebServer` | Object | GameStartDone, Init, WorldShuttingDown |
| `AbstractCache` | Object | InvalidateAllCaches |
| `EntityFilterList` | Object | live-data entity filter |
| `PermissionUtils` | Object | CanViewAllPlayers, CanViewAllClaims |
| `SimpleRedirectHandler` | AbsHandler | HandleRequest |
| `Null` | AbsWebAPI | HandleRequest (null object) |
| `PermissionsApiHelpers` | Object | TryParseId |
| `Animals` | EntityFilterList | predicate (live-data animal filter) |

## V3.5.0 b16 webserver delta

`Webserver.LogBuffer.LogCallback` gains a trailing `LoggerData&` parameter (IL=64,
`il/full-v3.5.0/Webserver/LogBuffer.il.txt:185`) and keeps the same field order
otherwise; `Webserver.Web::.ctor` reaches IL=121
(`il/full-v3.5.0/Webserver/Web.il.txt:45`) with its error path migrated to
`Log.Exception(ex, ..., "WebServer", (SdtdErrorCodes)100102)`; `Webserver.SSE.SseClient`
and the REST handlers changed log formatting/error codes only. No route, auth or
SSE byte shape moved.

## Changelog

- **2026-12-21:** V3.5.0 b16: `Webserver.LogBuffer.LogCallback` IL=64 adds `LoggerData&`; `Webserver.Web::.ctor` IL=121 and REST/SSE handlers migrate log errors to `SdtdErrorCodes`; no route or SSE shape change.
- **2026-08-11:** Webserver IL re-verified: RegisterDefaultHandlers IL=60, UserRegistrationTokens.CreateToken IL=31 / TryValidate IL=13, WebUtils WriteText IL=40 / WriteJsonData IL=26 / SendEnvelopedResult IL=70 / IsSslRedirected IL=15 / GenerateGuid IL=6, MimeType.GetMimeType IL=22 (exact).
- **2026-08-10:** Webserver.Web.RegisterDefaultHandlers IL=60 re-verified (exact).
- **2026-08-08:** Newly-reached webserver leaves narrated (reachability-seed pass).

- **2026-08-08:** AdminWebModules/WebModule per-module record (name + level, ParseElement/Save round-trip).
- **2026-07-28:** WebAPI Command GET/POST + WebConnection session note.

- **2026-07-23:** Initial `Webserver.*` reversal (request pipeline, auth/session + Steam OpenID, REST host, permission model, SSE lifecycle) with state machines.
