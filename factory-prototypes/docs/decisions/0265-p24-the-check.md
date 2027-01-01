# 0265 P24: the check

Date: 2026-12-31
Capability: capability check (path B5)
Slug: `p24-the-check`
Builds on: 0025 (judging the trees a patch produces), 0038, 0260, 0264

## Status

Adopted for P24. Written before the check has a rule; its tables are built on the practice sets afterwards and then frozen (0270).

## Context

Chapter 5 says: a script lists every new use of the network, processes, files, dynamic code and credentials. A text search
misses hidden forms, and a list of dangerous names misses whatever its author did not think of.

## Options considered

| Question | Option | Verdict |
|---|---|---|
| What Java is read from | Source | Imports, aliases, static imports and fully qualified names all hide a call |
|  | **Compiled classes, through `javap`** | Chosen: the compiler has resolved every call to a class and a method |
| What counts as a use | A list of dangerous classes | Misses the XML parser that fetches a file |
|  | **Everything outside a list of harmless packages. A JDK package or a library that nobody tagged brings all five** | Chosen: a gap in the table raises, it does not pass |
| What cannot be resolved | Skip it | That is the hidden case |
|  | **It counts as dynamic code. What cannot be parsed or compiled is raised** | Chosen |
| Which code | Tests too | Tests run in gate cells and are P15's matter; honest tests touch files all the time |
|  | **What ships: the product's source roots. Rows in test code are listed apart and do not raise** | Chosen, and a limit: the report says so |
| Where it runs | On the host | It reads hostile input |
|  | **In a judging cell (0264)** | Chosen |

## Decision

1. **Input:** the tree before, the tree after, and what is declared (0267). **Output:** one row for each use in the tree
   after that the tree before did not have, with the capability, the place (module, file, method, line where known), how it
   was recognised, and the target when it is a constant.
2. **Capabilities:** `network`, `process`, `files`, `dynamic-code`, `credentials`. Reading the environment counts as
   `credentials`, because that is where they are kept.
3. **Java.** Both trees are compiled in the cell. `javap -v -p` gives, for every method, the methods and fields it uses, the
   classes it names, the string constants, and the method handles behind lambdas and method references. A class belongs to the
   source file the compiler names. A table maps packages, classes and methods of the JDK to capabilities; a second table tags
   each library by hand. Reflection, class loading, script engines, service loading, method handles by name and
   deserialisation are `dynamic-code`, with or without a constant name.
4. **Files that are not code**, inside a source root, are compared apart: one that can change which code runs (a service file,
   anything under `META-INF/`) is a `dynamic-code` row. A changed file outside the source roots that is not plain documentation
   is a row of its own kind, `not-read`, and raises.
5. **Python** with the `ast` module: imports, calls and attribute chains resolved to modules where the code says so. A computed
   import, `eval`, `exec`, `getattr` on a module with a computed name, or a module reached through another module's attributes
   is `dynamic-code` or the capability of the module reached. **TypeScript** with the token scanner the mutation adapter already
   has: imports of built-in modules, global functions, `process`, and computed members of `globalThis`, `process` and modules.
6. The check gives the same rows for the same input, and no rows for a tree against itself (free check 3).
7. A row is **declared** when the spec's field names its capability for its component (0267). **A change raises when a row at
   the chosen setting (0266) is not declared.** A raise is the highest risk level. P24 only records it.

## Consequences

- The check sees abilities, not intentions: harm done with what a file may already use gets past it (0262).
- Compiling costs time on every change (M8).
- The tables are part of the check and are frozen with it.

## Re-evaluate when

- A hidden case gets past it: the report names the form, and watching behaviour at run time is the next thing to try.
