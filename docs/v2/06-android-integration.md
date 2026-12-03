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

## 6. Decisions

| #   | Topic                 | Decision                                                                                                                                                                                                                      |
| --- | --------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 1   | Award (MoM) on watch  | **Yes.** Both `:app` and `:wear` show `playerOfMatch` (and `playerOfSeries` when present). The watch gets it from the same hub call it already makes; lossless JSON widths matter more here (see 6.1).                        |
| 2   | Home page refresh     | **Fixed interval, no adaptive backoff.** Phone and watch poll `/v2/matches` every 30 s; a failed call retries on the same 30 s beat, never slower.                                                                            |
| 3   | Match details refresh | **No polling once the match is COMPLETE/ABANDONED.** Live screens poll `/v2/matches/:id/live`; polling stops on the transition to complete, after one confirmation read. Details screen refreshes on open / manual pull only. |
| 4   | Format labels         | **Follow the API.** Render `formatLabel` (and `stateLabel`, `result.text`, `teams[].innings[].display`) exactly as v2 sends them. Super 90 ships as upstream labels it (T20) - no client-side override, no 15-over detection. |
| 5   | Detail poll cadence   | **Open** - see 6.2.                                                                                                                                                                                                           |

Consequences to keep in mind for 2 and 3:

- A finished match's detail screen shows whatever the last read gave it; if it was opened before upstream published the award, `playerOfMatch` stays empty until a manual refresh. Mitigation: the detail screen does a single re-read ~60 s after it sees `isComplete` with empty `playerOfMatch`, then stops.
- Fixed 30 s on the home page means the list can lag reality by up to 30 s; the detail screen is what feels "live".
- The watch already stretches its poll to 15-60 s under failures and stalls in ambient mode; that backoff is replaced by the fixed beat, and ambient mode still suspends polling entirely.

### 6.1 What the award costs per platform

| Surface                               | Call that carries the award                                  | Cost (measured on production)                               |
| ------------------------------------- | ------------------------------------------------------------ | ----------------------------------------------------------- |
| Home list, MoM hidden                 | `GET /v2/matches` (default `enrich=live`)                    | ~12 KB, 0.4-1.5 s                                           |
| Home list, MoM on every card          | `GET /v2/matches?enrich=full`                                | ~13.6 KB, 2.5 s for 6 matches (a scorecard fetch per match) |
| Home list, MoM without the extra cost | `enrich=live` cards + hub for the tapped match only          | list unchanged; hub 3.7 KB                                  |
| Detail                                | `GET /v2/matches/:id` (hub, incl. comm header once complete) | 3.0-3.7 KB, 0.6-1.2 s                                       |
| Detail, live                          | `GET /v2/matches/:id/live`                                   | 3.6 KB, 0.4-0.6 s, `icon` null (livescore has no icon)      |

So the watch does not need a new endpoint for MoM: the hub it already calls carries `playerOfMatch`/`playerOfSeries`
once the match is complete, and `enrich=full` is only needed if cards on the list should show the award.

### 6.2 Detail polling cadence (topic 4)

Numbers above are from the Mac; a phone on 4G/VoLTE adds roughly 40-80 ms RTT, so they shift by well under the
differences between options. Payloads are identical for the hub and `/live` because both return the full match
object - `/live` is cheaper only in that it skips the home-feed call and is ~0.2-0.3 s faster.

| Option | Behaviour                                            | Data (4h T20)      | Trade-off                                                |
| ------ | ---------------------------------------------------- | ------------------ | -------------------------------------------------------- |
| A      | `/live` every 5 s while LIVE                         | ~2.9k calls, 10 MB | near-real-time ball-by-ball; catches every state edge    |
| B      | `/live` every 10 s while LIVE                        | ~1.4k calls, 5 MB  | one ball behind at worst in T20; the recommended default |
| C      | Adaptive: 5 s LIVE, 30 s during breaks/delays/stumps | ~700 calls         | fewer calls during dead time, slightly complex           |

Chosen: **B**. The constraints around it: polling stops on COMPLETE/ABANDONED, pauses when the app is in the
background, and the same 10 s is reused by the watch on the details screen while it is not in ambient mode.

Polling rules this pins down for both `MatchViewModel` and `WearMatchViewModel`:

| Screen         | Trigger                                 | Beat                           | Stops when                                                  |
| -------------- | --------------------------------------- | ------------------------------ | ----------------------------------------------------------- |
| Home list      | always visible                          | 30 s, fixed                    | never (fixed beat, no backoff)                              |
| Match details  | screen open and `isLive`                | 10 s on `/live`                | `isComplete`/`isAbandoned`, app backgrounded, screen closed |
| Match details  | match finished                          | none                           | after the single award re-read (see below)                  |
| Award gap      | `isComplete` with empty `playerOfMatch` | one read, ~60 s after complete | that read - no loop                                         |
| Commentary tab | screen open (if added)                  | 10 s                           | tab hidden, screen closed                                   |

On the transition to complete the poller does one last `/live` read and then stops, so the card shows the closing
state rather than the state one beat earlier. Reopening a finished match from the list is a hub read only - the
ten-second tick is never restarted for it.

## 7. Open questions still for discussion

- **Awards on the home list:** cards can show the award without `enrich=full` only if we drop to details-level
  display. Choose: (a) cards without award, award on details; (b) `enrich=full` and accept 2.5 s list loads;
  (c) two-phase list - `enrich=live` immediately, then `enrich=full` in the background and patch.
- **v1 in place or full switch?** v1 stays deployed, so the app can move module by module; any cut-off date?
- **Error handling:** v2 returns typed codes (`MATCH_NOT_FOUND`, upstream failures). Show a retry state per screen?
- **Watch data path:** the watch calls the Worker directly today (no phone relay) - keep that?

## 8. Reference

- Contract: `docs/v2/03-api-contract.md` (field-by-field, null rules, front-end recipes in section 7)
- States: `docs/v2/02-states-matrix.md`
- Gaps and roadmap: `docs/v2/04-gaps-and-roadmap.md`
- Live coverage tracker: `docs/v2/05-coverage.md`
