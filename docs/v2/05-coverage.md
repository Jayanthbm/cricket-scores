# 05 - Coverage: what is verified, what is pending

Status of every state and format-specific behaviour in v2, from **real payloads
only**. A row is `covered` when a captured payload exists and is asserted; it is
`pending` when the code path is written but no real payload has exercised it.

The **Live needed?** column answers the question that matters before hunting:
can a finished match close this row, or does it only exist while play is on?

- **yes** - the payload only exists during play; a finished match keeps
  answering livescore, but only with its terminal state, so the transition is
  gone.
- **no** - derivable from a finished match's scorecard, or already done.

---

## Coverage table

| Format      | Item                                                        | Status  | Live needed? | Evidence / closing move                                                                                                                                                             |
| ----------- | ----------------------------------------------------------- | ------- | ------------ | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| TEST        | Scheduled / Preview                                         | covered | no           | 161296 preview                                                                                                                                                                      |
| TEST        | Toss                                                        | covered | yes          | 171807 (toss then stumps)                                                                                                                                                           |
| TEST        | Live, day 1, no lead yet                                    | covered | yes          | 171340 (228/6, leadRuns null)                                                                                                                                                       |
| TEST        | Live, day 4, lead + 3 innings                               | covered | yes          | 166697 (inningsNumber 3)                                                                                                                                                            |
| TEST        | Stumps, 1-2 innings                                         | covered | yes          | 171807, 171830, 171817, 161296                                                                                                                                                      |
| TEST        | Tea session break                                           | covered | yes          | 171331 (Plunket Shield)                                                                                                                                                             |
| TEST        | Innings break                                               | covered | yes          | 166697, 171340, 161296 (246 all out, then NZ 5/0)                                                                                                                                   |
| TEST        | Declaration                                                 | covered | no           | 147964, 161285 (720/9d)                                                                                                                                                             |
| TEST        | Follow-on                                                   | covered | no           | 147931 (innings 3, followOn true), 171341 (live)                                                                                                                                    |
| TEST        | Draw                                                        | covered | no           | 161285, 166643, 166697                                                                                                                                                              |
| TEST        | Innings win                                                 | covered | no           | 147964                                                                                                                                                                              |
| TEST        | Day start (Stumps -> In Progress)                           | covered | no           | 161296 29 Nov: 03:25 Stumps day 2 with dayNumber null -> 03:35 In Progress dayNumber 3, "Day 3: 1st Session"                                                                        |
| TEST        | Lunch session break                                         | covered | no           | 161296 05:35 rawState "Lunch", dayNumber 3, resumes 06:20 as 2nd Session; v2 SESSION_BREAK                                                                                          |
| TEST        | Stumps, day 3                                               | covered | no           | 161296 29 Nov 11:03: Stumps day 3, NZ 133/3 lead 243; v2 dayNumber 3, live.test.day 3, leadRuns 243                                                                                 |
| TEST        | **Stumps, day 4**                                           | covered | no           | 161296 30 Nov 11:03: inningsId 4, India 115/1 (52), need 303, `dayNumber` 4 populated; day 5 stumps would only be a weather pause, the drawn finish is Complete and already covered |
| TEST        | Live follow-on                                              | covered | no           | 171341 29 Nov: innings 3 Auckland 122/6 still trailing, scorecard isFollowOn true; v2 live.score.followOn now repeats it                                                            |
| TEST        | **Live declaration**                                        | covered | no           | 161296 (30 Nov): NZ 307/5 (75) innings 3 `declared:true` / `isDeclared:true`, state Innings Break, lead 417; India chase from 06:41:51                                              |
| TEST        | **Delayed (rain / bad light)**                              | covered | yes          | 161296 day 5 (01 Dec): rawState `Rain`, "Rain stops play" then "Play stopped due to wet outfield" at 150/1 (65.4); v2 DELAYED, then Complete "Match drawn"                          |
| TEST        | **Abandoned mid-match**                                     | pending | yes          | none captured                                                                                                                                                                       |
| TEST        | **Tied Test**                                               | pending | yes          | resultType TIE; two in history                                                                                                                                                      |
| TEST        | **Extended day (endTime past schedule)**                    | pending | yes          | never observed                                                                                                                                                                      |
| ODI         | Scheduled / Preview                                         | covered | no           | 175843                                                                                                                                                                              |
| ODI         | Toss                                                        | covered | yes          | 175843, 177214                                                                                                                                                                      |
| ODI         | Live                                                        | covered | yes          | 175843 (24/0 in 4), 177210                                                                                                                                                          |
| ODI         | Complete, DLS wins                                          | covered | no           | 161245 (5 wkts), 161256 (4 runs)                                                                                                                                                    |
| ODI         | Abandoned after toss, no innings                            | covered | yes          | 161260                                                                                                                                                                              |
| ODI         | **Innings break**                                           | covered | yes          | 177218 (29 Nov): 216/9 in 50, break 25m16s, target null at the break, 217 at chase start; 147972 (01 Dec): BAN 245 all out, break 30m14s, target null at the break too              |
| ODI         | **Live DLS chase with revised target**                      | pending | yes          | 161245/161256 are finished; revisedOvers reads 0 after the result                                                                                                                   |
| ODI         | **Tie + super over**                                        | pending | yes          | field shape closed by 115165 + 175290; only the live tie -> super-over transition remains                                                                                           |
| ODI         | **In-play rain delay**                                      | pending | yes          | none                                                                                                                                                                                |
| ODI         | **Abandoned mid-innings**                                   | pending | yes          | 161260 had no innings                                                                                                                                                               |
| ODI         | **No result with a partial innings**                        | pending | yes          | 161487 is T20                                                                                                                                                                       |
| ODI         | **Powerplay in a rain-reduced innings**                     | pending | yes          | implied by 161245, not asserted                                                                                                                                                     |
| T20         | Scheduled / Upcoming / Preview                              | covered | no           | 151352, 151374, 175283                                                                                                                                                              |
| T20         | Toss                                                        | covered | yes          | 151352, 178440                                                                                                                                                                      |
| T20         | Live + win probability                                      | covered | yes          | 162951 (43/57 at toss, 36/64 after a wicket), 175273                                                                                                                                |
| T20         | Delayed, pre/post toss                                      | covered | yes          | 178440                                                                                                                                                                              |
| T20         | Delayed start                                               | covered | yes          | 162963                                                                                                                                                                              |
| T20         | Rain mid-innings (DLS)                                      | covered | yes          | 162961 (won by 5 wkts DLS)                                                                                                                                                          |
| T20         | **Innings break**                                           | covered | yes          | 175290 (186/4 in 20, then chase from 17:27)                                                                                                                                         |
| T20         | Innings 2 start / chase                                     | covered | yes          | 175290 (inningsId 2, DV 0/0)                                                                                                                                                        |
| T20         | Complete (incl. DLS)                                        | covered | no           | 162961, 151352                                                                                                                                                                      |
| T20         | Abandoned before a ball                                     | covered | yes          | 161476, 162088                                                                                                                                                                      |
| T20         | No result, partial innings                                  | covered | yes          | 161487 (15/1 in 2.3, state COMPLETE)                                                                                                                                                |
| T20         | **Tie + super over**                                        | pending | yes          | field shape closed by 115165 + 175290; only the live tie -> super-over transition remains                                                                                           |
| T20         | **Abandoned mid-innings**                                   | pending | yes          | only pre-match abandonment captured                                                                                                                                                 |
| T20         | **Target populated at innings break**                       | pending | yes          | 151363 (29 Nov): target null at the 181/7 break, 182 appears only when innings 2 starts                                                                                             |
| T10         | Complete, 60-ball limit, labelled "T20" upstream            | covered | no           | 176250                                                                                                                                                                              |
| T20         | **Super 90 League - real ball limit**                       | pending | yes          | 179479 (Dec 3, 16:30 IST): upstream labels it T20 and the series page says "24 T20s"; a 90-ball innings would make it its own format, not T20                                       |
| T20         | **Strategic timeout (IPL / WPL only)**                      | pending | yes          | mid-innings ~2.5 min pause; check whether upstream says anything in state/status (SIG includes status, so any change is captured)                                                   |
| T10         | **Toss**                                                    | pending | yes          | -                                                                                                                                                                                   |
| T10         | **Live innings / ball limit applied live**                  | pending | yes          | only a finished payload                                                                                                                                                             |
| T10         | **Innings break**                                           | pending | yes          | short break, 5-min sampling is marginal                                                                                                                                             |
| T10         | **Chase / target / required rate**                          | pending | yes          | -                                                                                                                                                                                   |
| T10         | **Powerplay behaviour**                                     | pending | yes          | -                                                                                                                                                                                   |
| T10         | **Delayed / abandoned**                                     | pending | yes          | -                                                                                                                                                                                   |
| T10         | **Tie + super over**                                        | pending | yes          | field shape closed by 115165 + 175290; only the live tie -> super-over transition remains                                                                                           |
| T10         | **Format detection on a live payload**                      | pending | yes          | series-name hint only, never exercised live                                                                                                                                         |
| THE_HUNDRED | Complete, 100-ball limit, matchFormat "HUN"                 | covered | no           | 144673 (overs "9.8" = 9 sets + 8 balls)                                                                                                                                             |
| THE_HUNDRED | **Toss**                                                    | pending | yes          | -                                                                                                                                                                                   |
| THE_HUNDRED | **Live innings**                                            | pending | yes          | -                                                                                                                                                                                   |
| THE_HUNDRED | **Live ball display (10-ball sets)**                        | pending | yes          | only a final card verified                                                                                                                                                          |
| THE_HUNDRED | **Powerplay (25 balls)**                                    | pending | yes          | -                                                                                                                                                                                   |
| THE_HUNDRED | **Innings break**                                           | pending | yes          | -                                                                                                                                                                                   |
| THE_HUNDRED | **Chase**                                                   | pending | yes          | -                                                                                                                                                                                   |
| THE_HUNDRED | **Delayed / abandoned**                                     | pending | yes          | -                                                                                                                                                                                   |
| THE_HUNDRED | **Tie-break (Super 5, not a normal super over)**            | pending | yes          | -                                                                                                                                                                                   |
| SIXES       | Complete, 36-ball (6 over) innings, labelled "T20" upstream | covered | no           | 175110                                                                                                                                                                              |
| SIXES       | **Toss**                                                    | pending | yes          | -                                                                                                                                                                                   |
| SIXES       | **Live innings**                                            | pending | yes          | -                                                                                                                                                                                   |
| SIXES       | **Innings break**                                           | pending | yes          | very short break                                                                                                                                                                    |
| SIXES       | **Chase**                                                   | pending | yes          | -                                                                                                                                                                                   |
| SIXES       | **Delayed / abandoned**                                     | pending | yes          | -                                                                                                                                                                                   |
| SIXES       | **Tie + super over**                                        | pending | yes          | field shape closed by 115165 + 175290; only the live tie -> super-over transition remains                                                                                           |
| SIXES       | **Format detection on a live payload**                      | pending | yes          | series-name hint only                                                                                                                                                               |
| ALL         | Player of the match published late                          | known   | no           | 151352 +8m17s, 162951 +22m00s; refetch after ~60 s                                                                                                                                  |
| ALL         | Tie + super over, field shape                               | covered | no           | 115165: resultType "tie", winningTeam "", winner only in status; 175290: resultType "win", winningMargin 0, winner in winningTeam - both normalised to TIE                          |
| ALL         | **Tie + super over, the transition itself**                 | pending | yes          | same hole in T20/ODI/T10/Hundred/Sixes                                                                                                                                              |

One upstream limitation came out of 115165: the super over has **no innings of
its own**. There is no inningsId 3, no extra scoreCard entry and no super-over
score anywhere in the livescore or scorecard payload - only the status text
("Match tied (Delhi Capitals won the Super Over)"). v2 can therefore flag
`isSuperOver` and name the winner, but cannot report the super-over score.

175290 (MI Emirates vs Desert Vipers) showed a second upstream encoding of the
same tie: resultType "win", winningTeam "MI Emirates", winningMargin 0 and
winByRuns true, with both innings on 186. Read literally that is "won by 0
runs"; v2 forces it to TIE, names the winner and keeps margin null.

---

Strategic timeout is a franchise-T20 pause (IPL / WPL, about 2.5 minutes).
It is on the list to find out whether upstream models it at all - if it never
shows up in a payload it stays out of the state list, it is not derived from
commentary.

Super 90 Cricket League is a league name, not a format: upstream labels every
match T20 and the series page lists "24 T20s", so v2 keeps treating it as T20
until a live payload shows the ball cap. If it turns out to be 90 balls, it
becomes its own format with its own innings limit rather than a series hint.

## Pending (only)

Every row still open, filtered out of the table above.

| Format      | Pending item                                 | Live needed? | Evidence / next step                                                                                                                          |
| ----------- | -------------------------------------------- | ------------ | --------------------------------------------------------------------------------------------------------------------------------------------- |
| TEST        | Abandoned mid-match                          | yes          | none captured                                                                                                                                 |
| TEST        | Tied Test                                    | yes          | resultType TIE; two in history                                                                                                                |
| TEST        | Extended day (endTime past schedule)         | yes          | never observed                                                                                                                                |
| ODI         | Live DLS chase with revised target           | yes          | 161245/161256 are finished; revisedOvers reads 0 after the result                                                                             |
| ODI         | Tie + super over                             | yes          | field shape closed by 115165 + 175290; only the live tie -> super-over transition remains                                                     |
| ODI         | In-play rain delay                           | yes          | none                                                                                                                                          |
| ODI         | Abandoned mid-innings                        | yes          | 161260 had no innings                                                                                                                         |
| ODI         | No result with a partial innings             | yes          | 161487 is T20                                                                                                                                 |
| ODI         | Powerplay in a rain-reduced innings          | yes          | implied by 161245, not asserted                                                                                                               |
| T20         | Tie + super over                             | yes          | field shape closed by 115165 + 175290; only the live tie -> super-over transition remains                                                     |
| T20         | Abandoned mid-innings                        | yes          | only pre-match abandonment captured                                                                                                           |
| T20         | Target populated at innings break            | yes          | no: 151363 had target null at the break (181/7); 182 lands at chase start. 175290 carried "need 187" in status only                           |
| T20         | Super 90 League - real ball limit            | yes          | 179479 (Dec 3, 16:30 IST): upstream labels it T20 and the series page says "24 T20s"; a 90-ball innings would make it its own format, not T20 |
| T20         | Strategic timeout (IPL / WPL only)           | yes          | mid-innings ~2.5 min pause; check whether upstream says anything in state/status (SIG includes status, so any change is captured)             |
| T10         | Toss                                         | yes          | any live match                                                                                                                                |
| T10         | Live innings / ball limit applied live       | yes          | only a finished payload                                                                                                                       |
| T10         | Innings break                                | yes          | short break, 5-min sampling is marginal                                                                                                       |
| T10         | Chase / target / required rate               | yes          | any live match                                                                                                                                |
| T10         | Powerplay behaviour                          | yes          | any live match                                                                                                                                |
| T10         | Delayed / abandoned                          | yes          | any live match                                                                                                                                |
| T10         | Tie + super over                             | yes          | field shape closed by 115165 + 175290; only the live tie -> super-over transition remains                                                     |
| T10         | Format detection on a live payload           | yes          | series-name hint only, never exercised live                                                                                                   |
| THE_HUNDRED | Toss                                         | yes          | any live match                                                                                                                                |
| THE_HUNDRED | Live innings                                 | yes          | any live match                                                                                                                                |
| THE_HUNDRED | Live ball display (10-ball sets)             | yes          | only a final card verified                                                                                                                    |
| THE_HUNDRED | Powerplay (25 balls)                         | yes          | any live match                                                                                                                                |
| THE_HUNDRED | Innings break                                | yes          | any live match                                                                                                                                |
| THE_HUNDRED | Chase                                        | yes          | any live match                                                                                                                                |
| THE_HUNDRED | Delayed / abandoned                          | yes          | any live match                                                                                                                                |
| THE_HUNDRED | Tie-break (Super 5, not a normal super over) | yes          | any live match                                                                                                                                |
| SIXES       | Toss                                         | yes          | any live match                                                                                                                                |
| SIXES       | Live innings                                 | yes          | any live match                                                                                                                                |
| SIXES       | Innings break                                | yes          | very short break                                                                                                                              |
| SIXES       | Chase                                        | yes          | any live match                                                                                                                                |
| SIXES       | Delayed / abandoned                          | yes          | any live match                                                                                                                                |
| SIXES       | Tie + super over                             | yes          | field shape closed by 115165 + 175290; only the live tie -> super-over transition remains                                                     |
| SIXES       | Format detection on a live payload           | yes          | series-name hint only                                                                                                                         |
| ALL         | Tie + super over, the transition itself      | yes          | same hole in T20/ODI/T10/Hundred/Sixes                                                                                                        |

## Can a past match close any of these?

Almost none. Two reasons:

1. **A finished match's livescore is a terminal snapshot.** It still answers
   200, but only with state "Complete"; every pending _state_ row above is a
   livescore fact (state string, inningsId, target at a break, delay,
   mid-innings abandonment), and the transition that produced it cannot be
   replayed from the scorecard.
2. **A scorecard describes the final shape only.** It can confirm field shapes
   (how a tie is typed, whether a super over gets its own innings), never when a
   state flipped or what a break looked like.

That one row is now closed by two finished ties: 115165 (DC vs RR, IPL 2025)
answered with resultType "tie", an empty winningTeam, two equal innings and no
extra innings; 175290 (MIE vs DV) answered with resultType "win" and margin 0.
The super over lives only in the status text (and, in 175290, in winningTeam),
which v2 now reads for the winner.

Everything else still needs a live window - in particular the tie -> super over
_transition_, which cannot be observed from a finished match.

---

## What is scheduled

| When (IST)                                        | What                                | Covers                                                                                                                                                                                                      |
| ------------------------------------------------- | ----------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Sun 29 Nov, 03:25-13:00 (stopped at day 3 stumps) | 161296, Test day 3                  | day start, dayNumber 2->3, lunch, tea, NZ 2nd innings, day 3 stumps 133/3 (lead 243)                                                                                                                        |
| Mon 30 Nov, 03:25-11:20 (done)                    | 161296, Test day 4                  | day start 3->4, lunch, tea, NZ declaration 307/5d, innings break, day 4 stumps 115/1                                                                                                                        |
| Tue 01 Dec, 03:25-11:20 (done)                    | 161296, Test day 5                  | rain delay (Rain / wet outfield), match drawn 150/1; no stumps                                                                                                                                              |
| Tue 01 Dec, 17:00-00:30 (done, late)              | 147972, BAN v SA 1st ODI            | break 30m14s, chase, SA 249/4 (36.5) won by 6 wkts; window opened at the break, innings 1 missed                                                                                                            |
| Wed 02 Dec, 13:10-17:45 (done)                    | 151374, AUS v ENG 5th T20I          | Preview 13:10, toss 13:16, live 13:46, AUS 164/10 (19.4), break 25m15s, chase 15:42, ENG 131/10 (19.2), Complete 17:22 Australia won by 33 runs; MoM Mitchell Marsh 105(58) from comm (scorecard MoM empty) |
| Thu 03 Dec, 16:15-20:15 (done)                    | 179479, Super 90 League, 1st match  | innings 1 exactly 15.0 overs (90 balls), innings 2 14.1; upstream still says T20 and the series page "24 T20s"; Punjab Titans 170/6, Delhi Royals 171/6 won by 4 wkts; MoM Yasir Kaleem via comm            |
| Fri 04 Dec, 13:15-17:15 (armed, dated)            | 179487, Super 90 League, 2nd match  | second sample of the format, innings break                                                                                                                                                                  |
| next tied match                                   | any match that reaches a super over | the tie -> super-over transition (field shape already closed by 115165 + 175290)                                                                                                                            |
| next IPL / WPL fixture                            | strategic timeout                   | whether upstream surfaces the timeout at all, and in which field                                                                                                                                            |
| next T10 / Hundred / Sixes fixture                | any live match                      | the entire live surface of those three formats                                                                                                                                                              |

One-off fixtures carry a trailing `YYYY-MM-DD`: the watcher exits on any other
day, so a league match does not poll an empty window for a week. The Test line
stays undated because it should run on each day of the match.
