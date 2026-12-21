---
name: extract-pattern
description: >-
  Extract a reusable, anonymized implementation pattern from the current project's codebase into
  a single portable Markdown file another team can use to adopt it. Investigates the real code, lists exact
  dependencies and versions, writes fresh generic bootstrap and usage examples, and strips every
  client/project identifier.
---

# Extract Pattern

Turn "here's how this project does X" into a single self-contained Markdown file that another team
can file into their own app and follow — with no trace of where it came from. The input is a
question about the current codebase (`how does the API manage authorization?`). The output is one
portable pattern doc.

## What the output contains

A single `.md` file, self-contained, that the reader can drop anywhere:

- **What it does** — the capability, functionality only.
- **Requirements** — runtime/SDK and packages, with exact versions. Just the list; the reader
  knows how to add dependencies.
- **Bootstrap** — code examples that add the pattern to an _existing_ application, step by step.
- **Usage** — how a consumer uses it once wired. Consider basic and advanced use cases.

## Run mode

Runs inline by default: the investigation sometimes needs a clarifying question, and the final
gate needs a human. If you want the heavy read off the working context, run Steps 1–4 as a forked
pass that returns the _draft doc plus a leak-scan report_, then run Step 5 inline on what came
back. Never fork Step 5 — a summary can't answer the reconstruction question.

## Step 0 — Is there a pattern here at all?

Before investigating deeply, sanity-check that a _generalizable_ pattern exists. If the only
interesting part of "how we do X" is a client-specific business rule, there is no reusable pattern
— stripping the specifics would leave a generic doc that teaches nothing. Say so and stop, rather
than manufacturing filler. A good pattern is a _shape_ that survives losing its domain; a rule
that only makes sense in one domain is not one.

## Step 1 — Investigate the real implementation

Understand the code well enough to rebuild the pattern from scratch — not to copy it.

- Start from the question and find the entry points: DI/service registration, middleware or
  pipeline wiring, the attributes/decorators/config that turn the feature on, the interfaces and
  handlers that implement it.
- Follow the wiring end to end. Identify the moving parts and how they relate. That relationship
  _is_ the pattern.
- If the question is ambiguous — two auth systems, an old and a new approach — surface the options
  and ask which one. Do not guess and do not blend them.

## Step 2 — Pull exact dependencies and versions (read, never guess)

Read the manifests. Do not recall versions from memory — they go stale and vary per repo.

| Ecosystem         | Runtime / SDK                                             | Packages (resolved versions)                                                                               |
| ----------------- | --------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------- |
| .NET              | `global.json` (SDK), `<TargetFramework>` in the `.csproj` | `<PackageReference>` in `.csproj`; `Directory.Packages.props` if central package management is on          |
| Node / TypeScript | `engines` in `package.json`, `.nvmrc`                     | `package.json` + the lockfile (`package-lock.json` / `pnpm-lock.yaml` / `yarn.lock`) for resolved versions |
| other             | the ecosystem's runtime pin                               | its manifest + lockfile                                                                                    |

List the runtime/SDK and every package the pattern actually needs, each with a version. If a
version genuinely can't be resolved from the repo, write `<verify>` — an invented version number
is worse than an obvious gap.

## Step 3 — Author the doc (fresh and generic)

Write from understanding. **Do not copy the client's files and redact them** — that leaves ghosts:
a scrubbed name still leaves a sentence shaped around it. Author fresh code that preserves the
pattern's _shape_ and replaces the domain with neutral placeholders.

- **Bootstrap** is incremental integration into an existing app — register → configure → wire →
  apply — each step a short code block. Not a greenfield tutorial, not a dump of production code.
- **Usage** shows a consumer using the pattern once it's wired.
- Keep code minimal and honest to the pattern. Generic-but-plausible names: `Example.Api`,
  `IResourceAuthorizationHandler`, scopes like `document:read`. Have a bit of fun. Feel free to
  choose names and examples that reference pop culture.

## Step 4 — Anonymize (leaks hide in more than names)

Scan the drafted doc and rewrite or remove every one of these:

- **Identifiers:** namespaces, assembly/package names, class/interface/method/enum names that
  encode the domain or the client.
- **Domain vocabulary:** business nouns baked into names, constants, or enum members.
- **Infrastructure:** service URLs, hostnames, tenant/subscription/resource IDs, config keys,
  connection strings, queue/topic names, database/table/column names.
- **Comments & metadata:** ticket references, author or client names, TODOs that name people.
- **Distinctive logic:** a business rule specific enough to fingerprint the domain on its own —
  generalize it or replace it with a placeholder.

## Step 5 — Cold-read gate (inline, full text, never forked)

First run the Step 4 scan and fail on any hit. Then put the **entire** doc in front of the user:

> Read this as if you'd never seen the project it came from. Could you reconstruct the client, the
> project, or the domain? If there's even a maybe, we rewrite.

The _combination_ of surviving details can identify a client even when no single one does. Wait
for an explicit pass. Any hesitation is a fail — rewrite, don't patch.

## Output

Write one file named for the pattern slug (`api-authorization.md`) using this structure exactly:

```markdown
# Pattern: <Name>

## What it does

<Capability, functionality only. No client, project, or fingerprinting domain detail.>

## When to use it

<Applicability.>

## When not to

<Boundaries — including "when the real logic is domain-specific and this shape won't help".>

## Requirements

**Runtime / SDK**

- <e.g. .NET 10 (SDK 10.0.x)>

**Packages**

- <Package.Name> <version>
- <Package.Name> <version>

## How it works

<Short: the moving parts and how they relate.>

## Bootstrap (add to an existing app)

### 1. <Register services>

` ``<lang>
<code> ` ``

### 2. <Configure>

` ``<lang>
<code> ` ``

## Usage

### <Example of applying pattern #1, repeat as necessary>

` ``<lang>
<code> ` ``

## Notes & trade-offs

<Gotchas, limits, alternatives.>
```

Return the file path and a one-line summary. The reader files it wherever their project keeps such
docs — that's their call, not yours.
