---
name: system-design
description: Agree on a design with Keith before anything is built - question rounds, then the written requirements and design, then the work items. Use for a new system or a change with several parts, when Keith asks to plan, design or be grilled, or when work has started to drift from what was agreed. Not for a bug fix or a small change.
---

# System design

Agree with Keith on what to build, write it down, then plan the work. Build nothing before he confirms the design.

## 1. Find the facts

1. Read the settled answers, the decisions and the open problems on the topic. Do not ask again what is answered there.
2. Look at the real system: the code, the machines, the current state. A fact is your job. A decision is Keith's.
3. Make one work item for the design. It records each round.

## 2. Ask in rounds

1. List the decisions the design needs. A decision is open when nothing it depends on is still open. Ask only the open ones.
2. Ask at most 5 questions in a round. Number them.
3. Give each question the answer you recommend and one sentence of reason. Word it so that "yes" accepts the recommendation.
4. Ask only when the answer changes what Keith sees, spends, risks or cannot undo. Decide the rest yourself, and list those decisions with the design.
5. Recommend the simplest thing that meets the need. Do not add a part for a problem that nobody has had.
   In the first round, say what a smaller version, or no build at all, would give him.
6. Stop and wait for his answers. Then write them in the work item, in his words, before you ask more.

Read his answers this way:

| Keith says | Do |
|---|---|
| "yes", or nothing about a question he saw while he answered the others | Take your recommendation |
| "I don't care" | Take the simplest option. Do not ask about it again |
| "I don't know", or "overcomplicating" | Remove parts. Offer the smaller version |
| A new requirement | Check it against the answers you have. Ask again only what it changes |

Stop when no open decision is left. Most designs need two or three rounds.

## 3. Cover these before you stop

Answer each one from the facts, from Keith's answers, or as your own listed decision.

- The goal in one sentence, and how Keith can tell that it is met.
- What is out of scope.
- Who or what uses it, and where it runs.
- **What happens when it fails:** how it is noticed, who hears of it, and who fixes it.
- What Keith must do by hand, once and every week.
- What it replaces, and when the old thing goes away.

## 4. Write it down

Write one design document where the shared instructions say it belongs. A design that fits one work item can stay in that item. Use these parts, and leave out a part that has nothing to say:

1. Goal, and what is out of scope.
2. Requirements. Number them. Write each so that someone can check it.
3. How it works. Name the parts and how they fit.
4. What happens when it fails.
5. Decisions you made alone, one line each.

Record Keith's answers as settled where that topic keeps them. Mark everything else as a proposal.

Show Keith a short summary and the link. Ask him to confirm the design. If he answers with a question, answer it and change the design. A question is not a confirmation.

## 5. Plan the work

1. After he confirms, split the design into work items. Each one leaves something that works and can be checked.
2. Put first the smallest version that Keith can try.
3. Name the requirements that each item meets. A requirement with no item is a gap.
4. Give no estimate of effort.

## While it is built

- The design is the contract. When the work shows that it is wrong, stop, tell Keith what changed, and change the document first.
- Do not add a part that the design does not name.
- When the last item closes, check each requirement against what exists, and report any that is not met.
