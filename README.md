# The Daily Synthesis — Automated Comparative Newspaper

An automated daily web newspaper powered by **Python**, **GitHub Actions**, **Gemini 4 Hydrogen**, and **GitHub Pages**.

## Quick Setup
1. Push all files in this folder to a new GitHub repository (`main` branch).
2. Get a free API key from [Google AI Studio](https://aistudio.google.com/).
3. In your GitHub repo, go to **Settings → Secrets and variables → Actions → New repository secret** and add:
   - Name: `GEMINI_API_KEY`
   - Value: *Your Google AI Studio API key*
4. Go to **Settings → Pages**, choose **Deploy from a branch**, select `main` / `/ (root)`, and click **Save**.
5. Go to **Actions → Daily Newspaper Update → Run workflow** to generate today's edition immediately.
