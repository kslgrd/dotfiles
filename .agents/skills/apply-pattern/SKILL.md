---
name: apply-pattern
description: >-
  Apply or adopt a portable cookbook recipe in the current project. Use when the user invokes
  /apply-pattern, pastes a full Pattern Markdown document, or asks to bootstrap or implement a
  cookbook recipe. Verifies requirements, integrates the functionality using the project's
  conventions and domain, and writes team- and LLM-facing documentation. Follows the existing docs
  structure, or defaults to docs/[module]/[pattern].md.
argument-hint: "<full recipe Markdown or recipe file path> [target module]"
user-invocable: true
---

# Apply Pattern

This is the inverse of extracting a pattern. Where extraction turns "how this project does X" into
a generic, anonymized recipe, application takes that recipe and grafts it into _this_ project —
wired to the real domain, following the real conventions — then leaves behind documentation the
team and future agents can rely on.

The input is the full Markdown of a cookbook recipe (a `# Pattern: <Name>` doc). The output is
working, integrated code plus one documentation file describing how the pattern works _in this
project_.

## What "done" looks like

- The pattern is wired into the current codebase using the project's own structure, naming, and
  domain vocabulary — not the recipe's neutral placeholders.
- Dependencies the recipe requires are present at versions compatible with this repo.
- A documentation file exists that teaches a dev team member _and_ an LLM how the approach works
  here, where the moving parts live, and how to use it.

## Step 0 — Read the recipe and confirm the fit

If the input is a file path, read that file. Otherwise, treat the supplied Markdown as the recipe.
Do not substitute a similarly named recipe or reconstruct omitted content from memory.

Read the entire recipe first. It must identify the pattern and provide enough requirements,
bootstrap guidance, and usage detail to implement it safely. If essential information is missing,
identify the exact gap and ask for it before editing code.

Pay attention to its **When to use it** and **When not to** sections and check them against this
project's reality. If the recipe explicitly warns against a case that matches the current
situation, say so and stop before writing code — adopting a pattern into the wrong context is worse
than not having it.

If the recipe is a poor fit but a related need is real, surface that rather than forcing the pattern
in.

## Step 1 — Learn how _this_ project is built

Before bootstrapping, understand the target so the pattern lands idiomatically instead of as a
foreign transplant.

- **Structure & conventions:** How is the code organized (layers, vertical slices, modules)? How
  are services registered, middleware wired, features turned on? Match it.
- **Naming & domain:** What real domain vocabulary replaces the recipe's placeholders (`Example.Api`,
  `document:read`)? Use the project's names, not the recipe's.
- **Existing overlap:** Is part of this pattern already present? Extend or align with what exists
  rather than introducing a parallel, competing implementation.

Determine the target module from the user's request and the codebase. If exactly one location is
clearly appropriate, use it. If multiple modules are plausible and the choice changes public APIs,
dependencies, or ownership, present the options and ask which one to use before editing.

Before implementation, form a concrete mapping from the recipe's generic building blocks to this
project's files, types, registration points, and tests. Use the mapping to keep the implementation
complete; it does not need to become a separate document.

## Step 2 — Reconcile requirements against the repo (read, never guess)

Read the manifests — don't recall versions from memory. Compare what the recipe lists against what
this project has.

| Ecosystem         | Runtime / SDK                                             | Packages (resolved versions)                                                                               |
| ----------------- | --------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------- |
| .NET              | `global.json` (SDK), `<TargetFramework>` in the `.csproj` | `<PackageReference>` in `.csproj`; `Directory.Packages.props` if central package management is on          |
| Node / TypeScript | `engines` in `package.json`, `.nvmrc`                     | `package.json` + the lockfile (`package-lock.json` / `pnpm-lock.yaml` / `yarn.lock`) for resolved versions |
| other             | the ecosystem's runtime pin                               | its manifest + lockfile                                                                                    |

- If a required package is missing, add it at a version compatible with the project's runtime and
  its existing dependencies — not necessarily the version printed in the recipe, which reflects the
  source project.
- If the project's runtime is older than the recipe assumes and the gap matters (a language feature,
  an API that doesn't exist yet), flag it and propose the smallest workable adaptation instead of
  silently downgrading behavior.
- Follow the project's dependency workflow: central package management, lockfile discipline,
  approved-package lists. Don't bypass them.

## Step 3 — Bootstrap into the codebase

Integrate the pattern incrementally — register → configure → wire → apply — the way the recipe's
**Bootstrap** section describes, but translated to this project:

- Replace every neutral placeholder with real domain names and put files where this project keeps
  their kind.
- Preserve the pattern's _shape_ — the moving parts and how they relate. That relationship is the
  point of adopting it; don't dissolve it into ad-hoc code.
- Keep the change reviewable: implement the pattern, not a surrounding refactor. Only touch what
  wiring the pattern genuinely requires.
- Add focused tests for the guarantees and failure cases promised by the recipe, following the
  project's existing test conventions. If the repo has no test infrastructure, do not introduce a
  framework solely for this pattern; perform the strongest available verification and report the
  gap.
- Build and run the relevant project checks (format, build, lint, type-check, and tests) and fix what
  you introduced before moving on. Do not report the pattern as complete if relevant checks fail;
  distinguish pre-existing failures from failures caused by this change.

## Step 4 — Document it for this project

Write documentation aimed at two readers: a dev team member joining the project, and an LLM that
will later work in this code. Both need to know what the pattern does here, where its parts live,
and how to use it.

**Where the file goes:**

- If the project already has a documentation structure, follow it. Look for an existing docs
  home — a `docs/` tree, an established architecture or development guide, or an existing module
  documentation directory — and match its layout, naming, frontmatter, links, and depth. Place the
  new doc where a reader would expect to find it, and update an existing navigation index if that
  documentation system requires one.
- If there is no established structure, default to `docs/[module name]/[pattern name].md`, where
  `[module name]` is the area of the codebase the pattern lives in and `[pattern name]` is the
  pattern slug (e.g., `docs/billing/offset-based-pagination.md`). If there is no meaningful module,
  use `docs/shared/[pattern name].md` rather than inventing one.

**What the file contains** — describe the pattern _as it exists in this project_, not the generic
recipe. Link to the real files. Suggested structure:

```markdown
# <Pattern Name>

## What it does

<The capability, in this project's terms.>

## Where it lives

<The real files/types that make up the pattern, with links. This is the map an LLM or a new
teammate needs to find the moving parts.>

## How it works

<The moving parts and how they relate, referencing the actual code.>

## How to use it

### <Concrete task a developer would do with it>

<Steps and a code example using this project's real types and domain.>

## Conventions & gotchas

<Project-specific rules for using it correctly, plus limits carried over from the recipe.>
```

Keep usage examples concrete and specific to this project — a teammate should be able to copy one
and adapt it, and an LLM should be able to follow the same path without rediscovering the design.

## Step 5 — Summarize the change

Report back:

- What was added or changed, and where.
- Any dependencies added and at what versions.
- The path to the documentation file.
- The verification performed and its result.
- Any adaptations or trade-offs made to fit the recipe to this project, and anything you flagged as
  a poor fit or a gap that needs a human decision.
