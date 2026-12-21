# Server join authorizer chain

Generated from [`data/admin/platform-auth-authorizer-chain.json`](../../data/admin/platform-auth-authorizer-chain.json). Do not edit.

[Atlas](../../README.md) / [admin](README.md) / [7 Days to Die dedicated server](../meta/dedicated-server.md) / [Admin slice dispatcher](admin-overview.md)

AuthorizationManager.Authorize walks ordered authorizers for a joining player, skipping inactive or platform-mismatched ones, waiting on async results, advancing on accepts and kicking on denials until the chain finishes or allows the player.

[Open in the simulator](https://hordeforge.github.io/7dtd-engine-research/#/m/platform-auth-authorizer-chain)

Reviewed: a second reader compared every transition with the corpus document.

| Kind | Level | States | Transitions | State variable |
| --- | --- | ---: | ---: | --- |
| protocol | 2 (Feature) | 7 | 12 |  |

![Server join authorizer chain](../../svg/admin/platform-auth-authorizer-chain.svg)

```mermaid
stateDiagram-v2
    state "Authorizing" as s0
    state "Run authorizer i" as s1
    state "Wait async result" as s2
    state "Advance chain" as s3
    state "Kicked" as s4
    state "Authorized" as s5
    state "Authorization complete" as s6
    [*] --> s0
    s0 --> s1
    s1 --> s1: skip-authorizer
    s1 --> s2: wait-async
    s1 --> s3: sync-allow
    s1 --> s4: sync-deny
    s1 --> s5: sync-final-allow
    s2 --> s3: authorization-accepted
    s2 --> s4: authorization-denied
    s3 --> s1: more-authorizers
    s3 --> s5: chain-exhausted
    s5 --> s6
    s4 --> s6
    s6 --> [*]
```

## States

| State | Value | Kind | Meaning | Sub-machine |
| --- | --- | --- | --- | --- |
| Authorizing |  | initial | PlayerLogin entered AuthorizationManager.Authorize and the client was added to clientsInAuthorization. |  |
| Run authorizer i |  | normal | tryAuthorizer invokes the current authorizer and inspects its EAuthorizerSyncResult. |  |
| Wait async result |  | normal | An async platform or EAC authorizer is running and will call back later. |  |
| Advance chain |  | normal | The chain is ready to move to the next authorizer index after an accept. |  |
| Kicked |  | normal | The join was denied and the client is kicked through the PlayerDenied path. |  |
| Authorized |  | normal | playerAllowed accepted the player and upgrades the connection to the full connection. |  |
| Authorization complete |  | final | The join authorization flow reaches its terminal accept or kick outcome. |  |

## Transitions

| # | From | Event | Guard | To | Meaning | Actions | Calls | Source |
| ---: | --- | --- | --- | --- | --- | --- | --- | --- |
| 0 | Authorizing | automatic |  | Run authorizer i | AuthorizationManager.Authorize starts the chain by calling tryAuthorizer for index i. |  |  | [`docs/admin/platform-auth.md:179`](../../../docs/admin/platform-auth.md#L179) |
| 1 | Run authorizer i | skip-authorizer |  | Run authorizer i | An inactive or platform-mismatched authorizer is skipped and the index increments. |  |  | [`docs/admin/platform-auth.md:180`](../../../docs/admin/platform-auth.md#L180) |
| 2 | Run authorizer i | wait-async |  | Wait async result | When the authorizer returns WaitAsync(0), tryAuthorizer returns and waits for a callback. |  |  | [`docs/admin/platform-auth.md:181`](../../../docs/admin/platform-auth.md#L181) |
| 3 | Run authorizer i | sync-allow |  | Advance chain | When the authorizer returns SyncAllow(1), the chain moves to the next authorizer. |  |  | [`docs/admin/platform-auth.md:182`](../../../docs/admin/platform-auth.md#L182) |
| 4 | Run authorizer i | sync-deny |  | Kicked | When the authorizer returns SyncDeny(2), KickPlayerForClientInfo kicks the player. |  |  | [`docs/admin/platform-auth.md:183`](../../../docs/admin/platform-auth.md#L183) |
| 5 | Run authorizer i | sync-final-allow |  | Authorized | When the authorizer returns SyncFinalAllow(3), the player is allowed immediately. |  |  | [`docs/admin/platform-auth.md:184`](../../../docs/admin/platform-auth.md#L184) |
| 6 | Wait async result | authorization-accepted |  | Advance chain | An async authorizer callback with AuthorizationAccepted advances the chain. |  |  | [`docs/admin/platform-auth.md:185`](../../../docs/admin/platform-auth.md#L185) |
| 7 | Wait async result | authorization-denied |  | Kicked | An async authorizer callback with AuthorizationDenied kicks the player. |  |  | [`docs/admin/platform-auth.md:186`](../../../docs/admin/platform-auth.md#L186) |
| 8 | Advance chain | more-authorizers |  | Run authorizer i | When another authorizer remains at index i plus 1, the chain runs again. |  |  | [`docs/admin/platform-auth.md:187`](../../../docs/admin/platform-auth.md#L187) |
| 9 | Advance chain | chain-exhausted |  | Authorized | When index i plus 1 is past the end, playerAllowed accepts the player. |  |  | [`docs/admin/platform-auth.md:188`](../../../docs/admin/platform-auth.md#L188) |
| 10 | Authorized | automatic |  | Authorization complete | The accepted player gets UpgradeToFullConnection and PlayerLoginAnswer allowed. |  |  | [`docs/admin/platform-auth.md:189`](../../../docs/admin/platform-auth.md#L189) |
| 11 | Kicked | automatic |  | Authorization complete | The denied player receives the PlayerDenied or kick packet and exits authorization. |  |  | [`docs/admin/platform-auth.md:190`](../../../docs/admin/platform-auth.md#L190) |

## Events

| Event | Label | Notes |
| --- | --- | --- |
| `skip-authorizer` | Skip inactive or platform mismatch | The authorizer is inactive or its platform restriction mismatches the joining player, so the index increments. |
| `wait-async` | WaitAsync result | The authorizer returns WaitAsync and will call back later through IAuthorizationResponses. |
| `sync-allow` | SyncAllow result | The authorizer returns SyncAllow and the chain advances to the next authorizer. |
| `sync-deny` | SyncDeny result | The authorizer returns SyncDeny and GameUtils.KickPlayerForClientInfo is called. |
| `sync-final-allow` | SyncFinalAllow result | The authorizer returns SyncFinalAllow and playerAllowed runs immediately, skipping remaining authorizers. |
| `authorization-accepted` | IAuthorizationResponses.AuthorizationAccepted | An async authorizer calls back with AuthorizationAccepted so the chain advances. |
| `authorization-denied` | IAuthorizationResponses.AuthorizationDenied | An async authorizer calls back with AuthorizationDenied and the player is kicked. |
| `more-authorizers` | More authorizers remain | The incremented index still points at another authorizer, so tryAuthorizer runs again. |
| `chain-exhausted` | Index past end of chain | The incremented index is past the last authorizer, so playerAllowed accepts the player. |

## Sources

| Function | Evidence | Document |
| --- | --- | --- |
| `AuthorizationManager::Authorize` | source | [`docs/admin/platform-auth.md`](../../../docs/admin/platform-auth.md) |
| `AuthorizationManager::tryAuthorizer` | source | [`docs/admin/platform-auth.md`](../../../docs/admin/platform-auth.md) |
| `AuthorizationManager::playerAllowed` | source | [`docs/admin/platform-auth.md`](../../../docs/admin/platform-auth.md) |
| `GameUtils::KickPlayerForClientInfo` | source | [`docs/admin/platform-auth.md`](../../../docs/admin/platform-auth.md) |

## Findings

Verified differences and oddities recorded by the corpus.

- Authorizers run ascending by Order from 20 through the Steam and EOS entries, with NativePlatformAuthorizer at 400 and CrossplatformAuthorizer at 490 async.

## Notes

- playerAllowed is idempotent when ClientInfo.loginDone is already true and removes the client from clientsInAuthorization first.
- The kick path delays the actual disconnect by 0.5 seconds so the deny package reaches the client first.
