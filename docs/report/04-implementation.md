# Chapter 4. Implementation

## 4.1 Event time and car movement

The event calendar stores integer nanoseconds. The engine rounds registration times and individual action durations to the nearest nanosecond, resolving halfway values to the even tick. It adds the resulting integers to schedule completions. For example, opening the doors for 2 s from 0.28 s now ends on the same tick as a registration at 2.28 s. The route predictor uses the same segment durations and counts the remaining ticks of an action in progress. A travel time from equation (3-1) can incur up to half a nanosecond of rounding per segment.

All six cars use one event calendar. Each moving car schedules its arrival at the target floor using the rest-to-rest travel time in equation (3-1). A car crossing an intermediate floor has a continuous position that the dispatcher can observe. It receives no stop event there. Later assignments can change the stops following the target. If recovery removes the only pickup at that target after departure, the car finishes the segment and continues with its revised route without opening its doors there.

At each timestamp the engine processes physical completions, new registrations and recovery deadlines in that order. Numeric car and passenger identifiers resolve ties within each class. The engine then runs one dispatch round. Each accepted assignment updates the reservations before the dispatcher considers the next request. Pausing between timestamps retains the event calendar and any transfer or journey already underway.

## 4.2 Passenger service and capacity

Each stop has a floor, a list of pickups and a list of drop-offs. To propose a journey, the dispatcher identifies a car and two positions. The engine inserts the pickup into the existing route, then locates the drop-off in the resulting sequence. A matching floor at the specified position can serve both commitments in one visit. Before accepting the proposal, the engine forecasts the departing count and load at every stop. Alighting frees capacity first. An estimate of 75 kg per person applies to future transfers, with the forecast reset to zero when the last projected occupant leaves.

At the landing, an entrant stays in the waiting population throughout an entry attempt. A successful weight check moves the passenger to the onboard list and records the boarding time. A failed check records the trial load, keeps the doors open for the exit transfer and releases the unused reservations for that visit. The remaining passengers retain their registration times. The car view supplied to dispatch contains the measured total for confirmed occupants. The physical trace also records the temporary overload and the safe reading after exit.

The last alighting completion fixes the boarding list. At a stop with no alighters, opening completion fixes the list. This ordering matters when an alighter leaves the car empty while an older recovery request is pending. The engine can then release a conflicting ordinary reservation before the next entry starts. If the recovery passenger already holds a place on that car's locked list, the engine can promote the reservation in place. Transfers that have started run to completion. The minimum open dwell is measured from opening completion and overlaps these transfers.

## 4.3 Interface to dispatch

The engine gives the dispatcher immutable values for active registrations, car positions, current physical phases, remaining phase times, service commitments and measured onboard totals. It keeps the input records and the future calendar private. All three policies use the same insertion check as the engine. For each available car, the evaluator forecasts the existing route once, tries each legal pair of insertion positions and forecasts transfer times on the feasible routes. A transfer already in progress contributes its remaining duration. Adding a pickup at a locked landing requires another visit, including the time to finish the current stop and reopen the doors. [Controller contract](../requirements/controller-contract.md)

The evaluator retains the lowest-cost insertion for each car. Equal costs within a car favour earlier boarding, then earlier pickup and drop-off positions. N compares the cars by current distance to the origin, predicted boarding time and car ID. F compares their service costs. T applies the sector penalty before making the same comparison. Equal scores across cars favour the lower car ID.

## 4.4 Standby and the lunch transition

After recovery and ordinary assignments, the engine asks each remaining idle car for a standby floor. N and F stay at the last landing. T sends idle cars to the entrance during the morning period and to sector centres during the evening period. In the six-car configuration the centres are floors 3, 6, 9, 12, 15 and 18. An empty car travelling to its centre can accept calls. A pickup at the target uses that arrival, while a pickup elsewhere follows the committed segment. An empty target requires no door cycle.

At the start of lunch the centres are active. A clock event at 1800 s changes the standby destination to floor 1 even between passenger events. Registrations at the boundary receive service priority over new standby trips. The engine retains existing service reservations and the target of every car already in motion.

## 4.5 Desktop replay and the service endpoint

The toolbar reserves space for the policy selector and action buttons. When the window narrows, the filename column shrinks. The status line shows the full filename on selection, and the worker receives the complete path.

The Tkinter application and the command-line runner call the same scenario loader and run function. A desktop worker reads the saved passenger file, constructs the selected policy and advances the engine one timestamp at a time. At the last alighting completion or the absolute cutoff, it takes a snapshot and records each passenger's service times. If the cutoff falls inside a motion segment, the snapshot gives the position reached under the acceleration and speed limits at that instant. Events exactly at the cutoff take effect before the snapshot.

The worker sends the ordered events, passenger service times and outcome to the desktop process through a queue. At a chosen replay time the application applies every event through that instant and evaluates each moving car's position from its departure floor, target and elapsed travel time. Seeking backwards restarts this calculation from the beginning of the trace. Changing the playback speed changes the time selected for display. A user can therefore pause during an overload exit and inspect the trial scale reading while the confirmed passenger count still reflects the last successful boarding.

## 4.6 Service measures and export

The input CSV retains its original bytes. The exported timestamps express simulation ticks in seconds. To compute waiting and journey times the measurement layer subtracts the two tick counts before converting the interval to seconds. This keeps the strict long-wait test consistent with the engine's treatment of a boarding completion exactly 120 s after registration. The wall clock used to time controller calls is independent of the simulation clock.

The service window starts at 0 s. It ends when the entire input cohort has alighted or the simulation reaches the configured cutoff. Passenger waiting time runs from registration to boarding completion. Journey time runs from registration to alighting completion. The 95th-percentile wait uses linear interpolation between adjacent sorted observations at index 0.95(n − 1), with zero-based indexing. The long-wait proportion counts waits strictly greater than 120 s. The summary records a full-cohort statistic when every endpoint required for that statistic is available. Individual passenger rows retain each available timestamp at cutoff.

The peak queue counts registered passengers still awaiting successful boarding, including those with reservations. A service stop begins when a car starts opening its doors. A car contributes occupied time from its first successful boarding until its last occupant finishes alighting. Fleet utilisation divides the sum of those intervals by the number of cars times the service-window duration. Distance follows the physical path in metres, including any partial segment at cutoff. Travel with zero confirmed occupants contributes to empty distance. Separate counters measure the wall time spent inside assignment and standby policy calls and the number of such calls during the service window.

After service completion the worker can follow outstanding door, standby and clock events up to the absolute cutoff. The record gives the last observed arrival at a standby target that required no door cycle and the instant when the effective event calendar became empty. A movement total for the full trace includes these later segments. For example, an empty return after the last passenger alights is visible both in the event log and in the full-trace empty distance.

Each export includes the effective configuration, a byte-for-byte copy of the passenger input and a manifest with the code version and file digests. The batch runner checks those fields and the recorded status before reusing a terminal run. This allows an interrupted series to resume with its cutoff cases still available for analysis. [File formats and execution commands](../../README.md#scenario-files-and-batch-export)

## 4.7 Synthetic input and calibration records

The generator uses separate random streams for arrival intervals, journeys and body mass. The seed identifies the purpose, profile, demand level when applicable and replicate. Within a stationary search, scaling the same cumulative unit exponential draws changes the hourly rate. The corresponding passenger indices retain their trips and masses. The mass generator resamples values outside 40–120 kg, so extra mass draws do not shift arrival times or destinations.

The generator encodes each input as CSV and passes the bytes through the scenario loader. It rounds times to the simulation clock before selecting a lunch mixture or excluding arrivals at the end of the input window. The calibration runner checks registrations and completed alightings against two independent counts from the engine state. It publishes a checksummed record for each finished seed. Interrupted work resumes from verified records under the same source, environment and grid. The subsequent timing runs use separate seeds and record simulation time, export time as part of total elapsed time, and output size. [Calibration command](../../README.md#independent-calibration-and-timing)
