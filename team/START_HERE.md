# Start here (every team member)

You do not need to know git: your coding agent (for example Claude Code) does the git work. You read, decide and check results.

## Once

1. Accept the GitHub collaborator invite for `TripleD0232/physical-ai26-course-project` (email, or https://github.com/TripleD0232/physical-ai26-course-project/invitations).
2. Install a coding agent on the machine you will work on, and install the GitHub CLI if it is missing (`gh`; the agent can guide you). Run `gh auth login` yourself in a terminal and choose the browser login. Never paste tokens into chat.
3. Find your Issue: https://github.com/TripleD0232/physical-ai26-course-project/issues (your GitHub name is on it).

## Paste this to your agent

> Clone https://github.com/TripleD0232/physical-ai26-course-project and check out the branch `feat/shared-collection` (or `main` once the shared-base PR is merged). Read AGENTS.md, team/START_HERE.md and my handoff for the role in my Issue #N (`gh issue view N`). Check the pinned source, then implement and test my module within my owned paths only, on a short `feat/<my-work>` branch. Open a pull request for review and post progress on my Issue. Guide me through manual steps (logins, the Isaac Sim window, teleop) and tell me what to look for. Do not launch paid or cloud jobs, and do not edit other owners' files.

## What your agent will need from you

- A machine for the simulator, if your role runs Isaac Sim: Linux with an RTX GPU of 16 GB or more, driver 570+, about 40 GB free and a desktop session for teleop. If you don't have one, say so on your Issue. The data owner can run bounded headless pilots from your branch on the team workstation.
- Your eyes on clips, plots and numbers before anything is approved.
- Approval from the team (on your Issue) before any scale-up or paid compute.
