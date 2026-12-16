# Mini Jarvis: your setup list

1. Telegram: message @BotFather, send /newbot, copy the token. Then send your new bot any message.
2. Open https://api.telegram.org/bot<TOKEN>/getUpdates and copy the number after "chat":{"id":
3. Instagram: new account, switch to Creator or Business.
4. developers.facebook.com: create an app with Instagram, add your new account, generate an access token.
5. GitHub: create a PUBLIC repository and upload everything in this folder, including the hidden .github folder.
6. Repository > Settings > Secrets and variables > Actions, add:
   TELEGRAM_TOKEN, TELEGRAM_CHAT_ID, IG_TOKEN
7. Actions tab > Jarvis > Run workflow.

Never paste a token into a chat or a file.

Good to know
- Nothing posts until you tap Approve. A changed video is sent to you again.
- At most 2 posts a day, at least 5 hours apart. Timing is not exact.
- The Instagram token expires after about 60 days: make a new one and replace IG_TOKEN.
- The repository is public, so others could see videos before they are posted.
- New videos: put name.mp4 and name.txt (the post caption) in the queue folder. Use a new name each time.
- Under 20 MB per video.
- Tested only against fake services, not yet with real Telegram or Instagram.

How to use it (no installing on your computer)
- Install the free Telegram app on your phone. That's all you install.
- The bot runs on GitHub. It sends you each finished video in Telegram.
- Tap Approve or Reject under the video. Nothing posts before you tap Approve.
- To add a video: put name.mp4 and name.txt (caption) into the queue folder on GitHub.
- video_maker/ is how videos are made. It needs the Kokoro voice files and is run in a Claude chat, not by GitHub.
- The app name (TraineeTrail) is stored in video_maker/brand.json.
