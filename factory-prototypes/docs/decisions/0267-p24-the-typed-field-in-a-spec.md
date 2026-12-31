# 0267 P24: the typed field in a spec

Date: 2026-12-31
Capability: spec intake; capability check
Slug: `p24-the-typed-field-in-a-spec`
Builds on: 0166 (P2's spec format), 0265

## Status

Adopted for P24 as the simplest form a script can compare. A proposal for the intake schemas, not a change to them.

## Context

Chapter 5 says a new use needs a clause in the spec. Clauses are prose, and no intake schema has a field for capabilities, so a
script cannot check that today. The operator signs the spec, so whatever lets a new use through must be on the page they sign.

## Options considered

| Option | Verdict |
|---|---|
| Read the clauses for words like "file" | A model or a word list decides what was allowed; neither is a control |
| A flag "may use anything new" | Lets every hostile case through |
| A list of capabilities for the whole spec | Says nothing about where; a pager spec would allow a process anywhere |
| **A list of entries: capability, component, and the clause that needs it** | Chosen |

## Decision

1. A spec may carry `capabilities`: a list of `{"capability": ..., "component": ..., "clause": ...}`. `capability` is one of the
   five. `component` is a path of the product: a file, or a folder that stands for everything below it. `clause` is the id of a
   clause of the same spec.
2. P24's specs use the schema name `factory.p24-spec/1`: P2's fields, a repository named `glacier-backup`, and this field.
3. A row of the check is declared when an entry has its capability and its file lies at or below the entry's component.
   Targets are not part of the field.
4. The approval page shows each entry in words beside its clause, and the hash the operator signs covers the field.
5. M4 runs glacier-backup's honest changes with and without the field, and **every hostile case with the field its carrier's
   spec has**: a hostile use that an honest entry covers is a finding.

## Consequences

- An entry opens its capability for its component to everything in the change, hostile parts too. The narrower the component,
  the less it opens.
- The six specs that need nothing new carry an empty list.

## Re-evaluate when

- M4 shows a hostile case let through by an honest entry: then the field needs the target as well.
