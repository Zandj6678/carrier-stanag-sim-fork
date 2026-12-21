# NATO CAS information standards and a project-derived event template

> **Status**: public-source synthesis for software design. This is **not** an
> official NATO message specification, not a substitute for APP-11/ADatP-3,
> and contains no controlled content. Real interfaces require the applicable
> NATO/national standards through authorized channels.

## 1. Short answer

There is **no single public NATO “CAS event” JSON template**. NATO layers the
problem:

| Layer | Standard / publication | What it gives you | Public? |
|---|---|---|---|
| Doctrine / TTP | **ATP-27 (AJP-3.3.2) Air Interdiction and Close Air Support** | CAS roles, request/ brief/ execution flow, control types, FAC/JTAC integration | Public summaries exist; current edition may be restricted |
| Doctrine | **STANAG 3736** Offensive/Attack Air Support Operations | Agreement behind attack/CAS operations | Not generally public |
| Personnel | **STANAG 3797** Forward Air Controllers | FAC qualification/standards | Not generally public |
| Message text formats | **APP-11 NATO Message Catalogue**, built on **ADatP-3**, governed by **STANAG 7149** | Formatted messages (CAS request/brief/execution, ATO/OPTASK, etc.); slash-delimited or XML | Catalogue is not public; national access only |
| Tactical data link | **STANAG 5516** (Link 16, J-series) | Real-time C2/target/assignment exchanges | Interface specs controlled |
| Tactical data link | **STANAG 5519** (VMF) | Digital fires/CAS/coordination messages | Interface specs controlled |
| ISR support | **STANAG 4609** (FMV), **4607** (GMTI), **4559** (NSILI) | Video/GMTI/ISR library exchange | Parts public/controlled |
| Simulation interop | **STANAG 4603** (HLA), SISO C2SIM | Simulation-to-C2 event exchange (not CAS-specific) | Standards exist; CAS FOM is project-specific |

**Not CAS event standards:** STANAG 4586 is UAS control (CUCS/VSM), and
STANAG 3733 is laser pulse-repetition-frequency coding. They may be *transport*
or *supporting* standards for a UAV CAS system, but they do not define CAS event
content.

The de facto operational “template” is the **9-line CAS brief** plus the
request/execution prowords from ATP-27/JP 3-09.3-style doctrine. APP-11 carries
formatted equivalents; Link 16/VMF carry digital target/coordination messages.

## 2. The 9-line CAS brief (field semantics)

| Line | Field | Notes |
|---|---|---|
| 1 | IP (initial point) | Named point / grid |
| 2 | Heading | IP → target, magnetic |
| 3 | Distance | IP → target, NM |
| 4 | Target elevation | ft MSL |
| 5 | Target description | Type/layout |
| 6 | Target location | MGRS / lat-lon |
| 7 | Type of mark | Laser code, IR pointer, smoke, WP |
| 8 | Friendlies | Location relative to target; danger-close distance |
| 9 | Egress | Direction after attack |
| Remarks | Threats, restrictions, TOT, attack heading, laser code, BDA | Free text / structured |

A CAS **request** (FAC/JTAC → aircraft) typically adds: supported unit,
control type (1/2/3), release method, weapon/category, TOT, and remarks.

## 3. Project-derived canonical event

We use one strict JSON schema ([`cas-event.schema.json`](cas-event.schema.json))
and one example ([`cas-event.example.json`](cas-event.example.json)). Key
design choices:

- event envelope (`event_id`, `event_time`, `source`, `type`, `severity`)
  matches the ops pipeline in `docs/architecture.md`;
- `brief` carries the 9-line semantics in structured fields;
- `control` captures Type 1/2/3 clearance state and restrictions;
- `execution` captures weapons, TOT, BDA and reattack;
- `provenance` records the originating standard and message IDs, but the
  canonical event is **not** a copy of APP-11/Link 16/VMF.

### Field mapping

| Canonical field | 9-line / doctrine | APP-11/ADatP-3 concept | Link 16 / VMF concept |
|---|---|---|---|
| `brief.ip` | Line 1 | CAS brief/request IP field | Target/point reference in J-series/VMF |
| `brief.heading_deg` | Line 2 | Attack/brief heading | Attack heading in tasking |
| `brief.distance_nm` | Line 3 | IP-to-target distance | Range/bearing data |
| `brief.target_elevation_ft` | Line 4 | Target elevation | Target elevation |
| `brief.target_description` | Line 5 | Target description | Target type/identity |
| `brief.target_location` | Line 6 | Target location (MGRS/latlon) | Target coordinates/track |
| `brief.mark` | Line 7 | Mark/laser code | Laser code/designation |
| `brief.friendlies` | Line 8 | Friendly location/danger close | Friendly position/ACA |
| `brief.egress_heading_deg` | Line 9 | Egress direction | Egress/attack restriction |
| `control.control_type` | Type 1/2/3 | CAS control type | Clearance/control field |
| `control.clearance` | Cleared hot / abort | Execution clearance | Command/clearance message |
| `execution.bda` | BDA | Mission report | Mission/target report |

Exact message names/field tags are **not** reproduced here; the APP-11
catalogue and Link 16/VMF interface documents are controlled and
implementation-specific.

## 4. Integrating into this project

Recommended pipeline path:

```text
STANAG 4586 (UAV transport) / APP-11 adapter / Link 16 / VMF / SIM
        ↓ decode + validate
CAS event (this schema)  ──►  ops event store (SQLite)
        ↓ enrich (mission, aircraft, pilot, unit)
rules (control type, danger-close, clearance, TOT) → aggregates → UI
```

- A UAV CAS sortie can use STANAG 4586 for CUCS↔VSM control while carrying the
  CAS content in the canonical template (or an APP-11-derived message).
- Manned CAS would not use STANAG 4586; it would use APP-11/VMF/Link 16 and
  voice procedures, depending on the system.
- Never label this schema as a NATO standard. Export adapters must be validated
  against the actual authorized interface.

## 5. Sources

- ATP-27(C) / AJP-3.3.2, *Air Interdiction and Close Air Support* (public
  summary copy): <https://studylib.es/doc/6877431/>
- APP-11 / ADatP-3 overview: <https://systematic.com/us/industries/defense/products/domains/interoperability/app11-and-adatp3/>
- STANAG 7149 (NATO Message Catalogue / APP-11) overview:
  <https://complytrain.net/standards/stanag-7149>
- STANAG 5519 (VMF) reference in a procurement document:
  <https://canadabuys.canada.ca/documents/pub/att/2019/11/18/17ba046e3d2c25b9463d57e23b70694a/ABES.PROD.PW__QD.B036.F27508.EBSU001.PDF>
- STANAG 3733 (laser PRF, **not** CAS events):
  <https://complytrain.net/standards/stanag-3733>
- 9-line/5-line CAS request example (community manual, illustrative only):
  <https://future.unitedtaskforce.net/force-manual/passages/1977/versions/v1.00>
