# The team (one job each)
- fact-checker: blocks invented claims/stats/wrong app name (runs before rendering)
- director: makes sure set/camera differ from the previous video
- quality-checker: checks the finished mp4 (length, sound, silent gaps, black screen); fail = not sent
- analyst: weekly team/report.md
- scriptwriter: writes new stories if secret ANTHROPIC_API_KEY exists (optional, costs money)
- dispatcher: bot.py (1 video at each slot)
Reuse for other projects: copy team/core.py, write your own Agent classes, run Team([...]).run(item).
- trend-scout, feedback-reader (stats.csv), hook-tester, viewer-tester, caption-writer, comment-helper (team/comments.txt), series-planner: weekly via team.yml.
  Without an API key they leave briefs in team/inbox/ that Claude does when you say "do the inbox".
