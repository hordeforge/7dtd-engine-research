# Web authentication and session

Generated from [`data/admin/webserver-auth-session.json`](../../data/admin/webserver-auth-session.json). Do not edit.

[Atlas](../../README.md) / [admin](README.md) / [7 Days to Die dedicated server](../meta/dedicated-server.md) / [Admin slice dispatcher](admin-overview.md)

Web requests are handled anonymously or through userpass, Steam OpenID or userId login routes, create an authenticated session with a sid cookie and matching IP, and drop back to anonymous on logout or sid or IP mismatch.

[Open in the simulator](https://hordeforge.github.io/7dtd-engine-research/#/m/webserver-auth-session)

Reviewed: a second reader compared every transition with the corpus document.

| Kind | Level | States | Transitions | State variable |
| --- | --- | ---: | ---: | --- |
| protocol | 2 (Feature) | 6 | 13 |  |

![Web authentication and session](../../svg/admin/webserver-auth-session.svg)

```mermaid
stateDiagram-v2
    state "Anonymous" as s0
    state "UserPass login" as s1
    state "Steam redirect" as s2
    state "UserId login" as s3
    state "Steam verification" as s4
    state "Authenticated" as s5
    [*] --> s0
    s0 --> s0: request
    s0 --> s1: userpass-login
    s0 --> s2: steam-login
    s0 --> s3: userid-login
    s2 --> s4: steam-return
    s1 --> s5: credentials-ok
    s4 --> s5: openid-valid
    s3 --> s5: identifier-accepted
    s1 --> s0: credentials-fail
    s4 --> s0: assertion-invalid
    s5 --> s5: valid-session-request
    s5 --> s0: sid-ip-mismatch
    s5 --> s0: logout
```

## States

| State | Value | Kind | Meaning | Sub-machine |
| --- | --- | --- | --- | --- |
| Anonymous |  | initial | The request or client has no authenticated web session and runs at the default permission level. |  |
| UserPass login |  | normal | The client submitted username and password to POST /session for verification. |  |
| Steam redirect |  | normal | The browser was redirected to Steam OpenID for authentication. |  |
| UserId login |  | normal | The client presented a platform identifier in a userId login attempt. |  |
| Steam verification |  | normal | Steam returned an OpenID assertion that the server must validate. |  |
| Authenticated |  | normal | The web session is logged in with a valid sid cookie bound to the client IP. |  |

## Transitions

| # | From | Event | Guard | To | Meaning | Actions | Calls | Source |
| ---: | --- | --- | --- | --- | --- | --- | --- | --- |
| 0 | Anonymous | request |  | Anonymous | An anonymous request proceeds at the default or public permission level. |  |  | [`docs/admin/webserver.md:106`](../../../docs/admin/webserver.md#L106) |
| 1 | Anonymous | userpass-login |  | UserPass login | POST /session with user and pass starts the userpass login route. |  |  | [`docs/admin/webserver.md:107`](../../../docs/admin/webserver.md#L107) |
| 2 | Anonymous | steam-login |  | Steam redirect | GET /session with Steam login starts the redirect route. |  |  | [`docs/admin/webserver.md:108`](../../../docs/admin/webserver.md#L108) |
| 3 | Anonymous | userid-login |  | UserId login | A platform identifier userId login starts the userId route. |  |  | [`docs/admin/webserver.md:109`](../../../docs/admin/webserver.md#L109) |
| 4 | Steam redirect | steam-return |  | Steam verification | The browser returns from Steam OpenID to the verification callback. |  |  | [`docs/admin/webserver.md:110`](../../../docs/admin/webserver.md#L110) |
| 5 | UserPass login | credentials-ok |  | Authenticated | Valid credentials call ConnectionHandler.LogIn and authenticate the session. |  |  | [`docs/admin/webserver.md:111`](../../../docs/admin/webserver.md#L111) |
| 6 | Steam verification | openid-valid |  | Authenticated | OpenID.Validate succeeds and LogIn authenticates the session. |  |  | [`docs/admin/webserver.md:112`](../../../docs/admin/webserver.md#L112) |
| 7 | UserId login | identifier-accepted |  | Authenticated | The accepted identifier calls LogIn and authenticates the session. |  |  | [`docs/admin/webserver.md:113`](../../../docs/admin/webserver.md#L113) |
| 8 | UserPass login | credentials-fail |  | Anonymous | Failed credentials return the login-failed page and anonymous state. |  |  | [`docs/admin/webserver.md:114`](../../../docs/admin/webserver.md#L114) |
| 9 | Steam verification | assertion-invalid |  | Anonymous | An invalid Steam assertion returns the client to anonymous. |  |  | [`docs/admin/webserver.md:115`](../../../docs/admin/webserver.md#L115) |
| 10 | Authenticated | valid-session-request |  | Authenticated | A request with a valid sid cookie and matching IP stays authenticated. |  |  | [`docs/admin/webserver.md:116`](../../../docs/admin/webserver.md#L116) |
| 11 | Authenticated | sid-ip-mismatch |  | Anonymous | A sid or IP mismatch forces re-authentication back to anonymous. |  |  | [`docs/admin/webserver.md:117`](../../../docs/admin/webserver.md#L117) |
| 12 | Authenticated | logout |  | Anonymous | GET /session logout runs ConnectionHandler.LogOut and returns to anonymous. |  |  | [`docs/admin/webserver.md:118`](../../../docs/admin/webserver.md#L118) |

## Events

| Event | Label | Notes |
| --- | --- | --- |
| `request` | Request at default permission level | An anonymous request is served at the default or public permission level. |
| `userpass-login` | POST session with user and pass | A POST to /session supplies a username and password login route. |
| `steam-login` | GET session Steam login | A GET to /session starts the Steam OpenID redirect login flow. |
| `userid-login` | userId login | A session login starts with a platform identifier userId. |
| `steam-return` | Return from Steam OpenID | The browser returns from Steam OpenID to the verification callback. |
| `credentials-ok` | Credentials ok | Userpass credentials validate and ConnectionHandler.LogIn creates the session. |
| `openid-valid` | OpenID validate ok | Steam OpenID assertion validation succeeds and LogIn creates the session. |
| `identifier-accepted` | Identifier accepted | The platform identifier login is accepted and LogIn creates the session. |
| `credentials-fail` | Credentials fail | The userpass login fails and the browser receives the login-failed page. |
| `assertion-invalid` | Steam assertion invalid | The Steam OpenID assertion is invalid and the browser returns to anonymous. |
| `valid-session-request` | Valid sid and matching IP | A request carries a valid sid cookie from the matching client IP and stays authenticated. |
| `sid-ip-mismatch` | sid or IP mismatch | The session cookie or client IP no longer matches, so the request must re-authenticate. |
| `logout` | GET session logout | A GET to /session logs out through ConnectionHandler.LogOut and returns to anonymous. |

## Sources

| Function | Evidence | Document |
| --- | --- | --- |
| `Webserver.ConnectionHandler::LogIn` | source | [`docs/admin/webserver.md`](../../../docs/admin/webserver.md) |
| `Webserver.ConnectionHandler::IsLoggedIn` | source | [`docs/admin/webserver.md`](../../../docs/admin/webserver.md) |
| `Webserver.ConnectionHandler::LogOut` | source | [`docs/admin/webserver.md`](../../../docs/admin/webserver.md) |
| `Webserver.UrlHandlers.SessionHandler::HandleRequest` | source | [`docs/admin/webserver.md`](../../../docs/admin/webserver.md) |
| `Webserver.Web::DoAuthentication` | source | [`docs/admin/webserver.md`](../../../docs/admin/webserver.md) |

## Notes

- The sid cookie is set HttpOnly with path / and session validation checks IsLoggedIn(sessionId, ip).
- Steam OpenID remote verification is external and remains a residual.
