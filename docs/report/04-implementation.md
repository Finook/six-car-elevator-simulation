# Chapter 4. Implementation

## 4.1 Event time and car movement

All six cars use one event calendar. Each moving car schedules its arrival at the target floor using the rest-to-rest travel time in equation (3-1). A car crossing an intermediate floor has a continuous position that the dispatcher can observe. It receives no stop event there. Later assignments can change the stops following the target. If recovery removes the only pickup at that target after departure, the car finishes the segment and continues with its revised route without opening its doors there.

At each timestamp the engine processes physical completions, new registrations and recovery deadlines in that order. Numeric car and passenger identifiers resolve ties within each class. The engine then runs one dispatch round. Each accepted assignment updates the reservations before the dispatcher considers the next request. Pausing between timestamps retains the event calendar and any transfer or journey already underway.

## 4.2 Passenger service and capacity

Each stop has a floor, a list of pickups and a list of drop-offs. To propose a journey, the dispatcher identifies a car and two positions. The engine inserts the pickup into the existing route, then locates the drop-off in the resulting sequence. A matching floor at the specified position can serve both commitments in one visit. Before accepting the proposal, the engine forecasts the departing count and load at every stop. Alighting frees capacity first. An estimate of 75 kg per person applies to future transfers, with the forecast reset to zero when the last projected occupant leaves.

At the landing, an entrant stays in the waiting population throughout an entry attempt. A successful weight check moves the passenger to the onboard list and records the boarding time. A failed check records the trial load, keeps the doors open for the exit transfer and releases the unused reservations for that visit. The remaining passengers retain their registration times. The car view supplied to dispatch contains the measured total for confirmed occupants. The physical trace also records the temporary overload and the safe reading after exit.

The last alighting completion fixes the boarding list. At a stop with no alighters, opening completion fixes the list. This ordering matters when an alighter leaves the car empty while an older recovery request is pending. The engine can then release a conflicting ordinary reservation before the next entry starts. If the recovery passenger already holds a place on that car's locked list, the engine can promote the reservation in place. Transfers that have started run to completion. The minimum open dwell is measured from opening completion and overlaps these transfers.

## 4.3 Interface to dispatch

The engine gives the dispatcher immutable values for active registrations, car positions, current physical phases, remaining phase times, service commitments and measured onboard totals. It keeps the input records and the future calendar private. Scripted dispatchers exercise this interface in the physical model tests. The nearest-car, fixed-cost and traffic-adaptive policies will use the same assignment validation and recovery rules. [Controller contract](../requirements/controller-contract.md)
