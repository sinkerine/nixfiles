# Dependency model: interfaces, not features

Dependencies point at interfaces with a readiness level, never at whole features. A stage waits only
on its own edges, so a slow producer blocks the smallest possible part of a consumer.

- **Interface** `IF-<name>`: an API, schema/migration version, event, file format, CLI or shared
  wiring point, defined in `contracts/` with exactly one producing feature.
- **Levels** (monotonic): `contract` (interface text frozen at a recorded revision) →
  `candidate` (producer code reviewed, with its gates passed, on its branch) → `integrated` (on the
  integration branch).
- **Default needs**: design and execution need `contract`; integration needs `integrated`. A
  consumer builds against the frozen contract with consumer-owned fakes and runs the producer's
  contract tests once integrated. Requiring `candidate` or `integrated` earlier needs a recorded
  reason (e.g. behavior too subtle to fake).
- **Executable contracts**: a contract is the text in `contracts/IF-<name>.md` plus its code
  artifacts: shared types, interface or schema definitions (Go interface/types package, OpenAPI,
  protobuf, SQL migration header) and the producer-owned contract test suite. Both sides compile
  against the same artifact files; nobody re-types the interface. Only the producer may change
  them, and only through a new revision.
- **Contracts come from `/speckit.plan`**: every interface starts at level `contract`, revision
  r1 = the commit holding the READY contract baseline. No feature waits on another feature's
  design. An interface discovered later is a contract change.
- **Hotspots**: shared schema versions, migrations, global registries and shared wiring get one
  owner. When two features need to edit the same hotspot, extract it into a small seam feature
  that lands first, or assign it to the producer and give consumers an `IF-` edge.
- **Cycles** mean a missing interface: extract it into its own contract or seam feature.
- **Change**: a contract change bumps its revision. Only consumers of that interface pause the
  affected work and revalidate; nothing else stops.
