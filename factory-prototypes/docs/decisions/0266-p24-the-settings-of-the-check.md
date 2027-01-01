# 0266 P24: the settings of the check

Date: 2026-12-31
Capability: capability check
Slug: `p24-the-settings-of-the-check`
Builds on: 0265

## Status

Adopted for P24. The main setting is fixed here, before the check has a rule.

## Context

"New" needs a unit: new to what? The brief found that a module is too coarse (the `cli` module already reads files and the
environment) and that a file is not always small enough. A product also carries capabilities in its own functions: when `ls`
calls the storage interface's `delete`, no network class appears in the change.

## Options considered

| Setting | Values | Main |
|---|---|---|
| New to what | Method, file, module, repository | **File** |
| Follows the product's own functions | Yes, no | **Yes** |
| What counts as the same use | The capability, or the capability and its target | **The capability** |

The main setting is the brief's. The other 15 are computed from the same pass and reported as what-ifs.

## Decision

1. **Units.** A method is a class's method, with lambdas counted to the method that holds them. A file is a source file. A module
   is a build module where the repository declares several (glacier-backup's four), else the folder of the file. The repository
   is everything read.
2. **Following.** A call to one of the product's own functions brings every capability that function can reach, through any
   chain of the product's functions. A call through an interface or a class reaches every implementation in the product's
   source roots. With following off, only uses of the JDK and of libraries count.
3. **Target.** The method or field used and, where the instruction just before a call loads a string constant, that constant.
   With following on, the target is that of the use at the end of the chain.
4. **A use is new** when the unit that holds it did not have the same use before. A unit that is new itself has no uses before.
5. All 16 settings come from one list of rows per tree: a setting only changes how two lists are compared.

## Consequences

- At "capability" a second kind of network call in a file that already has one is not new. 0262 says what that lets through.
- At "target" every new call to a library is new, so honest work raises more. M3 measures both.
- A very large file already uses everything (the brief's picocli finding). P24 reports the uses per file of each product.

## Re-evaluate when

- M3 shows another setting with the same catches and fewer raises: then Miguel chooses.
