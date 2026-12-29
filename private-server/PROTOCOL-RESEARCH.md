# Protocol research notes — current evidence

## Current status

The repository can extract an IL2CPP dump.cs, but Il2CppDumper reports partial output for this APK:

- Metadata version: 39.
- dump.cs is generated.
- Dummy Assembly-CSharp.dll generation fails because the protected ELF does not map one expected address.
- Therefore the managed symbol inventory is useful for navigation, but it is not a complete decompilation and does not reveal full method bodies.

## Relevant symbols observed

These are signatures from the static symbol inventory, not proof of exact runtime call order:

| Type | Symbol | What the signature establishes |
|---|---|---|
| APIValidator | LoadUserInfo(UserInfo) | A user-info load/validation entry exists. |
| APIValidator | CheckValue(APIType, ... Currency ...) | Currency validation compares server/client currency data. |
| APIValidator | CheckValue(APIType, ... BigCurrency ...) | Big-currency validation compares server/client values. |
| APIValidator | CheckRewardResult(APIType, RewardResultsInfo) | A reward-result validation entry exists. |
| APIValidator | PostLog(...) | A logging method receives client and server values. |
| UserInfoLoad | Load(UserInfo, Action<bool>) | A user-info loading stage has a completion callback. |
| UserInfoLoad | LoadUserInfo(Action<UserInfo>, UserInfo) | A user-info loading entry accepts a callback and user data. |
| UserInfoLoadCurrency | LoadGold(DatabaseManager, UserInfo) | Gold has a database-backed load routine. |
| GoldLedgerValidator | OnLoadFromServer(BigInteger, BigInteger, BigInteger) | The gold ledger receives values explicitly described as coming from the server. |
| DropAmountValidator | ValidateNow(...) | Dungeon currency/equipment drops have a validation path. |
| HackReporter | ReportGoldInvariant(...) | A gold invariant reporting path exists. |

## What is not known yet

- Exact production hostnames, URL paths, HTTP methods, headers, request/response schemas, serialization, signatures, or authentication flow.
- Whether all user-profile fields are downloaded from the service or restored from the local database.
- Whether the client can enter its main scene with a previously saved profile when the service is unreachable.
- Which features are intentionally server-authoritative.
- Whether the official service publishes a supported private-server or modding interface.

No API endpoint names or payload formats are guessed in this project. The generic /api/v1/profiles/... routes in server.py are local development routes only; the game does not call them.

## Safe next steps

1. Obtain a complete, authorized protocol specification or a vendor-provided test/sandbox API, if one exists.
2. On a device/account controlled by the owner, record non-sensitive connection metadata (for example, DNS names and connection failures) to understand whether startup depends on remote services. Do not collect credentials, session tokens, payment data, or private user content.
3. Use app logs and documented debug facilities to identify the exact failing startup stage.
4. Test offline startup only with a backed-up, legitimate local save and the user's own account.
5. Implement local profile storage only after the game's data format and save semantics are understood.

Do not bypass TLS pinning, account authentication, purchase verification, anti-cheat, or server-side reward/currency validation. Do not impersonate the official service. Any replacement backend should be limited to local test data and functions that can be implemented without defeating those controls.


## Additional startup and persistence findings (latest audit)

The corrected focused audit produced a narrower set of candidate classes. The following signatures are visible in the generated symbol reports; they are still declarations, not method-body or runtime-trace evidence.

### Authentication and startup

- `FirebaseManager.SignInGuest(Action<FirebaseTaskState>)`
- `FirebaseManager.SignInGoogle(Action<FirebaseTaskState>)`
- `FirebaseManager.SetToken(Action<FirebaseTaskState>)`
- `FirebaseManager.SetTokenAsync()`
- `FirebaseManager.CheckAndFixDependenciesAsync()`
- `AlarmManager.NetworkCheck_Coroutine()`
- `AlarmManager.RealtimeNetworkReconnect()`

This indicates that Firebase authentication/token setup and realtime-network reconnect logic exist in the client. It does not establish that every game mode requires a live connection, or that a local-only login mode is supported.

### Profile loading and save paths

- `DatabaseManager.IsUserInfoLoaded`
- `DatabaseManager.SavePossible`
- `UserInfoLoad.Load(UserInfo, Action<bool>)`
- `UserInfoLoad.LoadUserInfo(Action<UserInfo>, UserInfo)`
- `UserInfoLoadCurrency.LoadGold(DatabaseManager, UserInfo)`
- `SettingManager.Button_SaveAlldata()`
- `SettingManager.SaveGuard()`
- `AlarmManager.Alarm_SaveError_ON()`
- `AlarmManager.Button_SaveError_Reconnect()`
- `AlarmManager.Button_SaveError_Exit()`

The DatabaseManager symbol inventory also contains many player progression fields (for example stage, level, class, equipment selections, and skill progression). Their presence shows a substantial in-memory player-data model; it does not establish that these values are independently saved to disk or can be trusted without server validation.

### Engineering interpretation

1. The next useful investigation is to establish the call order between Firebase setup, title/loading scene, user-info retrieval, and DatabaseManager population using authorized runtime logs or complete method-level evidence.
2. Save-related symbols should be mapped separately from server-authoritative currency, reward, purchase, and anti-cheat paths.
3. Do not implement a fake Firebase identity flow or fabricate server responses. Use a documented vendor test environment or an explicitly supported local/offline mode.
4. The current generic backend remains a local JSON profile store for development/testing; it is not a game-compatible server.
