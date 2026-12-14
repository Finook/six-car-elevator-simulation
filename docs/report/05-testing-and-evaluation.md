# Chapter 5. Testing and Evaluation

## 5.1 Physical model verification

A passenger registered on floor 1 at 0 s with floor 5 as the destination. The doors finished opening at 2 s and the passenger finished boarding at 3 s. The minimum dwell expired at 4 s, allowing the car to depart at 6 s. The four-floor segment took 8 s, followed by 2 s to open and 1 s to alight. The observed wait was therefore 3 s and the complete journey took 17 s. The final doors closed at 20 s. Separate checks gave travel times of 4 s for one floor and 22 s for eighteen floors in both directions.

| Test condition | Observed outcome |
| --- | --- |
| One alighter and two boarders at floor 5 | The car opened at 14 s, completed alighting at 17 s, boarded the two passengers at 18 and 19 s and finished closing at 21 s. A registration at 17 s missed that boarding list. |
| Twenty-five simultaneous registrations for the same segment | Twenty-four reservations were accepted. The twenty-fifth passenger was still waiting with 24 people and 1080 kg onboard. |
| Ten occupants totalling 1100 kg | When all ten were due to alight, the forecast for twenty new reservations was 1500 kg. With only nine alighting and no boarders, the forecast was 425 kg for the remaining occupant. |
| Boarding completion and another passenger's deadline at 120 s | The first passenger completed boarding at 120 s. The waiting passenger qualified for recovery and received an exclusive reservation at that same timestamp. |

## 5.2 Aggregate weighing and recovery

Two runs began the critical pickup with 23 occupants and a measured load of 1720 kg. Both dispatch calls returned the same assignment on identical visible inputs, with a projected departing load of 1795 kg. At 34 s the 60 kg entrant successfully boarded and the measured total reached 1780 kg. In the paired run the 90 kg entrant produced a trial reading of 1810 kg. The entrant completed the exit at 35 s, restoring the safe load of 1720 kg. An empty second car took the exclusive reservation and completed pickup at 42 s. The recovered passenger’s wait was 16.5 s from the original registration at 25.5 s.

Another pair of runs exchanged the masses of two passengers with different destinations. At departure, with both passengers onboard and a combined load of 150 kg, the snapshots matched. After the first passenger alighted, the remaining measured loads were 90 kg and 60 kg. A later, unregistered journey in one input also remained absent from the earlier snapshots.

## 5.3 Concurrent operation and conservation

In the simultaneous-departure test, all six cars left floor 1 at 6 s. Reversing the order of input records produced the same complete event trace. A separate 60-passenger fixture exercised mixed journeys over 19 floors. After each processed timestamp, the test reconstructed the sets of registered, boarded and completed passengers from individual events. It checked these against each car’s occupants and measured load, the outstanding pickups and drop-offs, and the engine’s population totals. All 60 passengers completed their journeys. A pause during motion in a further test preserved the trace obtained from uninterrupted execution.

The physical model suite contains 30 passing cases under Python 3.13.7 and pytest 8.2.0. These tests used scripted assignments to isolate physical behaviour. Comparative waiting times for the three research policies will require the calibrated, paired experiments described in Chapter 3. [Reproduction commands and stage record](../progress/stage-2-event-engine.md)

## 5.4 Route cost and dispatch choices

At 10 s a car at floor 1 held one passenger for floor 9 and a reservation from floor 5 to floor 13. A new passenger registered for a trip from floor 1 to floor 5. With the new pickup inserted first, the existing passenger alighted at 41 s instead of 35 s, and the reserved passenger boarded at 28 s instead of 21 s. The new passenger boarded at 13 s and alighted at 27 s. The predictor reproduced each hand-calculated time and the resulting cost of 3 + 7 + 0.25 × (14 + 6) = 15 s. Checks made partway through actual motion, door operations and passenger transfers also reproduced the engine's subsequent completion times.

A separate six-car test held the visible state constant while varying the policy. The request was from floor 1 to floor 5. Car 3 was closest to the origin, travelling upwards past floor 6 with 15 s left to its floor-19 target. Cars 1 and 2 were idle at floors 9 and 17. The other three cars were at floor 19.

| Policy | Selected car | Deciding quantity |
| --- | --- | --- |
| N | 3 | Five floors from the origin |
| F | 1 | The lowest service cost was 40 s, compared with 48 s for car 2 and 65 s for car 3. |
| Morning T | 2 | Floor 5 lies in car 2's sector. Its 48 s cost was below car 1's adjusted cost of 55 s. |
| Lunch T | 1 | The lunch rule used the 40 s service cost. |

## 5.5 Boundary events and shared recovery

At 1797 s in the lunch test, car 6 left floor 18 to collect a passenger at floor 19. At 1800 s the five idle cars started towards the entrance. Car 6 completed the original pickup at 1804 s and the drop-off at floor 5 at 1828 s. Reversing the input order and pausing a separate run on both sides of the boundary reproduced its entire event trace.

For each policy, changing an entrant's hidden mass from 60 kg to 90 kg preserved every assignment before weighing. In the test car with a 150 kg limit and an 80 kg occupant, the heavier entrant was rejected at 4 s and finished exiting at 5 s. At 18 s the occupant finished alighting, making the car available for exclusive recovery. In a further test, exchanging the masses of two occupants with different destinations preserved the score and assignment at the same measured total of 150 kg. Adding a future registration also preserved both.

The same 60-passenger input completed under N, F and T. At every timestamp, passenger identities, outstanding reservations, drop-off commitments and measured loads agreed with the physical events. The full suite passed 80 cases. These checks verify the mechanisms used in the planned paired traffic experiments. [Stage 3 cases and reproduction commands](../progress/stage-3-controllers.md)

## 5.6 Replay equivalence and cutoff verification

In the morning 1-to-5 journey, the T worker recorded boarding at 3 s and alighting at 17 s. After the final door cycle, car 2 travelled another 16 m empty and returned to the entrance at 28 s. A desktop export taken while playback was paused at 6.21 s contained all 23 events. Playback at 16× reached the same final position. Separate desktop runs with different speed settings reproduced the batch runner's event file, passenger timestamps, car metrics and endpoint snapshot byte for byte. The summary comparison covered each service measure and the number of decision calls. Elapsed decision time was measured separately for each execution.

Figure 5-1 shows two simultaneous registrations at opposite ends of the building. At the 10 s cutoff, one passenger was aboard car 1 and the other was waiting on floor 19. Car 1 had travelled 8 m from the entrance and reached floor 3. Car 2 had travelled 32 m empty towards floor 19 and reached floor 9. The export recorded 40 m of total travel, 32 m of empty travel and an unfinished run. Its passenger rows preserved the first boarding time and left the missing transfers blank.

![Desktop replay at the ten-second cutoff showing the two cars in motion and a passenger waiting on floor 19](figures/stage-4-cutoff.jpg)

*Figure 5-1. Desktop view of the nearest-car cutoff case. The number beside floor 19 is the waiting queue. The table gives each car's position, direction, door state, confirmed occupants and scale reading.*

| Verification case | Observed outcome |
| --- | --- |
| Cutoff at 2.9, 3, 16.9 and 17 s in the single journey | The passenger was waiting, onboard, onboard and completed respectively. The 3 s record contained the full wait while the journey remained open. |
| Six simultaneous morning requests, one per sector | All six cars departed at 6 s. At 7 s each was at floor coordinate 1.125 with one 75 kg occupant. The sum of waiting, onboard and completed passengers remained six at every event timestamp. |
| A second passenger registered at 100 s for floor 5 to floor 1 | The last empty standby arrival occurred at 28 s, the last passenger alighted at 125 s and the final doors closed at 128 s, exhausting the calendar. |
| A 150 kg car sampled during a rejected entry at 4.5 s | The physical scale read 170 kg while the confirmed occupant accounted for 80 kg. The second passenger still counted as waiting. |
| Two boarding completions with waits of 120 and 121 s | The mean wait was 120.5 s, the interpolated P95 was 120.95 s and one of the two waits exceeded 120 s. |

The initial Stage 4 release passed 119 cases with Python 3.13.7 on Windows, including the Tk controls and spawned worker. [Initial verification record](../progress/stage-4-replay-export.md)

## 5.7 Decimal time and desktop regression tests

The integer-second examples in Section 5.6 left a gap in the verification of simultaneous events. In a morning test, two passengers travelling from floor 1 to floor 5 registered at 0 s and 2 s. Moving both registrations 0.28 s later changed the second passenger's wait. Binary floating-point addition placed the opening completion at 2.2800000000000002 s, just after the registration at 2.28 s. The dispatcher could then assign the second passenger before the boarding list closed.

| Test | Initial result | Result with integer ticks |
| --- | --- | --- |
| Second boarding after the 0.28 s shift | All three policies boarded the passenger at 4.28 s. | N and F boarded the passenger at 5.28 s and T at 9.28 s. Each wait matched the corresponding unshifted case. |
| One passenger registered at 0.06 s with a cutoff at 17.06 s | All three runs ended with one passenger onboard. | All three finished at 17.06 s. A cutoff one nanosecond earlier left the passenger onboard. |
| Registration at 8.3 s and boarding at 128.3 s with a 119 s opening | The long-wait fraction was 1. | The fraction was 0. Adding one nanosecond to the opening time raised it to 1. |

The original toolbar also hid the export action in an 850-pixel window with a 59-character filename. The revised layout kept the controls visible in that case and in an 1110-pixel window with a 100-character filename. The desktop test ran both selected files, exported the results and checked each scenario identifier.

The suite grew from 119 to 138 cases. Three consecutive runs passed all 138 cases on Windows. Separate checks reproduced the events, terminal status and service measures of 20 saved runs. The boundary cases establish the behaviour of the implementation under controlled inputs. Estimating the relative performance of N, F and T requires the planned paired experiments. [Regression record and reproduction commands](../progress/stage-4-boundary-fixes.md)

## 5.8 Calibration checks

A five-passenger trace placed one completed alighting and one registration at 1,800 s. The start snapshot recorded one waiting passenger. Another passenger completed alighting exactly at 5,400 s, when one passenger was onboard and one was still waiting. The window contained three registrations and two completions. Their difference matched the increase in backlog from one to two.

The first morning grid point at 600 arrivals per hour produced 605, 595, 589, 552 and 641 registrations in the five measurement windows. The corresponding alighting counts were 608, 592, 590, 549 and 631. All five met the criterion. A second invocation reused all five records. This check establishes operation at one grid point only. Separate tests simulated an interruption, a damaged record, a missing bracket and disagreement on the independent check seeds. The Windows suite passed all 167 cases. [Stage 5 verification record](../progress/stage-5-calibration.md)
