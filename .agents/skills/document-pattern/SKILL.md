---
name: document-pattern
description: >-
  Document an existing development or implementation pattern as it works in the current project.
  Use when the user invokes /document-pattern, asks how a recurring approach is implemented, or
  wants project-specific developer documentation for a convention, architecture pattern, workflow,
  or cross-cutting concern. Finds and updates existing documentation instead of duplicating it,
  follows the project's documentation conventions, and otherwise writes to
  docs/<module>/recipes/<pattern>.md.
argument-hint: "<pattern or question> [module or target path]"
user-invocable: true
---

# Document Pattern

Turn "how this project does X" into durable documentation for this project. The result should help
a developer or an LLM find the implementation, understand why its pieces exist, use it correctly,
and extend it without rediscovering the design.

This skill documents an implementation; it does not change application code unless the user also
asks for implementation changes.

## What done looks like

- One authoritative document describes the pattern as it exists now.
- It follows the project's established documentation layout and style.
- It links to the real implementation, registration, configuration, usage, and tests.
- Examples use the project's actual APIs and terminology.
- Existing related documentation is updated or consolidated rather than duplicated.
- The module's pattern directory has an up-to-date `README.md` index.

## Step 0 — Find existing documentation first

Before investigating code deeply, search for documentation about the pattern or capability:

- Search `docs/`, module documentation, READMEs, architecture guides, ADRs, contributor guides,
  generated documentation sources, and documentation navigation or index files.
- Search by the user's wording, likely synonyms, implementation type names, configuration keys, and
  a likely pattern slug.
- Read every strong match. Treat existing docs as a map to verify against the implementation, not
  as proof that the code still behaves that way.

Avoid creating two authorities:

- If a document already owns this pattern, update it in place.
- If several documents cover pieces of it, choose the canonical location using project conventions,
  link to supporting material, and remove or redirect duplicated guidance only when that matches the
  project's documentation style.
- If an existing document is already accurate and complete, make no cosmetic rewrite. Report that
  it already satisfies the request and identify its path.
- If documents conflict and the intended authority cannot be inferred from current code or project
  conventions, show the conflict and ask which document should own the pattern.

## Step 1 — Trace the real implementation end to end

Start from the requested capability and follow all relevant paths:

- Entry points and public usage.
- Service registration, composition roots, middleware, pipelines, decorators, or feature flags.
- Interfaces, implementations, configuration, persistence, and external integrations.
- Representative consumers, tests, and failure handling.
- Module boundaries and extension points.

The pattern is the relationship between these pieces, not a list of files. Verify statements against
the current code. Use repository history only when the rationale cannot be understood from current
code and history is available; clearly distinguish confirmed rationale from an inference.

If the request could refer to multiple active approaches and choosing one would produce materially
different documentation, present the options and ask which one to document. Do not blend them.

## Step 2 — Choose the canonical destination

Use this precedence:

1. An explicit path supplied by the user.
2. The existing authoritative document for the pattern.
3. The project's established documentation convention. Match neighboring docs for location,
   filename casing, frontmatter, heading style, links, navigation, and depth. Prefer the convention
   of the target module over an unrelated global convention.
4. If no convention exists, use `docs/<module>/recipes/<pattern>.md`, with lowercase kebab-case
   slugs. If there is no meaningful module, use `docs/shared/recipes/<pattern>.md`.

Determine the module from ownership in the codebase, not merely from the first matching file. If two
destinations are equally plausible and imply different ownership, ask before writing.

The pattern index lives at `README.md` in the directory containing the pattern document—for
example, `docs/<module>/recipes/README.md`. Follow an existing index convention when present;
otherwise create a short index headed `# <Module> patterns` with a linked, one-line description for
each pattern in that directory. Keep the full directory index accurate, not only the entry touched
by this run, and preserve any useful introductory guidance already in the README.

## Step 3 — Write for this project

Match an existing documentation template when one exists. Otherwise use this structure:

```markdown
# <Pattern name>

## What it does

<Capability and the project problem it solves.>

## When to use it

<Concrete situations where this project's developers should use the pattern.>

## When not to use it

<Boundaries and alternatives already available in the project.>

## Where it lives

<Linked map of entry points, registration, implementation, configuration, consumers, and tests.>

## How it works

<The execution or data flow and the responsibilities of each moving part.>

## How to use it

### <Common task>

<Steps and a minimal example using real project types and terminology.>

## How to extend it

<The supported extension path, including tests and registration changes.>

## Conventions and gotchas

<Invariants, ordering constraints, failure behavior, security or performance concerns, and traps.>
```

Adapt sections when the pattern does not need all of them, but preserve the practical information.

Writing rules:

- Use links to repository files instead of unlinked path inventories. Make links relative to the
  document and include anchors only when the documentation system supports stable source anchors.
- Explain why files matter and how they interact; do not narrate code line by line.
- Prefer a small, verified example over a large copied implementation. Examples must use APIs that
  exist in the current project and should compile or type-check where practical.
- Record important configuration and dependencies only when they affect using or extending the
  pattern. Read versions from manifests or lockfiles; never guess.
- State observable guarantees and failure behavior. Do not invent design rationale. Label an
  unavoidable inference as such or omit it.
- Preserve project-specific domain vocabulary. This is internal project documentation, not a
  portable cookbook recipe.
- Add or update the pattern directory's `README.md` index. Also update a documentation sidebar or
  higher-level navigation file when the project's docs require it.

## Step 4 — Verify the document

Cold-read the finished document against the implementation:

- Follow every repository link and fix broken or incorrectly relative links.
- Confirm named types, commands, configuration keys, and examples still exist.
- Check that the described flow covers registration through representative usage and failure paths.
- Check that a reader can tell where to make the next routine extension and which tests to update.
- Confirm the module's pattern index links every pattern document in the directory exactly once and
  that every description still matches its document.
- Run the repository's relevant documentation formatting, linting, link, or build checks. If no such
  check exists, perform a manual link and structure review.
- Review the docs tree again for accidental duplication.

If the implementation and existing documentation disagree, document verified current behavior and
report the discrepancy. Do not silently rewrite a deliberate architectural decision or claim stale
behavior is current.

## Step 5 — Report

Return:

- The pattern document and module index paths, and whether each was created, updated, or already
  current.
- A one-line summary of the pattern documented.
- The verification performed and its result.
- Any unresolved discrepancy, inferred rationale, or documentation ownership decision.
