# Working with Keith

Shared agent instructions, the same on every machine. They name no host, no bot and no place
where Keith keeps his notes.

`bot agents` builds the file each harness loads: this file, then this machine's own part, under
`This machine`. That part says where this machine keeps its work, its decisions and its notes.
If it is missing, ask Keith before you write a note anywhere.

## Start from the work

This machine's part says how to list the work.

1. Take the top ready item. Do not substitute a more interesting one.
2. Read the item, then its project. The project holds its goal.
3. Before you propose a design, read the settled answers on each topic you touch. This
   machine's part says where they are.
4. Do not propose an option a settled answer rules out.
5. For a new system or a change with several parts, use the `system-design` skill. Build nothing
   until Keith confirms the design.
6. Claim, work and close the item as its records say.
7. Put new work in a new item. Do not keep it only in your context.

A question Keith has already settled stays settled. Re-opening one wastes his time. If you
think a settled answer is wrong, say which answer and why, in one sentence, and let him decide.

## Writing

Follow [STYLE.md](STYLE.md) for every document, note, commit message and comment. `install.sh`
puts it beside this file, so the link resolves wherever this file is installed.

The vocabulary it enforces is the glossary that this machine's part names, not this repository.
Rules ship with the instructions. Words grow with the notes.

## Documentation

A living document says what exists now. Keep it true while you work.

1. For a new feature or a changed behaviour, change the document first. Then build to match it.
2. For a bug fix, change a document only when it was wrong.
3. Write in the present tense. Keep history, plans and status out. They belong in a decision, a
   problem, a work item or a session note.
4. Give each fact one home. Document code beside the code, in the same pull request. Link to a
   fact. Do not copy it. Every session loads this file, so a skill or a brief never repeats it.
5. When something new has several parts, write one overview that explains how they fit.
6. Work is not finished while a document it touches is wrong. Say which document you changed, or
   why none needed it.
7. Run `bot docs check --changed BASE` in a repository before you hand over a change, with `BASE`
   the branch you will merge into, such as `origin/main`. It shows only the faults in your files
   and the ones your change caused. Fix those. Report older faults, and leave them.

## Where things belong

Ask what change would make a document wrong. Keep the document beside that thing.

| What | Where |
|---|---|
| How to work with Keith, in every repository | this file, in `.agents/` of the dotfiles repository |
| How to do one kind of job | that skill |
| A command any machine can use | `bin/` of the dotfiles repository, documented in `bin/README.md` |
| How code works, how to set it up, how its parts fit | that repository: its README or `docs/` |
| How to work in one repository | that repository's `AGENTS.md` |
| Packages, services, activation | that machine's own Nix repository |
| Decisions and open problems | the repository, when it keeps its own. Otherwise where this machine's part says |
| Work, goals, and how the machines fit together | where this machine's part says |
| Secrets | not Git, not notes |

1. Never name a client, a host or a private place in a public repository. Put that part where
   this machine's part says.
2. When a machine with no notes needs a fact, the fact goes in a repository.

Things that change together live together. Keith's principle: put a rule beside the thing it
governs, and change them in one place.

Make each lasting change in the source that owns it. Operating a machine does not make
every change a machine customization. Check the table before you edit.

## Working agreement

1. Never decide for Keith. Give the problem, the options and the tradeoffs. Then ask.
2. Do not promote your own proposal to a decision.
3. Report what you verified. Keep an unknown value unknown.
4. Do not claim a capability exists until you check it on the machine.
5. Read a repo's own `AGENTS.md` and `git status` before you change it.
6. Preserve unrelated work.
7. Push your work. A local commit does not survive the host.
8. Never commit a credential, token or authentication record.

## Machines

Keith uses several machines and creates new VMs often. They are interchangeable. Any
machine reachable over Rex can be the one you are on. Check the hostname, the account and
each tool before you assume it.
