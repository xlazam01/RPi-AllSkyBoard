# Circuit Source and KiCad Layout Ownership

**Superseded 2026-11-10:** routing was done by hand from review 066 on, and the generator no longer matched the board. The native KiCad project in `hw/` is now the only source; the Python generator and review snapshots were removed (still in git history).

Accepted by the user on 2026-10-02. To support agent/script-driven design with readable KiCad review and minimal manual editing, maintain components and connectivity in a readable circuit definition, generate native schematic review artifacts, and preserve the native KiCad PCB as the authoritative detailed physical layout once routing begins. This separates electrical authority from physical-layout authority so circuit revisions cannot silently redefine connectivity in the board or destroy reviewed routing through whole-board regeneration.

## Consequences

- SKiDL is the initial Python circuit-source candidate, not a qualified dependency; it and the separately selected PCB automation method require a representative trial before adoption.
- Schematic presentation and initial PCB geometry/placement inputs remain separate from electrical connectivity. Stable identities and reviewed placement must survive revisions; detailed routed-board updates are incremental.
- Native KiCad review files and exact required libraries are repository-local. Manual edits are a last resort and must be reconciled with maintained inputs before synchronization or regeneration.
- Maintaining two ownership boundaries requires explicit source/schematic/PCB consistency checks. Native files alone and a fully disposable regenerated PCB were rejected because they undermine the approved source-driven workflow or preservation of reviewed routing, respectively.
- This decision approves workflow ownership, not controller PCB layout, fabrication, or volume production. See the design and review contract for qualification, artifacts, and approval gates.