![Cover banner](assets/cover.png)

# UNDERGRADUATE PROJECT PROPOSAL

<table>
<tr><th>Project Title</th><td>Development and Evaluation of a Six Car Elevator Simulation with Traffic Adaptive Dispatch</td></tr>
<tr><th>Student ID</th><td>202307090109</td></tr>
<tr><th>Supervisor Name</th><td>Leon Liang</td></tr>
<tr><th>Student Name</th><td>Yanming Lu</td></tr>
<tr><th>Student Major</th><td>Software Engineering</td></tr>
</table>

<table>
<tr><th>Date Submitted</th><td>13 November 2026</td></tr>
</table>

## Table of Contents

- [Chapter 1. Introduction](#section-245118826) … 1
  - [1.1 Background of Study](#section-245118827) … 1
  - [1.2 Project Aim](#section-245118828) … 2
  - [1.3 Project Objectives](#section-245118829) … 2
  - [1.4 Project Overview](#section-245118830) … 2
    - [1.4.1 Scope](#section-245118831) … 2
    - [1.4.2 Audience](#section-245118832) … 3
  - [1.5 Proposed Structure of the Report](#section-245118833) … 3
- [Chapter 2. Background Review](#section-245118834) … 4
  - [2.1 Fundamental Description of the Software](#section-245118835) … 4
  - [2.2 Background Review](#section-245118836) … 4
    - [2.2.1 Destination registration and contemporary group control](#section-245118837) … 4
    - [2.2.2 Heuristics and computational effort](#section-245118838) … 4
    - [2.2.3 Traffic awareness and standby positioning](#section-245118839) … 5
    - [2.2.4 Learning and prediction as related approaches](#section-245118840) … 5
    - [2.2.5 Load feedback and capacity handling](#section-245118841) … 5
    - [2.2.6 Verification and reproducible comparison](#section-245118842) … 5
  - [2.3 Limitations of Existing Works](#section-245118843) … 6
  - [2.4 Summary](#section-245118844) … 6
- [Chapter 3. Methodology](#section-245118845) … 7
  - [3.1 Problem Statement](#section-245118846) … 7
  - [3.2 Approach](#section-245118847) … 7
    - [3.2.1 Software Development Method](#section-245118848) … 7
    - [3.2.2 Requirements Gathering](#section-245118849) … 8
    - [3.2.3 Testing and Evaluation Techniques](#section-245118850) … 8
  - [3.3 Technology](#section-245118851) … 8
    - [3.3.1 Development Equipment and Software](#section-245118852) … 8
    - [3.3.2 Equipment Reference and Model Configuration](#section-245118853) … 9
    - [3.3.3 Architecture and Event Engine](#section-245118854) … 11
    - [3.3.4 Controller Interface and Capacity Reservations](#section-245118855) … 12
    - [3.3.5 Dispatch and Standby Algorithms](#section-245118856) … 13
    - [3.3.6 Traffic Generation and Demand Calibration](#section-245118857) … 15
    - [3.3.7 Experiment Design and Performance Analysis](#section-245118858) … 16
    - [3.3.8 Data Files, Interface and Acceptance Checks](#section-245118859) … 17
  - [3.4 Project Version Management Plan](#section-245118860) … 18
  - [3.5 Summary](#section-245118861) … 18
- [Chapter 4. Project Management](#section-245118862) … 19
  - [4.1 Activities](#section-245118863) … 19
  - [4.2 Schedule](#section-245118864) … 19
  - [4.3 Data Management Plan](#section-245118865) … 20
  - [4.4 Project Deliverables](#section-245118866) … 21
- [References](#section-245118867) … 22

<a id="section-245118826"></a>

## Chapter 1. Introduction

<a id="section-245118827"></a>

### 1.1 Background of Study

An elevator group must allocate a shared transport resource while requests arrive from different floors and compete for limited car space and rated load. In an office setting, the direction of demand changes during the working day: morning arrivals concentrate at the entrance, evening departures originate across occupied floors, and lunchtime brings substantial movement in both directions. A useful simulation therefore needs to represent the traffic profile, the information available when a request is assigned, and the service consequences of each allocation.

Destination registration provides the controller with a passenger’s origin and intended floor before a car is selected. This makes it possible to group compatible journeys and assess the stops created by a new allocation. So and Al-Sharif distinguish offline batch allocation from real-time destination allocation, providing a basis for examining how grouping decisions affect a car’s round trip [1]. The proposed project will use individual destination registration and compare three controllers within the same discrete event simulation.

A contemporary domestic engineering reference is the second phase of JD.com’s headquarters in Beijing. Mitsubishi Electric Building Solutions reported delivery of MAXIEZ elevators in 2022, including high-zone equipment rated at 1800 kg and 240 m/min, equivalent to 4 m/s, with group control and the Destination Oriented Allocation System. Its published figures describe a large building complex and do not identify the size or complete landing map of each individual group [2]. This project will adopt those published equipment ratings in a six-car reference model serving floors 1–19. The six-car bank and common service range are experimental configurations; they are not a reconstruction of an undocumented JD.com elevator bank.

Capacity will be represented through both passenger count and aggregate onboard load. The controller will receive the simulated car load after boarding, together with registered destinations and reservations. It will not receive the individual masses of people who are still waiting. This separation makes capacity estimates, unsuccessful boarding and reassignment part of the scheduling problem. The project’s central contribution will be a reproducible software environment for evaluating whether time-dependent dispatch and standby decisions improve waiting performance under these shared information and capacity conditions.

<a id="section-245118828"></a>

### 1.2 Project Aim

The project aims to design, implement and evaluate a configurable discrete event simulation of a six-car elevator group, comparing a traffic-adaptive dispatch strategy with nearest-car and fixed service-cost controllers under morning, evening and lunchtime demand.

<a id="section-245118829"></a>

### 1.3 Project Objectives

**Table 1-1 Project objectives and completion evidence**

| Objective | Completion evidence |
| --- | --- |
| Define a consistent system model | A documented configuration, state model, information boundary and set of service rules. |
| Develop a reusable simulation core | A deterministic event engine with passenger queues, motion, doors, capacity reservations and aggregate load feedback. |
| Implement three comparable controllers | Nearest-car, fixed service-cost and time-adaptive policies using the same controller interface. |
| Provide an inspectable application | A desktop interface for configuring, running, replaying and exporting scenarios and performance measures. |
| Verify correctness and evaluate performance | Automated invariant and scenario checks, 180 frozen passenger inputs and a planned 540-run paired benchmark. |

<a id="section-245118830"></a>

### 1.4 Project Overview

<a id="section-245118831"></a>

#### 1.4.1 Scope

The software will simulate one conventional traction-elevator group with six independent cars and a common set of 19 served floors. Floor 1 will be the main entrance. Users will be able to change the number of cars, served floors, rated load, speed, motion parameters, door timings, traffic profile and controller through configuration. A two-dimensional replay will show car movement, calls, queues and load state, while batch execution will produce the same results without animation.

The study will cover normal passenger operation, destination registration, load-aware allocation, unsuccessful boarding, standby positioning and scheduled changes between traffic modes. It will evaluate the complete service policy, including any additional empty movement created by standby control. Mechanical design, certification, emergency rescue, physical elevator integration and model training are outside the software development tasks. Published learning-based methods will inform the review, while the implemented adaptive controller will use explicit, inspectable rules.

<a id="section-245118832"></a>

#### 1.4.2 Audience

The primary audience will be the project supervisor and software engineering assessors, who need to examine the requirements, design decisions, implementation quality and evaluation evidence. The application will also support students exploring elevator scheduling and developers wishing to add a controller without rewriting the simulation. Its exported configurations, event records and analysis outputs will make the comparisons inspectable beyond the animation.

<a id="section-245118833"></a>

### 1.5 Proposed Structure of the Report

This proposal establishes the problem and intended software in Chapter 1, reviews the evidence guiding the design in Chapter 2, specifies the development approach and implementation technology in Chapter 3, and organises the activities, data and deliverables in Chapter 4. The subsequent project dissertation will use the implemented software, verification record and completed experiments to develop the implementation and evaluation chapters. Figure 1-1 shows the structure of this proposal.

![Figure 1-1 Structure of the project proposal](assets/figure-1-1.png)

**Figure 1-1 Structure of the project proposal**

<a id="section-245118834"></a>

## Chapter 2. Background Review

<a id="section-245118835"></a>

### 2.1 Fundamental Description of the Software

The proposed application will be a local simulation and evaluation tool. A scenario will define a building model and a saved sequence of passenger requests. A controller will select a car or leave a request pending, while the shared event engine will execute the resulting motion, door and passenger-transfer events. This separation will allow the same physical and passenger model to support all three policies. The visual replay will consume recorded events rather than determine the simulated passage of time.

Discrete event simulation is appropriate when the important changes occur at identifiable instants, such as request registration, arrival at a floor, completion of door opening and boarding. Swinarski’s elevator model provides a recent example of a Python simulation that combines passenger traffic, car movement and service statistics, and reuses arrival samples across experimental conditions [3]. The proposed model will extend this software pattern to destination registration and aggregate load feedback under a shared multi-car interface.

<a id="section-245118836"></a>

### 2.2 Background Review

<a id="section-245118837"></a>

#### 2.2.1 Destination registration and contemporary group control

Destination control changes the information available at assignment. A controller can consider whether a new passenger shares an existing stop or introduces a detour, instead of acting on an up or down hall call alone. So and Al-Sharif’s allocation analysis is particularly relevant to the proposed morning grouping rule [1]. All implemented policies will therefore receive the same registered destinations; a comparison will not give the adaptive controller access to information hidden from its baselines.

The JD.com project demonstrates a domestic use of destination-oriented allocation alongside group control. The manufacturer describes registering a destination in advance through an ID card and distributing users according to their destination floor [2]. This supports the choice of a destination-registration interface and equipment ratings. The proposed simulator will not reproduce the manufacturer’s proprietary AI controller or claim access to its traffic measurements.

<a id="section-245118838"></a>

#### 2.2.2 Heuristics and computational effort

Gharbi compares directional heuristics with genetic-algorithm and simulated-annealing approaches to group control, including configurations with four cars. The study makes the relationship between service performance and computational effort explicit [4]. For this project, a nearest-car rule will provide a transparent reference, and a fixed insertion-cost rule will provide a stronger comparator that considers existing commitments. Both will remain computationally inspectable, allowing the evaluation to focus on the extra decisions introduced by the time-adaptive policy.

<a id="section-245118839"></a>

#### 2.2.3 Traffic awareness and standby positioning

The location of an idle car affects its response to the next request. Tsai et al. investigate standby positioning using recent demand and a movement penalty. Their reported tables and discussion show that shorter waits can be accompanied by additional movement and energy consumption [5]. The proposed study will consequently record empty distance and total distance alongside waiting measures. Morning lobby return and evening distributed standby will be evaluated as parts of the adaptive policy, with their operating cost visible in the outputs.

<a id="section-245118840"></a>

#### 2.2.4 Learning and prediction as related approaches

Wan, Lee and Shin formulate traffic-pattern-aware dispatch through deep reinforcement learning. Their institutional abstract identifies a unified learning approach to varying traffic patterns [6]. Zhang et al. combine predicted passenger arrivals with group scheduling using Transformer-based destination prediction [7]. These studies establish useful research context for traffic awareness and advance information. They do not establish that a timetable-based heuristic will reproduce the performance of a trained or predictive controller. The proposed project will examine a smaller, explicitly specified control mechanism that can be developed and validated within the project schedule.

<a id="section-245118841"></a>

#### 2.2.5 Load feedback and capacity handling

Manufacturer documentation describes full-load bypass, reassignment when a car cannot collect all waiting passengers, and an overload holding stop that keeps the doors open until the load is reduced [8]. These functions motivate explicit load states and boarding outcomes in the simulation. The documented NEXIEZ family is a technical reference for these functions; it will not be described as the particular model installed at JD.com. The simulator will use a declared conservative operating limit equal to rated load and ideal aggregate feedback, rather than assume an undocumented sensor accuracy or universal overload threshold.

<a id="section-245118842"></a>

#### 2.2.6 Verification and reproducible comparison

Lynch et al. examine simulation verification and identify the need for a clearer connection between verification practice and the model being assessed [9]. The project will turn this concern into executable invariants, small hand-calculated scenarios and checks of controller information access. Saved passenger inputs will separate traffic generation from dispatch execution. This will make a performance difference traceable to a controller decision rather than a different random stream or an animation setting.

**Table 2-1 Evidence informing the proposed software**

| Source | Relevant contribution | Design consequence |
| --- | --- | --- |
| So and Al-Sharif [1] | Destination allocation and round-trip analysis. | Common destination-registration information and morning grouping. |
| Swinarski [3] | Python elevator simulation and reused traffic samples. | Shared event model and frozen inputs across policies. |
| Gharbi [4] | Heuristic and optimisation comparisons. | Transparent baselines and recorded dispatch time. |
| Tsai et al. [5] | Demand-related standby with operating trade-offs. | Record empty movement as well as waiting. |
| Wan et al.; Zhang et al. [6], [7] | Traffic-aware learning and predictive scheduling. | Context for adaptation; no requirement to train a model. |
| Lynch et al. [9] | Simulation verification practice. | Invariant tests and traceable scenario verification. |

<a id="section-245118843"></a>

### 2.3 Limitations of Existing Works

The reviewed studies differ in destination information, forecasting, physical models, objectives and traffic. Their performance figures cannot be transferred directly to the six-car configuration. Destination allocation, predictive scheduling, optimisation and standby also affect different control decisions. The comparison will specify those differences and hold the remaining information and service rules constant.

The project will compare three inspectable policies with a shared boundary between registered demand, measured load and hidden mass. The fixed-cost comparator will assess whether time-dependent rules add value beyond existing commitments. Matched morning, evening and lunchtime tests will identify useful operating conditions.

<a id="section-245118844"></a>

### 2.4 Summary

The review supports destination registration, explicit capacity handling and reproducible comparisons of waiting, computation and movement. Chapter 3 specifies the development method and implementation.

<a id="section-245118845"></a>

## Chapter 3. Methodology

This chapter separates the development approach from the concrete technologies and model settings. Section 3.2 describes a reusable process for defining, building and evaluating the software. Section 3.3 specifies the development equipment, implementation components, control rules and experiment configuration that will make that process executable.

<a id="section-245118846"></a>

### 3.1 Problem Statement

A controller that reacts to the nearest call can create additional stops, extend existing commitments or send a car with insufficient remaining capacity. Traffic direction also changes the value of grouping and standby decisions. The software problem is to represent these interactions consistently and expose a controller interface through which alternative policies can be compared. The research question is: under matched morning, evening and lunchtime passenger inputs, how does a scheduled traffic-adaptive policy affect mean waiting time relative to nearest-car and fixed service-cost dispatch when destination registration and aggregate load feedback are shared?

The evaluation will assess the complete policy rather than attribute every difference to one isolated rule. The adaptive controller will change both allocation preferences and idle-car positioning. Its comparisons will therefore include the extra empty travel caused by those decisions. Correctness will be established through the common event, capacity and information rules before performance is interpreted.

<a id="section-245118847"></a>

### 3.2 Approach

<a id="section-245118848"></a>

#### 3.2.1 Software Development Method

An iterative development approach will organise the work around small, verifiable increments. The first increment will establish a minimal event model with deterministic passenger movement. Subsequent increments will add capacity and reservations, interchangeable controllers, user-facing configuration and replay, and the batch experiment workflow. Each increment will have a small acceptance set and a working baseline, so later scheduling features can be traced to a stable simulation core.

The modelling process will identify entities, observable states, events and invariants before implementation. Physical service rules will be separated from allocation decisions, and presentation will be separated from simulated time. This approach is transferable to other resource-allocation simulations: the reusable element is the separation of workload, system dynamics, decision policy and measurement. It does not depend on a particular elevator count, programming language or commercial controller.

<a id="section-245118849"></a>

#### 3.2.2 Requirements Gathering

Requirements will be gathered through the assignment template, recent research, public equipment documentation and supervisor review. The evidence review will distinguish source-supported equipment properties from project assumptions. A requirements catalogue will connect each functional requirement to a design component and an acceptance check. Supervisor discussion will be used to resolve priorities and review the proposed application.

The functional requirements will cover scenario configuration, destination registration, concurrent car service, load feedback, controller selection, batch execution, replay and export. Quality requirements will cover determinism, traceability, responsive interaction and extension through a common controller contract. Numerical settings and user controls will be documented together, so a changed configuration cannot silently alter the meaning of an experiment.

<a id="section-245118850"></a>

#### 3.2.3 Testing and Evaluation Techniques

Verification will combine hand-calculated scenarios, unit and integration checks, state invariants and event-trace inspection. A test will establish a specific behaviour, such as the travel time for a short segment or the restoration of a rejected passenger to the waiting state. Information-access checks will test that hidden passenger mass cannot influence allocation before an observable boarding outcome. This evidence will complement the broader verification concerns identified in recent simulation research [9].

The comparative evaluation will use blocking by saved passenger input. Every controller will run the same input under the same initial and physical conditions, and analysis will compare the resulting run-level outcomes within each block. An independent pilot stage will set the demand levels before formal inputs are generated. These methods will support a fair comparison without requiring a particular outcome or treating individual passengers as independent replications.

<a id="section-245118851"></a>

### 3.3 Technology

<a id="section-245118852"></a>

#### 3.3.1 Development Equipment and Software

Development and batch experiments will use the existing Windows laptop described in Table 3-1. The proposed simulator will use CPU execution. The listed software versions have been checked on the development machine and will define the initial project environment. Python dependencies and the exact environment used for the completed experiments will be recorded with the release.

**Table 3-1 Development environment**

| Component | Specification and planned role |
| --- | --- |
| Computer | ASUS TUF Gaming F15 FX507VV; Intel Core i9-13900H, 14 cores and 20 logical processors; 16 GB installed RAM. |
| Operating system | Windows 11 Home Chinese, build 26200; local desktop application and experiment execution. |
| Language | Python 3.13.7, 64-bit; simulation, controllers, exports and analysis. |
| Interface | Tkinter with Tcl/Tk 8.6.15; forms, controls, car/queue display and replay. |
| Plots and numeric arrays | Matplotlib 3.10.8 and NumPy 2.4.3; performance plots and run-level analysis. |
| Testing | pytest 8.2.0 and Python standard-library assertions; unit, integration and invariant checks. |
| Version control | Git 2.51.0 for Windows; tagged configurations, source code and experiment scripts. |
| Standard-library components | heapq, dataclasses, enum, random, csv, json, hashlib, pathlib, time and statistics. |

<a id="section-245118853"></a>

#### 3.3.2 Equipment Reference and Model Configuration

The published JD.com specification will anchor the rated load, rated speed and choice of destination registration [2]. Table 3-2 separates those sourced properties from the project’s modelling choices. All six cars will initially be empty at floor 1 with closed doors. Each traffic period will be simulated as an independent terminating scenario, allowing an identical initial condition for the three controllers. A later configuration may change car count or physical parameters without changing the underlying interfaces.

**Table 3-2 Equipment evidence and experimental assumptions**

| Parameter | Reference value | Status |
| --- | --- | --- |
| Rated car load | 1800 kg | JD.com high-zone equipment specification. |
| Rated speed | 4 m/s (240 m/min) | JD.com high-zone equipment specification. |
| Destination registration | Origin and destination known at assignment | Supported by the JD.com DOAS description; one-person registration is a model assumption. |
| Car group and landings | 6 cars; floors 1–19; entrance at 1 | Experimental bank and common service range. |
| Passenger-count limit | 24 persons per car | Separate project assumption; not an inferred manufacturer nameplate rating. |
| Vertical geometry and motion | 4 m per floor; acceleration and deceleration 1 m/s² | Uniform geometry and rest-to-rest motion assumptions. |
| Door and transfer timing | Open 2 s; close 2 s; minimum open dwell 2 s; each passenger transfer 1 s | Configurable service assumptions; transfers overlap the minimum dwell. |
| Passenger mass | Normal N(75, 15²) kg, rejection-sampled to 40–120 kg | Synthetic distribution; not an observed employee-weight dataset. |
| Load feedback | Ideal current aggregate kg; operating limit 1800 kg | Simulated sensor interface and conservative operating rule. |
| Scenario timing | Arrivals for 3600 s; absolute cutoff at 10800 s | Up to 7200 s to drain after new arrivals stop. |

For a segment between floors, vertical distance will be d = 4|f₂ − f₁| metres. With rated speed v and common acceleration/deceleration a, the model will use a triangular speed profile when the rated speed cannot be reached, and a trapezoidal profile otherwise. Equation (3-1) gives the rest-to-rest travel time. At the configured values, one floor takes 4 s, four floors take 8 s and an eighteen-floor segment takes 22 s. These are model calculations, not measured JD.com journey times.

$$
t(d)=\begin{cases}
0 & \text{if } d=0,\\
2\sqrt{d/a} & \text{if } 0<d<v^2/a,\\
d/v+v/a & \text{if } d\ge v^2/a.
\end{cases}\tag{3-1}
$$

A car will not stop at a floor that it merely passes. At an actual stop it will open, allow all due passengers to alight, and then process assigned boarders in original registration order. The minimum dwell will overlap passenger transfers, giving a normal stop duration of 2 + max(2, n_out + n_in) + 2 seconds. A rejected entry and subsequent exit will add two transfer seconds. Door closing and movement will remain blocked while a transfer or an overload state is active.

<a id="section-245118854"></a>

#### 3.3.3 Architecture and Event Engine

The simulation package will contain separate scenario generation, event-engine, physical-service, controller, metrics and interface modules. Passenger records will contain an anonymous ID, arrival time, origin, destination, hidden mass and service timestamps. Car records will contain physical position, direction, motion state, door state, ordered stops, occupancy, aggregate load and reservations. The engine will be the sole component permitted to advance time or complete a physical transfer. Figure 3-1 shows the separation between controller observations and private workload information.

![Figure 3-1 Planned simulation architecture and controller information](assets/figure-3-1.png)

**Figure 3-1 Planned simulation architecture and controller information**

An event calendar implemented with heapq will order events by simulated time, event class and a monotonically increasing sequence number. At equal times, completed physical actions will be applied first, new registrations second, and one coalesced dispatch update third. Within physical actions, a stop will process alighting before boarding. Deterministic passenger and car IDs will resolve remaining ties. An in-progress motion segment will complete at its current target before a newly assigned route can take effect.

The engine will emit structured events for registration, allocation, motion, door operation, alighting, boarding, load change, rejection, reassignment and completion. Batch and animated execution will use this same calendar. Tkinter will poll a worker process through a message queue, and replay speed will change only presentation timing. The worker will return run results and a compact event stream without allowing display callbacks to alter the model state.

<a id="section-245118855"></a>

#### 3.3.4 Controller Interface and Capacity Reservations

Each controller will implement choose_assignment(snapshot, request) and choose_standby(snapshot, car). An allocation result will identify a car and pickup/drop-off insertion positions, or indicate that the request remains pending. The snapshot will expose arrived registrations, call ages, registered destinations, car position and direction, committed stops, counts, reservations and current measured aggregate load. It will omit future arrivals and all individual actual masses, including masses of passengers already onboard. The physical-service layer will enforce the rules independently of the selected policy.

Candidate routes will preserve the order of existing stops, keep every onboard destination, and place a new pickup before its drop-off. For each proposed pickup, a reservation ledger will project count and load across the route. Count must stay within 24 and estimated load within 1800 kg. Projection will begin with the measured current load and add or subtract the same 75 kg estimate for future boarding or alighting, with a lower bound of zero. It will include every unboarded reservation and will never subtract a future passenger’s true mass. A request with no feasible insertion will retain its arrival time and be reconsidered after a real state change.

The estimated load can still differ from the physical boarding outcome. The kernel will simulate an attempted entry and update aggregate load. If it exceeds 1800 kg, the doors will remain open and the last entrant will exit. Boarding at that stop will then cease; left-behind reservations will be released and their passengers requeued with original timestamps. Rejected passengers, and passengers waiting at least 120 s, will enter a common oldest-first recovery queue. The next genuinely empty car will reserve an exclusive pickup for its oldest passenger, ignoring soft zones. Conflicting unboarded reservations will be released and reassigned; onboard destinations will be preserved. This avoids unchanged-load retry loops and provides a common recovery mechanism for all controllers. It is not a guarantee of a particular maximum waiting time.

![Figure 3-2 Boarding, aggregate weighing and overload handling](assets/figure-3-2.png)

**Figure 3-2 Boarding, aggregate weighing and overload handling**

<a id="section-245118856"></a>

#### 3.3.5 Dispatch and Standby Algorithms

The nearest-car controller N will select the feasible car with the smallest current vertical distance to a request’s origin. Predicted pickup time and numeric car ID will break ties. Within that car, the shared insertion evaluator will select the lowest-cost feasible route. Uncommitted idle cars will remain at their last floor. This baseline is intentionally simple while retaining the same capacity and physical-service protections as the other policies.

The fixed controller F will evaluate feasible insertions across all cars. Its score will be the new passenger’s predicted wait, plus positive pickup delays imposed on existing assigned waiting passengers, plus 0.25 times the new passenger’s predicted in-car time and positive alighting delays imposed on onboard passengers. Each component will be expressed in seconds. The 0.25 weight is a declared project setting, not an empirically optimal coefficient. Scores will use the shared motion and service model and only controller-visible information. F will leave idle cars at their last floor.

$$
C_F = W_{\mathrm{new}} + \sum \Delta W_{\mathrm{existing}}^{+}
+ 0.25\left(R_{\mathrm{new}} + \sum \Delta A_{\mathrm{onboard}}^{+}\right).\tag{3-2}
$$

The adaptive controller T will use the same F score and add a 15 s soft-sector penalty to incompatible dominant-direction requests. In the six-car configuration, cars 1–6 will have preferred upper-floor sectors 2–4, 5–7, 8–10, 11–13, 14–16 and 17–19. Morning incoming requests will be classified by destination sector, and evening outgoing requests by origin sector. Other requests will have no sector penalty. A car may serve outside its preferred sector whenever the complete cost favours that assignment, and recovery requests will override the penalty. No deliberate passenger batching delay will be introduced. For C cars, preferred sector j will extend from 2 + floor(18(j - 1)/C) to 1 + floor(18j/C), for j = 1, ..., C. Each sector will use its lower integer midpoint as the distributed standby floor. This reproduces the six-car sectors above and defines the four- and eight-car sensitivity configurations.

During the morning mode, T will return uncommitted idle cars to floor 1. During evening mode it will distribute them to the sector centres 3, 6, 9, 12, 15 and 18. During the first half of lunchtime it will use those distributed positions, and during the second half it will return idle cars to floor 1. Lunchtime allocation will use the fixed service-cost mechanism without sector penalties, balancing the delays generated by travel in both directions. Actual calls will take precedence over parking, subject to completion of a motion segment already underway. A mode change will not cancel a passenger’s assignment or reset the system.

These rules are proposed, scheduled heuristics informed by destination-allocation and standby research; they are not a reproduction of a proprietary or learned controller. The ride-time weight and sector penalty will be frozen before formal inputs are generated. The benchmark will determine their service consequences, and separately labelled sensitivity runs will examine whether conclusions depend strongly on these settings.

![Figure 3-3 Proposed dispatch policies and traffic-specific behaviour](assets/figure-3-3.png)

**Figure 3-3 Proposed dispatch policies and traffic-specific behaviour**

<a id="section-245118857"></a>

#### 3.3.6 Traffic Generation and Demand Calibration

Each scenario will generate exponential interarrival times for a Poisson arrival process, then assign a trip type according to Table 3-3. Incoming trips will run from floor 1 to a uniformly selected upper floor; outgoing trips will reverse that pattern. Interfloor trips will select two distinct floors from 2–19. The traffic mixtures, synthetic mass distribution and nominal clock windows are controlled experimental assumptions. They will not be described as measured JD.com traffic or work schedules.

**Table 3-3 Planned synthetic traffic profiles**

| Scenario and nominal time | Incoming / outgoing / interfloor | Adaptive service emphasis |
| --- | --- | --- |
| Morning, 08:00–09:00 | 85% / 10% / 5% | Destination sectors and return to floor 1. |
| Evening, 17:00–18:00 | 10% / 85% / 5% | Origin sectors, downward collection and distributed standby. |
| Lunch, 12:00–12:30 | 20% / 60% / 20% | Bidirectional allocation and distributed standby. |
| Lunch, 12:30–13:00 | 60% / 20% / 20% | Bidirectional allocation and return to floor 1. |

Arrival rates will be chosen through an independent calibration stage after the F controller and physical model pass verification. For each stationary traffic mixture, F will run five calibration seeds with a 1800 s warm-up and 3600 s measurement window. Candidate arrival rates will be bracketed between passing and failing operation and refined on a recorded grid. A rate will pass when measurement-period throughput reaches at least 95% of arrivals and net backlog growth remains within 5% of arrivals across the five seeds. These are conservation-related operational criteria, not independent tests of stability.

The highest rate in the contiguous passing range will define an operational reference μ. Light and high demand will then be set to 0.50μ and 0.90μ. For lunch, μ will be the smaller reference obtained from its two stationary mixtures, so the arrival rate stays constant when their direction proportions change. Calibration seeds will be disjoint from formal seeds. The measured rates, implementation version and complete configuration will be frozen before generating formal inputs. Their numerical values are not yet available, and μ will not be presented as the real building’s measured handling capacity.

<a id="section-245118858"></a>

#### 3.3.7 Experiment Design and Performance Analysis

The main experiment will contain three policies, three traffic periods and two demand levels, with 30 independently generated inputs in each traffic–demand condition. This gives 180 saved passenger files and 540 planned runs. Each file will contain the same arrivals, destinations and hidden masses for all three policies. A file and its three policy runs form one matched block. The 30 blocks in a condition, rather than its individual passengers, will provide the independent replications. Thirty is a practical initial replication choice; achieved confidence-interval precision will be reported after execution.

![Figure 3-4 Planned benchmark with shared passenger inputs](assets/figure-3-4.png)

**Figure 3-4 Planned benchmark with shared passenger inputs**

The primary outcome will be the mean wait in each completed run, measured from original registration to successful boarding completion. Mean arrival-to-alighting time will include the full passenger journey. Secondary measures will include the run-level 95th-percentile wait, proportion waiting more than 120 s, maximum waiting queue, final completion time and overload rejections. Car records will provide total distance, empty distance, stops and occupied-car utilisation. perf_counter_ns will record controller computation time separately from simulated time and visual rendering. Distance measures will be interpreted as movement costs, not converted into kilowatt-hours without a validated energy model.

For each of the six traffic–demand conditions, analysis will report the paired run-level differences T−F and T−N and their two-sided 95% t confidence intervals based on 30 differences. Negative differences in mean wait will indicate shorter waits for T. Interval width and changes in the secondary measures will inform interpretation, rather than a claim that one strategy wins everywhere. Reusing inputs will control workload differences across policies; it will not turn passengers within one run into independent statistical samples.

New arrivals will stop at 3600 s. Service will continue until all passengers finish or the absolute simulation time reaches 10800 s. A cutoff run will retain waiting and onboard counts, failure status and trace information. An average for completed passengers will not be labelled a complete-cohort mean. Any common model fix or revised cutoff will be documented and applied to every policy in the affected input blocks before drawing a complete-block performance conclusion. No unsuccessful runs will be silently discarded.

Sensitivity experiments will be reported separately from the 540-run main benchmark. They will vary car count to four and eight, door durations by ±20%, and the location parameter of the synthetic mass distribution to 60 and 90 kg while retaining its declared bounds. Each change will be applied to all three policies on matched inputs and will retain the main benchmark’s absolute arrival rates. Results will therefore examine sensitivity to resources or service assumptions rather than recalibrate each policy to a different demand. No additional algorithm will be selected by tuning against the formal inputs.

<a id="section-245118859"></a>

#### 3.3.8 Data Files, Interface and Acceptance Checks

A scenario JSON file will record building parameters, time windows, profile proportions, seed, arrival rate and controller settings. A passenger CSV file will store anonymous ID, arrival seconds, origin, destination and mass_kg; the loader will keep mass inside the kernel. A run-summary CSV will store scenario ID, policy, configuration hash, code version, completion status, cohort counts and metrics. Optional event JSON Lines will support audit and replay. Each input file will have a SHA-256 digest so the experiment runner can confirm that all policy runs used identical content.

The Tkinter interface will offer configuration validation, policy selection, batch execution, pause/replay and export. It will display six car shafts in the reference scenario with current floor, direction, door state, occupancy and aggregate load. Invalid landings, non-positive speeds, inconsistent time windows and malformed passenger files will be rejected with a precise message. The batch runner will use the same validation layer and will write outputs to a new run directory, preserving the frozen inputs.

**Table 3-4 Planned verification and acceptance scenarios**

| Scenario | Required behaviour |
| --- | --- |
| Motion and stop timing | Match the hand-calculated triangular/trapezoidal cases and the declared dwell/transfer formula. |
| Six-car concurrency and simultaneous events | Preserve deterministic ordering, independent car state and one valid transition per event. |
| Count and load limits | Exercise 24 light passengers, fewer heavy passengers and an estimated-feasible allocation that physically overloads. |
| Rejected boarding and recovery | Hold doors, restore safe load, preserve waiting age and obtain a later empty-car pickup without a retry loop. |
| Information access | Changing hidden mass alone cannot alter pre-boarding assignments when visible state is unchanged. |
| Reservations and mode changes | Prevent double use of projected capacity and preserve existing assignments at the lunch transition. |
| Passenger conservation and determinism | Every passenger is waiting, onboard or completed exactly once; identical files and settings reproduce the event log. |
| Replay and cutoff handling | Replay speed leaves metrics unchanged; cutoff runs retain unfinished passengers and an explicit failure status. |

<a id="section-245118860"></a>

### 3.4 Project Version Management Plan

Git will track the simulation core, controllers, interface, tests, analysis and scenario configuration. Feature branches will merge after their acceptance checks pass. Annotated tags will identify the verified physical model, controller-complete release and frozen benchmark. Each run will record its commit and configuration digest.

Code, configurations and small frozen inputs will be versioned. Generated logs and temporary outputs will remain in named output directories. Post-freeze changes will require a recorded reason and a new release identifier. Zotero will maintain the reference library, with evidence exports retained alongside the writing record.

<a id="section-245118861"></a>

### 3.5 Summary

The shared simulation will establish correctness before policy comparison. Explicit motion, load and information rules, independent calibration and frozen matched inputs will support the planned 540-run evaluation of waiting, movement and computation.

<a id="section-245118862"></a>

## Chapter 4. Project Management

<a id="section-245118863"></a>

### 4.1 Activities

Development will proceed through requirements and evidence review, physical-model construction, controller implementation, interface integration, verification, calibration and evaluation. Each activity will produce an inspectable artifact. Model and controller work will be completed before formal traffic generation, so changes in interpretation can be resolved without tuning against the benchmark. Table 4-1 identifies the principal activities and their dependencies.

**Table 4-1 Planned development activities**

| Activity | Output and completion condition |
| --- | --- |
| Requirements and source review | Requirements catalogue, evidence notes and an approved model boundary. |
| Event and physical model | Deterministic motion, doors, passenger transfers, reservations and load/recovery checks. |
| Controller development | N, F and T operate through one tested interface with fixed settings. |
| Interface and export | Validated configuration, inspectable replay and batch outputs from the shared engine. |
| Verification and calibration | Acceptance record, independent pilot results and frozen demand/configuration files. |
| Formal evaluation and writing | 540 planned main runs, paired analysis, sensitivity results and the final dissertation. |

The main development risks are inconsistent state transitions, optimistic capacity forecasts and late changes to the experiment configuration. Small scenario tests and event traces will address state errors; physical load feedback and recovery tests will address forecast mismatch; a tagged calibration release will fix the settings used for formal inputs. If interface development takes longer than expected, the command-line batch runner will preserve the evaluation capability while visual controls are completed.

<a id="section-245118864"></a>

### 4.2 Schedule

The working schedule will use twelve relative development weeks, as shown in Figure 4-1. It will be mapped to the module’s teaching calendar with the supervisor when the project start and submission dates are confirmed. Calendar deadlines will be confirmed against the module schedule.

![Figure 4-1 Planned relative development schedule](assets/figure-4-1.png)

**Figure 4-1 Planned relative development schedule**

Weeks 1–2 will establish the requirements, evidence review and model. Weeks 3–4 will produce the event and physical-service core. Weeks 5–6 will implement the controllers and capacity/recovery logic. Weeks 6–8 will integrate the interface, exports and verification. Week 9 will complete independent demand calibration and freeze the benchmark configuration. Weeks 10–11 will run the main and sensitivity experiments and analyse the outcomes. Week 12 will consolidate the dissertation, reproducibility package and demonstration. Writing and source checking will continue throughout these activities.

<a id="section-245118865"></a>

### 4.3 Data Management Plan

All passenger inputs will be generated synthetically. Anonymous IDs and artificial mass values will represent model entities; the project does not plan to collect personal body weights, employee tracking records or private JD.com traffic logs. Public manufacturer specifications and research papers will be recorded with their bibliographic identity and evidence location. Source-supported facts, derived calculations and project assumptions will remain distinct in the configuration and writing record.

The data directory will separate source documents, frozen inputs, calibration outputs, formal outputs and analysis. Each run directory will contain a manifest identifying code version, environment, input digest, configuration, timestamps and completion state. Frozen passenger files will be treated as read-only during experiments. Analysis will read these recorded outputs rather than manually transcribed values, and figures will be regenerated from the same analysis scripts when results are available.

The project directory and Git history will be backed up to a second local or user-controlled storage location after each tagged milestone. A backup will be checked by restoring a configuration and a small test input. Downloaded publications will retain their source details, and any materials distributed with the final software will follow their applicable licences. Zotero records and evidence notes will support traceability of the report’s references without replacing the original publications.

<a id="section-245118866"></a>

### 4.4 Project Deliverables

The completed project will deliver a documented Python application, three controller implementations, configurable synthetic scenarios, automated verification checks and a reproducible evaluation workflow. The dissertation will present the implemented design, verification evidence, calibrated experiment settings and results obtained from the frozen inputs. A demonstration will show a reference six-car run and explain how a user can change its configuration or select another controller.

**Table 4-2 Planned final project deliverables**

| Deliverable | Evidence provided |
| --- | --- |
| Simulation application | Runnable desktop and batch modes, installation instructions and a configuration guide. |
| Controller and model documentation | Shared interfaces, allocation/standby rules, motion equations, capacity assumptions and information boundaries. |
| Verification package | Scenario tests, invariant checks and logs linking requirements to observed behaviour. |
| Evaluation package | Calibration record, 180 frozen main inputs, 540 planned main-run records, analysis scripts and separate sensitivity outputs. |
| Dissertation and demonstration | Source-linked findings, readable figures, editable PPT diagram sources and a repeatable demonstration. |

Together, the application, verification record and matched inputs will provide a reproducible basis for evaluating how scheduled control affects service across the three traffic periods.

<a id="section-245118867"></a>

## References

[1] A. So and L. Al-Sharif, “Calculation of the elevator round-trip time under destination group control using offline batch allocations and real-time allocations,” *Journal of Building Engineering*, vol. 22, pp. 549–561, Mar. 2019, doi: 10.1016/j.jobe.2019.01.013.

[2] Mitsubishi Electric Building Solutions Corporation, “Mitsubishi Electric Building Solutions Delivers 123 Elevators to Large Office Building in China,” Mitsubishi Electric Building Solutions Corporation, Corporate project release, Aug. 2022. Accessed: Nov. 08, 2026. [Online]. Available: https://www.mebs.com/news/pdf/220802en.pdf

[3] D. Swinarski, “Modelling elevator traffic with social distancing in a university classroom building,” *Building Services Engineering Research and Technology*, vol. 42, no. 1, pp. 82–97, 2021, doi: 10.1177/0143624420966257.

[4] A. Gharbi, “Exploring Heuristic and Optimization Approaches for Elevator Group Control Systems,” *Applied Sciences*, vol. 14, no. 3, p. 995, 2024, doi: 10.3390/app14030995.

[5] I.-N. Tsai, Y.-X. Wu, Y.-H. Huang, Y.-C. Chen, and J.-J. Ding, “Optimization of Elevator Standby Scheduling Strategy in Smart Buildings,” *Applied System Innovation*, vol. 8, no. 5, p. 132, 2025, doi: 10.3390/asi8050132.

[6] J. Wan, K. Lee, and H. Shin, “Traffic pattern-aware elevator dispatching via deep reinforcement learning,” *Advanced Engineering Informatics*, vol. 61, p. 102497, Aug. 2024, doi: 10.1016/j.aei.2024.102497.

[7] J. Zhang, A. Tsiligkaridis, H. Taguchi, A. Raghunathan, and D. Nikovski, “Transformer Networks for Predictive Group Elevator Control,” in *2022 European Control Conference (ECC)*, Jul. 2022, pp. 1429–1435. doi: 10.23919/ecc55457.2022.9838059.

[8] Mitsubishi Electric Building Solutions Corporation, “NEXIEZ-MRL Version2: Passenger Elevators, Machine-Room-Less System,” Mitsubishi Electric Building Solutions Corporation, Technical documentation GN030-C INA-2511, Nov. 2025. Accessed: Nov. 08, 2026. [Online]. Available: https://www.mebs.com/resources/downloads/pdf/gn030.pdf

[9] C. J. Lynch, S. Y. Diallo, H. Kavak, and J. J. Padilla, “A content analysis-based approach to explore simulation verification and identify its current challenges,” *PLOS ONE*, vol. 15, no. 5, p. e0232929, 2020, doi: 10.1371/journal.pone.0232929.
