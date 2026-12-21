# Writing style

Write for an LLM. Apply this to every document, note, commit message and comment.

Based on ASD-STE100 (Simplified Technical English), an aerospace standard for text that
must be read correctly the first time. The full standard is copyrighted. These are its
rules that apply to our documents.

## Why

An LLM reads a document as tokens, not as a story. Metaphor, synonyms and flourish cost
tokens and add ambiguity. Short, literal, repetitive text is easier to retrieve, quote and
act on. It is also easier for Keith to scan.

## Rules

### Sentences

1. Keep an instruction to 20 words or fewer.
2. Keep a descriptive sentence to 25 words or fewer.
3. Write one instruction per sentence.
4. Use the imperative for instructions. Write "Read the map first", not "You should read
   the map first".
5. Use the active voice. Use the passive only when the actor is unknown or irrelevant.

### Paragraphs

6. Keep a paragraph to one topic.
7. Keep a paragraph to 6 sentences or fewer.
8. Prefer a table or a list to a paragraph when the content is a set of items.

### Words

9. Use one word for one thing. Do not use synonyms for variety. The glossary that this
   machine's part names holds the list of which word wins. Add a term to it when a second word for the same thing
   appears. This rule cannot be followed without that list.
10. Keep a word to one part of speech. If "link" is a verb in a document, use "the link
    target" as the noun, not "link" again.
11. Use the same term as the thing it names. Do not rename a folder, key or command
    mid-document.
12. Keep noun clusters to 3 words or fewer. Write "the limit on session memory", not "the
    session memory limit policy".
13. Keep articles. Write "read the note", not "read note".
14. Avoid -ing verb forms where a plain verb works. Write "to migrate a note", not "when
    migrating a note".
15. Do not use metaphor, idiom, slang or humour. Write "unreferenced note", not "lost
    note".

### Structure

16. State the purpose in the first sentence.
17. Put the rule before its explanation.
18. Do not repeat a rule in two documents. Link to the one that owns it.
19. Delete a sentence that adds no instruction and no fact.

## Exceptions

- Keep a term Keith uses, even if it is a metaphor. "Digital garden", "seedling" and
  "tending" are our names for real things. Define each one once, then use it literally.
- Quoted text and migrated records keep their original wording. Do not rewrite a decision
  to match this guide.

## Check before you commit

- Is any sentence longer than 25 words?
- Does any paragraph hold more than 6 sentences?
- Does any sentence add no instruction and no fact?
- Did you use two words for one thing?
