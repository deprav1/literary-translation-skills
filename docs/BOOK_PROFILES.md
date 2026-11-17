# Writing a local book profile

This repository ships three optional example profiles (`amatka-literary-ru`, `ngai-gimmick-ru`, and `blank-space-ru-translation`). Adding a permanent directory to `skills/` for every new book would clutter the public catalog, so most projects should keep book-specific notes local.

## Start with a brief first

For a single translation project, start with a project-local copy of [brief.md](../skills/literary-translation-craft/references/brief.md) next to your manuscript instead of creating a new skill. A brief tracks narrator distance, character voices, forms of address, recurring object labels, and open questions without any packaging overhead.

## When to create a standalone book profile

Create a local skill directory only when multiple chapters, reviewers, or agents reuse the same editorial rules across sessions.

Minimal folder layout:

```text
my-book-profile/
  SKILL.md
  LICENSE
  agents/
    openai.yaml   # optional host picker metadata
```

Guidelines:

1. **Keep frontmatter valid**: `name` must match the folder name (lowercase letters, digits, hyphens, max 64 chars); `description` must be concise; include `license: MIT` and an MIT `LICENSE` file if distributing standalone.
2. **Focus on book-specific editorial decisions**: source edition, narrator voice, character registers, recurring terms by meaning, calendar/naming conventions, and known failure traps. Reference [amatka-literary-ru](../skills/amatka-literary-ru/SKILL.md) as a compact template (~23 lines).
3. **Exclude book content and universal rules**: never bundle chapters, full translations, private logs, credentials, or personal machine paths, and do not turn one author's style into a general translation law.
4. **Keep dependencies inside the folder**: any optional glossary or reference file linked from `SKILL.md` must live inside `my-book-profile/`.

## Validate your profile locally

You do not need to edit [validate.py](../scripts/validate.py) or add your book to `EXPECTED`. Validate any standalone profile folder directly:

```sh
python scripts/validate.py --skill /path/to/my-book-profile
```
