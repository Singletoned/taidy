---
title: "Fill in the GitHub About box: description, homepage, topics"
status: backlog
labels:
  - epic:public-face
  - owner:human
depends_on:
  - TASK-43
created: 2026-12-17
moved_from: TASK-DP6Z54
---

## Description

Context: Ed promotes this repository on his CV, so its GitHub page is what recruiters and hiring engineers see. It needs to look like a solid, maintained open-source project. Found in a review of github.com/singletoned on 2026-12-17. A standard public-project checklist is being written in chitty; follow it once it exists.

The repo's About box has no homepage or topics and its description does not match the README/PyPI summary ('Formatter/Linter designed to work well with AI Agents'). Set them with e.g. `gh repo edit Singletoned/taidy --description '...' --homepage https://pypi.org/project/taidy/ --add-topic python --add-topic ai-agents`. Use the same one-line summary as pyproject.toml and the README opening sentence.

## Notes

### 2026-12-17T18:44:47Z intrepid-amber-dormouse

Suggestion origin: /Users/singletoned/src/singletoned/cv

### 2026-12-17T18:45:47Z intrepid-amber-dormouse

Triage: a one-off `gh repo edit` on the public repo, so a human runs or approves it once `TASK-43` settles the summary sentence.

## History

- 2026-12-17T18:44:46Z intrepid-amber-dormouse → backlog
- 2026-12-17T18:44:47Z intrepid-amber-dormouse: changed notes
- 2026-12-17T18:45:47Z intrepid-amber-dormouse: changed labels, owner, dependencies, notes
- 2026-12-17T18:46:14Z intrepid-amber-dormouse: renumbered from TASK-DP6Z54
