# airoresq-ai-disaster-management
Intelligent Aerial Vision for Disaster Detection and Rescue Support.

## Daily GitHub Workflow for Team Members

In this repository, **`main`** is our shared team branch, and each member works on their own personal branch (for example: `debajyoti`, `arijit`, `Radhyashyam`, or your assigned personal branch). Follow these steps every day to keep your work safe and in sync with the team.

### 1. Before Starting Work

1. **Open the project in Antigravity.**
2. **Open the terminal** inside Antigravity.
3. **Check your current branch** to see which branch you are on:
   ```bash
   git branch --show-current
   ```
4. **Make sure you are on your own branch** (not `main` or a teammate's branch). If you need to switch to your branch, run:
   ```bash
   git checkout <your-branch-name>
   ```
   *(Replace `<your-branch-name>` with your branch, such as `debajyoti`, `arijit`, or `Radhyashyam`.)*
5. **Check for any pending or unsaved changes** in your workspace:
   ```bash
   git status
   ```
   If you see uncommitted changes from earlier, commit or review them before pulling updates.
6. **Fetch the latest updates from GitHub** (this downloads updates safely without changing your files):
   ```bash
   git fetch origin
   ```
7. **Safely synchronize your branch with `main`** (our shared branch where everyone's Pull Requests are merged):
   ```bash
   git merge origin/main
   ```
   This brings your teammates' latest approved changes into your personal branch without rewriting history.

---

### 2. After Completing Work

1. **Check which files you modified or added:**
   ```bash
   git status
   ```
2. **Stage all your changes** so they are ready to be saved:
   ```bash
   git add .
   ```
3. **Commit your changes** with a short, clear message describing what you did:
   ```bash
   git commit -m "Describe your changes here"
   ```
4. **Push your branch to GitHub:**
   ```bash
   git push origin <your-branch-name>
   ```
5. **Create a Pull Request (PR) on GitHub** when your work is ready for review:
   - Go to the repository on GitHub.
   - Click **Compare & pull request**.
   - Set **base** to `main` and **compare** to `<your-branch-name>`.
   - Add a brief description and submit the PR for teammates to review and merge.

---