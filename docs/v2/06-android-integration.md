# 06 - Android v2 integration context

Working notes for moving the Jcricket Android app (`/Users/jayanthbharadwajm/AndroidStudioProjects/Jcricket`)
from the v1 endpoints to v2. Context for discussion - no code has been written yet.

## 1. Where the app is today

| Module         | Role                                                 | v1 surface it touches                                      |
| -------------- | ---------------------------------------------------- | ---------------------------------------------------------- |
| `:core`        | Retrofit + kotlinx.serialization, models, repository | `GET /matches`, `GET /matches/{id}` - `JcricketApiService` |
| `:app` (phone) | Compose home list + match details, `MatchViewModel`  | `MatchesData`, `MatchDetailsData`                          |
| `:wear`        | Compose watch screens, `WearMatchViewModel`          | same models, same repository                               |

Base URL: `https://cricket-scores.jayanthbharadwajm.workers.dev/` (`RetrofitClient`, shared by all modules).
min/target SDK 28/36, Java 11, Compose BOM + material3, Coil for images, JUnit unit tests in `app/src/test`.

Polling today: dashboard 15 s (`getMatches`), details 10 s when `state` is "in progress"/"innings break", 30 s otherwise.

## 2. What v1 gives vs what v2 gives

| Screen element  | v1 today                                                 | v2                                                                                  |
| --------------- | -------------------------------------------------------- | ----------------------------------------------------------------------------------- |
| Score line      | `matchScoreDetails.inningsScoreList` + manual formatting | `teams[i].innings[].display` ("318/2 (41.3)"), declarations/follow-on built in      |
| State           | raw string, app lowercases and compares ("in progress")  | `state` enum + `isLive/isUpcoming/isComplete/isDelayed` flags                       |
| Result          | parse `status` text                                      | `result.type/margin/winnerTeamId`, `status` shown as prose only                     |
| Toss            | `matchInfo.toss.winner/decision`                         | `toss` with ids, short names, `decision` enum                                       |
| Award           | none                                                     | `playerOfMatch`, `playerOfSeries` with photo URL and batting/bowling line           |
| Live block      | `live` on the details payload, single innings            | `live` with target, partnership, lastWicket, DRS, test context, events, recentBalls |
| Scorecard       | none                                                     | `/scorecard`: batting, bowling, extras, powerplay, FOW, partnerships, DNB           |
| Commentary      | flattened `commentary[]`                                 | `/commentary`: BALL/OVER/INFO typed entries with outcome and tags                   |
| Win probability | none                                                     | `match.winProbability` (team %, draw %, odds)                                       |
| Icons           | team icon only                                           | team icon + `player.faceImageUrl` via proxied `/v2/player-icon/...`                 |
| Delivery time   | ~0.4 s                                                   | list 0.6-2.5 s (depends on `enrich`), hub ~2 s                                      |

Every v2 body is `{ success, v: 2, meta, data }`; errors are `{ success: false, error: { code, message } }`.
Timestamps are ISO UTC strings or null, ids are numbers, `null` always means unknown.

## 3. Endpoints and how each maps to a screen

| Endpoint                          | Screen / job               | Notes                                                                               |
| --------------------------------- | -------------------------- | ----------------------------------------------------------------------------------- |
| `GET /v2/matches`                 | home list, wear list       | `enrich=none` (default `live`) skips per-match livescore when only cards are needed |
| `GET /v2/matches?enrich=full`     | home list with MoM badges  | +scorecard per match, measured 2.5 s for 6 matches; not for a 15 s poll             |
| `GET /v2/matches/{id}`            | match details, opened once | full hub: header, toss, result, awards, innings summary, live                       |
| `GET /v2/matches/{id}/live`       | details polling            | cheap patch source, 5-10 s                                                          |
| `GET /v2/matches/{id}/scorecard`  | scorecard tab              | load once, reload when `live.inningsId` changes                                     |
| `GET /v2/matches/{id}/commentary` | commentary tab             | newest-first, latest innings only                                                   |

Filters available: `state=live,upcoming,completed`, `format=T20`, `seriesId=`, `enrich=none|live|full`.

## 4. Model changes needed in `:core`

1. Envelope: `ApiResponse<T>` gains `v` and `meta` (optional with defaults) plus a separate error body type, so the
   repository can throw typed failures instead of `Exception(message)`.
2. New package `com.jayanth.jcricket.data.model.v2` mirroring the contract in `03-api-contract.md`:
   MatchCard/Match, TeamCard + Score, Toss, Result + Margin, Player (award), InningsSummary, Live
   (Target, Partnership, LastWicket, Batter, Bowler, DRS, TestContext), WinProbability, Innings + BattingRow +
   BowlingRow + Extras + Powerplay + FallOfWicket + Partnership, Commentary + Entry variants.
3. Type traps to handle once: `overs` arrives as scorer string on v2, `startTime`/`endTime` are ISO strings
   (v1 used epoch longs - keep old models for wear or migrate both), award `teamId` is null, `colors`/`odds`
   vary by shape (`team1/team2` vs `draw`).
4. Keep v1 models and `JcricketApiService` until both `:app` and `:wear` are migrated, so the watch never breaks.

## 5. Migration shape (proposal)

| Step | Change                                                                                       | Risk                            |
| ---- | -------------------------------------------------------------------------------------------- | ------------------------------- |
| 1    | `:core`: add `JcricketV2ApiService`, v2 models, `MatchV2Repository`; leave v1 intact         | none - additive                 |
| 2    | `:app` home list -> `/v2/matches?enrich=live`, render `innings[].display` and flags          | low                             |
| 3    | `:app` details -> hub once + `/live` poll at 5-10 s, MoM/series block, toss, win probability | medium                          |
| 4    | `:app` new scorecard + commentary tabs                                                       | medium, new screens             |
| 5    | `:wear` list/detail -> v2, keep payload small (`enrich=none` + hub)                          | medium - two apps share `:core` |
| 6    | Delete v1 models once neither app uses them                                                  | low                             |

## 6. Open questions for discussion

- **v1 in place or full switch?** v1 stays deployed on the Worker indefinitely, so the app can move module by
  module; no cut-off date needed unless you want one.
- **Wear scope:** does the watch get MoM/scorecard, or stay score-only (cheaper payload, smaller screen)?
- **Polling budget:** hub is ~2 s cold; details should poll `/live` (not the hub) at 5-10 s. Confirm the cadence
  you want on mobile data.
- **Super 90 / 15-over leagues:** upstream reports them as T20, so the app will show "T20" for a 90-ball match.
  Keep as is, or add a format override on our side?
- **Awards on the list:** `enrich=full` costs a scorecard fetch per match (2.5 s / 6 matches). Show MoM only on
  the details screen, or add a slow (60 s) list refresh with `enrich=full`?
- **Images:** Coil currently loads `/team-icon/{id}/{name}`; v2 adds `/v2/player-icon/{imageId}/{name}`. Same
  proxy, no API key - any caching change wanted?
- **Offline / errors:** v2 returns typed error codes (`MATCH_NOT_FOUND`, upstream failures); show a retry state
  per screen?
- **Watch app data path:** Phone->watch via Wear Data Layer, or the watch calls the Worker directly (as it does
  now)?

## 7. Reference

- Contract: `docs/v2/03-api-contract.md` (field-by-field, null rules, front-end recipes in section 7)
- States: `docs/v2/02-states-matrix.md`
- Gaps and roadmap: `docs/v2/04-gaps-and-roadmap.md`
- Live coverage tracker: `docs/v2/05-coverage.md`
