# System design diagrams: how to draw them

Read by system-architect and backend-lead before drawing or changing a diagram in `docs/architecture/overview.md`
or a feature's `design.md`. Every diagram lives in the `.md` file as text, so a pull request shows a change line by
line: the container diagram as an `spectra-draw` spec that the kit renders to SVG (below), the ER and sequence diagrams
as Mermaid, which GitHub and VS Code draw. In Mermaid use only what GitHub draws: `flowchart`, `sequenceDiagram`,
`erDiagram`, `classDef`, `style`, `linkStyle`, `<br/>` in labels, emoji. Do not use icon packs (`@{ icon: ... }`, `fa:`) or
`architecture-beta`: GitHub shows them empty.

Draw what the code and configuration really do (name the files in the text next to the diagram), in the project's
own names. The examples are a court booking app: take the style from them, never the content.

## The five diagrams in overview.md

| Section | Diagram | Shows |
|---|---|---|
| Context | `flowchart LR` | the system as one box, its users and the external systems |
| Building blocks | `spectra-draw` (the drawing style below) | the containers the system really has and how they talk |
| Runtime view | `sequenceDiagram`, 2-4 | the main flows, each with the error path that matters (`alt`) |
| Deployment | `flowchart LR` | where each container runs, how a change gets to production |
| Data model | `erDiagram`, one per database | main tables, keys, relations (backend-lead) |

Context and deployment may be Mermaid `flowchart` or `spectra-draw`; `spectra-draw` gives them the same look as the
container diagram. Keep every diagram simple: few boxes and arrows, a one-sentence caption.

## Container diagram (Building blocks): the drawing style

**This is a style, not a list of components.** Draw the containers the repository really has, read from the code,
the configuration and the deployment files: a system may have no gateway, no queue and no cache, or have things
not shown here. Never add a component because the style or the example has it: a load balancer only when the
system runs several instances behind one, a gateway, queue or cache only when the repository has one. What this section fixes is how a
diagram looks, so that every project's diagrams read the same way.

The container diagram is drawn with the kit's renderer, not Mermaid: Mermaid places boxes itself and its lines
wander. You write a short spec in a ```` ```spectra-draw <name> ```` block, `python3 .claude/scripts/spectra.py draw` turns it
into `<doc>-<name>.svg` next to the document, and the document shows the picture:

````markdown
![Containers](overview-containers.svg)

<details><summary>Diagram source</summary>

```spectra-draw containers
...
```
</details>
````

Run `spectra draw` after every change to a spec. `spectra lint` warns when a picture is missing or out of date, or when an
arrow goes through a box.

### The look (fixed by the renderer)

- **Boxes** are white with rounded corners, all about the same size, on a grid. Inside each box: the name in bold,
  the technology or type in brackets under it, and a thin line icon at the bottom, all in the box's colour.
- **Colour by role:** blue for the edges of the system (people, client apps, databases, file storage, external
  systems); green for what does the work (gateway, load balancer, service, API, worker, job, search); red for what
  is temporary or a buffer (cache dashed, queue as a horizontal cylinder with envelopes).
- **Shapes:** a database is an upright cylinder, a queue a horizontal cylinder; everything else a box.
- **Lines** are straight or turn at right angles, never curved or diagonal. Arrows from one box to several share one
  line that splits (a bus). No line goes through a box.
- **Arrow colour by kind:** red for a client or user calling the system, blue for internal calls, blue dashed for
  async messages, brown for reading or writing data, green for calls to external systems. The renderer picks the
  kind from what the arrow joins; write `(kind)` only to override.
- **Labels:** every arrow says what happens and how, `"Save payment [SQL]"`; the label sits in the white space
  between rows, never on a box.
- **Boundary:** a light dashed rounded line around the system, its name and `[Software System]` in the bottom-left
  corner. Clients and external systems stay outside it.
- **Notes:** details (the modules of a monolith, indexes, the channels a worker uses) go in a purple dashed note with
  bullets beside its box, joined by a dotted line, instead of more boxes.
- **Font:** a handwriting font when the viewer has one (Patrick Hand, Segoe Print), otherwise a plain one.

### Writing the spec

```text
title: <system> - containers
<id> <kind> "Name" [technology or type] @ row,col
group <id> "System name" [Software System]: <ids inside the boundary>
note <id> "first | second | third" @ row,col -> <id>
<from> -> <to> "Verb [protocol]"
```

Kinds (each has its icon and colour): `person users mobile web gateway lb service worker job search db cache queue
files cdn payment sms mail auth analytics external`.

Placing boxes on the grid (row 1 is the top; `.5` puts a box between two columns):
- Rows follow the flow: clients, then the entry point, then the services, then what they use (data stores,
  queues), then what those feed (workers). External systems go in a column right of the boundary, on the row of the
  box that calls them.
- Put a box under the one that calls it, or beside it on the same row, so its arrow is one straight line. Spread a
  row so each box sits under the bus that feeds it; centre a single box (`2.5`) under two or three above it.
- One arrow per pair of boxes; about 12 boxes per diagram. A bigger system gets one overview diagram with each
  area as one box, and one diagram per area.
- When the renderer reports an arrow through a box, move one of the two boxes; do not add a detour.

### Example

Only to show the style, on a small system: a court booking app with one API (a modular monolith). Draw the system
the repository really has. Rendered: `guide/visualize/assets/example-containers.svg` in the kit.

```text
title: Court booking - containers
mobile  mobile   "Mobile app"    [React Native]      @ 1,2
web     web      "Web app"       [React SPA]         @ 1,3
api     service  "API"           [ASP.NET Core]      @ 2,2.5
cache   cache    "Slot cache"    [Redis]             @ 3,1.5
db      db       "Database"      [SQL Server]        @ 3,2.5
job     job      "Release job"   [Hangfire]          @ 3,3.5
pay     payment  "VNPay"         [payment provider]  @ 2,4.6
group system "Court booking" [Software System]: api cache db job
note mods "courts | bookings | payments" @ 2,1.2 -> api
mobile -> api "Book court [REST]"
web -> api "Book court [REST]"
api -> cache "Free slots [Redis]"
api -> db "Read, write [SQL]"
job -> db "Cancel unpaid [SQL]"
api -> pay "Charge [HTTPS]"
```

Clients on top with one red line into the API, its modules in a note; the data it uses on the row below, the job
beside the database; the payment provider outside the boundary on the API's row. There is no load balancer, gateway
or queue because this system has none: one API instance needs no load balancer, and a reverse proxy in front of it
is drawn only if the repository configures one.

## Sequence diagrams (Runtime view, design.md)

- Participants in the order the call travels, left to right: `actor` for people, `participant` for containers,
  with short aliases (`participant A as API`).
- `->>` for calls, `-->>` for responses; the label is the endpoint or the message and, on responses, the status
  and the error code: `A-->>W: 409 Booking.Create.SlotTaken`.
- `alt` / `else` / `end` for the error path that matters; `Note over` for a rule the code enforces.

## ER diagrams (Data model, design.md)

- Owner: backend-lead. Table names as in the database; columns as `type name PK|FK|UK "comment"`, the comment for
  allowed values or a rule (`"Pending | Paid | Cancelled"`, `"one booking per slot"`).
- Relations with cardinality and a verb: `COURT ||--o{ TIME_SLOT : "has"`.
- overview.md: the main tables and the columns that matter, not every column. design.md: the new and changed tables
  (mark new columns `"new"`) and the tables they link to.
