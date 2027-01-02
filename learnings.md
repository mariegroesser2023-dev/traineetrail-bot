# What works (from Instagram insights)
- 2026-12-23: "10-second challenge: hold a note" (08) got 1,293 views, 33 likes, 9 saves after ~5h. Other videos got 124-140 views.
- Challenge videos win. Make more: different notes, other 10-second challenges (rap, dance). Keep 1 challenge in every 3 videos.
- Weak: 0 comments (use the A/B/C caption), 36% skip in first seconds (stronger hook), audience is 100% non-followers (PH, IN, TR, AU, IT).

## From video-director / script-short-skill (GitHub, read Dec 25)
- One idea per video, said in one sentence. If it needs two, make two videos.
- Plan first, then build: write the idea + all lines, check they make real-life sense (a friend asking for a freestyle does not need your name), THEN render.
- Measure, don't assume: loudness -14 LUFS (now applied in build.py), hook text readable by 3 s, no dead silence, no black frames.
- Hook formulas (curiosity, contrarian, "stop doing X", result-first) are structure only: never copy their invented numbers/claims.
- Independent review before sending: someone who did not write the video checks it (the team's sense-checker).

## Reference reels the user showed (Dec 26) — inspiration only, never copy the look, text, names or songs
- "Follow the run" (singing): a dot travels along a pitch line while a person sings the run; hook = "Can you follow this run?". Idea for us: OUR OWN invented 4-note pattern, dot moves on a simple line, we show it in our stage set. No real artist names/songs.
- "Sing in tune" solfege grid (do re mi fa sol): a circle jumps note to note on the beat. Idea for us: note ladder in brand colours, one short pattern per video, to sing along.
- "Say the word on beat": rounds that get longer (remember and say the words in order, on a beat). Idea for us: 3 rounds, words from our own list, own colours/layout.
- What works in all three: ONE simple task, big text hook in the first second, something moving that tells you WHEN to act, rounds that get harder. Keep these; change layout, colours, wording and sounds.
- The rhyme board was changed (word cards left, beat dots, brand colours) so it does not look like the "Rhyme Game" reel.
- "Shoulder pop" dance reel: a rhythm-game lane (notes fall into a left lane and a right lane, long note = hold) with a stick figure doing the move. Why it works: you SEE exactly when to move, one tiny move, easy for non-dancers, steps get harder (warm up, keep up, hold, now move). Idea for us (own look, own move): one tiny move, two lanes, our brand colours, our 3D person, own beat. Do not copy their lane look, title style or wording.

## Viewer comment (Dec 27): "It goes too fast!! I need more time to fit more bars!!"
- Rap challenges (rhyme format) must give each line MORE time. Changed: 7 beats per line (was 4) and tempo 80 (was 88). Ball hops on beats 0, 2, 4, end word on beat 6. Keep at least 7 beats per line in future rap/rhyme videos; never faster than 80 BPM. Viewers' comments are the best feedback: note them here.

## Instagram numbers, Dec 27 (user screenshots, 12 followers, 6 reels, 3,040 views in 30 days)
| Reel | Views | Avg watch | Likes | Saves | New followers |
|---|---|---|---|---|---|
| Hold one note (challenge) | 2,479 | 14 s | 82 | 23 | 6 |
| Rap challenge "end every line with the word" | 2,313 | 12 s | 101 | 15 | 5 |
| Myth "rap is just talking fast" | 953 | 8 s | 59 | 10 | 2 |
| Tip "Stop practising only in the mirror" | 158 | 6 s | 3 | 1 | 0 |
| Tip "Don't cram the night before" | 160 | – | – | – | – |
| Tip "big stage" | 162 | – | – | – | – |
- Challenges got about 15x the views of tips, and brought nearly all new followers. Myths are in between. Plain tips are weak: most viewers leave within the first seconds (watch curve falls to 50% very early).
- 85–89% of views come from the Reels tab (non-followers), so Instagram is pushing the reels to new people. The hook decides everything.
- Actions: (1) every 2nd video is a challenge (changed in bot.py), (2) rewrite tips as small challenges ("Try this for 10 seconds") with the hook in the first second, (3) more memes/stories, (4) keep rap videos with more time per line (7 beats), because a viewer said it was too fast.

## Hook test (Dec 28, "scale method"): 5 hook variants of the best format (hold one note)
Same challenge, only the hook line (+note, set, look) differs. After posting, compare views / avg watch time / new followers per hook.
| Video | Hook type | Hook text | Views | Avg watch | New followers |
|---|---|---|---|---|---|
| 56_hook_question | question | Can you hold one note for 10 seconds? | | | |
| 57_hook_pov | POV | POV: your friend says you can't hold a note. | | | |
| 58_hook_dare | dare | Hold this note. Don't laugh. 10 seconds. | | | |
| 59_hook_command | direct command | Sing this note with me. Right now. | | | |
| 60_hook_name | named series | Note Hold #1: sing one note for 10 seconds. | | | |
Baseline: "10-second challenge: hold one note" = 2,479 views, 14 s avg, 6 new followers.
Trend sources read (generic only, nothing copied): meanceo Reels trends Dec 2026 (payoff in first 3 s, familiar format, text works on mute), virlo (POV and trend-reference openers do well; under 15 s videos get more views; one simple action anyone can copy; clear searchable name).

## Series rule (user, Dec 28)
Every series video (e.g. Annie's training days) must say that the character trains WITH TraineeTrail: in the hook or question, in the tag and in the caption. Annie = recurring pink-top/yellow-hair trainee; episodes = small challenges viewers do with her, end "Come back for day N+1". Progress episode only after the user tells me exactly what the app's progress view shows.

## Rap beats (user, Dec 29): 6 beats per line (7 felt too long; 4 was too fast). Default is now 6, tempo still <= 80 BPM. Rap flow practice IS in the app (user confirmed), so the line "TraineeTrail has rap flow practice on a beat" is allowed.
Annie rule (user, Dec 29): every Annie video ends by asking to FOLLOW to train with Annie again tomorrow (in the reveal line AND the caption). StoryReviewer checks it.


Annie daily rule (user, Dec 30, corrected): ONLY the Annie series gets a new episode every day (not all videos).

## Story structure for all videos (user, Dec 30): Stakes -> Big question -> False lead -> New hook
1. Stakes: what is at risk? 2. Big question: the one thing viewers wait to find out. 3. False lead: it looks like one outcome, then it turns. 4. New hook: a new reason to come back/follow.

## Annie story bible (user, Dec 30)
Annie lost a bet with her friends: she has 1 month to audition (or something bad happens, e.g. she has to do the dare/loses). Every day she does one TraineeTrail exercise. Viewers watch her improve and train WITH her (do the small challenge too). Viewers sometimes decide what she does next (comment vote). Each episode: stakes (days left), question (will she make it?), a twist/false lead, new hook = follow to train with Annie tomorrow. Still must say she trains with TraineeTrail and ask to follow.
Annie stakes (decided by Claude, user OK Dec 30): if she fails the audition, she must sing in front of her whole school. Viewers vote on what she trains next (comment A/B) in some episodes.

Annie variety rule (user, Dec 30): every Annie episode is a DIFFERENT kind of practice (day 1 hold a note, day 2 shoulders dance, then rap, rhythm, breathing, vote episode...). Never two same types in a row. If the user already posted a challenge today, the next Annie video must not be a challenge of the same type.
Annie rule (user, Dec 30): EVERY Annie video must explain in the video (hook) that she lost a bet and has 30 days to audition. Checked by StoryReviewer.
Annie story update (user, Dec 30 15:51): Annie lost a bet with her friends: she must PERFORM AT THE NEXT SCHOOL CONCERT (30 days away; day 1 said audition). Each video: say the bet + days left, say she trains with TraineeTrail, name the exercise (e.g. shoulder isolation), ask to follow.

Body-part challenges (user, Jan 1): patterns must not be a plain L,R,L,R loop; mix L, R and jumps in uneven order. Not only isolations.

Body-part challenges (user, Jan 1): moves FALL FROM ABOVE in lanes (L/R lanes, wide bar = jump/both) and land on a hit line, so viewers react instead of reading a list. Own design (not copied from other creators).

Body-part challenges speed (user, Jan 1): 108 BPM was too fast to keep up; now 84 BPM (tempo + bpm_app).

Sound effects (user, Jan 1, idea from a 'sound effects 101' video: meme / transition / suspense sounds): own synthesized effects only, used sparingly: suspense (riser, heartbeat under abc countdown, impact on reveal), transition (whoosh at a time jump), meme (sad trombone on a fail, record scratch on a caught moment). Per story: "sfx": [[scene, seconds, name]].

Annie (user, Jan 1): no plain flops. Story arc: she tries -> voice cracks -> panic -> remembers a TraineeTrail tip (e.g. if your voice cracks on stage, just keep going) -> the app is trustworthy and helps her. Content ideas: use all sources (comments, search, Reddit, trends).

## Modern story arc (user, Jan 1, from a storytelling video) - apply to EVERY new video
- Don't start at 0. Start at ~70/100: the first 2-5 s feel like being dropped into a story already running (the hook, 3 layers that agree: what you SEE, what is SAID, what the text says).
- First spike (~90/100) within 5-10 s: a contrast moment, a surprise, a "wait, what?" (for us: the move/the crack/the twist). Then release, then the next peak. No single climax in the middle: stack mini peaks, re-hook every ~8-10 s (new information, a twist, a question).
- Script skeleton: hook -> lock-in zone (2-3 short sentences right after the hook: why keep watching) -> body block 1 -> rehook -> body block 2 -> rehook -> closing + CTA. Our 15-27 s videos: one rehook around 8-10 s and one before the reveal.
- Illusion of novelty (for tips/myths): 1 new reveal ("most people do X, but...") 2 contrast with the old belief 3 urgency (timely/"today") 4 proof (only real proof, never invented stats/studies).
- Comprehension max: picture always matches the spoken words (visual alignment); hawk-eye: broad setup first, then narrow.
- Story ladder: facts -> hooks (misdirection: lean one way, snap back) -> STAKES (Annie's bet) -> arcs and loops (tension up/down, small open-and-close subplots) -> clarity -> our own signature.
- Annie countdown: from day 4 on, days left = 30 - day number (day 4 = 26 left, day 5 = 25, ...). Viewers saw Day 1 = 30, Day 2 = 28, Day 4 = 26. Checked by StoryReviewer.
- Idea: story audit: compare winners vs losers by word patterns (verbs) in hooks using Instagram numbers (ask the user to say 'analyse').

## Story mode (Jan 1): stories can have "beats" (see stories/77_annie_flop.json). Use it for every non-challenge video.
Each beat: t text, v voice (""=silent), who n/me/f/j, moves, mood, cam, friend, set (stage/studio/bedroom/street/shop/bath), opts, list, app 0-2, pill, sfx [[sec or "end", name]], stop (music off). 7-10 beats, 11-21 s, no ad at the end, last beat = a question people can answer. The picture must show what the words say: always check the stills.
Instagram, Jan 1 (real views): rap challenge 3,355; hold C 2,664; hold E 2,527; rap myth 980; Annie day 2 630; myth perfect pitch 592; Annie 3rd 526; Annie day 1 385; story quiz 267; tips 168-173; self intro 131. Hold-a-note and rap-the-word win clearly.
Annie posted so far: Day 1, Day 2, and "26 days" (Day 4). Next: 77 = day 5 (25 left), 78 = day 6 (24), 79 = day 7 (23, viewers vote). Day 8 must follow the vote.

## Opening rule (Jan 1, real retention): Annie "26 days" lost 50% after 1 s and 75% after 2 s, average watch 2 s of 26 s. Its opening: a still character and a sentence about someone the viewer does not know.
First second = something HAPPENS (sound + movement) or a direct challenge to the viewer ("Can you hold this note longer than Annie?"). The bet and the days left come right after it (second 2-5), never as the first line. First line max ~2 s.

## Type test (user, Jan 1): one video of every type, a different type each day, then look at the numbers and cut the weak ones
User posts 2 a day: Annie + 1 test video. Order: 53 funny story, 32 improvise challenge, 83 rap challenge, 67 body challenge, 46 quiz (new style), 81 hold a note, 35 learn a style, 12 problem story, 24 myth, 15 tip. Judge by average watch time and follows.
Annie: weirder, unexpected openings (screaming at the milk; loser sings as a chicken). Days 5-7 are her last chance: if the average watch time stays under about 6 s, suggest stopping the series.

Annie story canon (Jan 2, chosen by the user): lost a bet -> school concert. Day 5 (84): she sings right after Mia, the best singer in the school (red top, black hair); she can cancel until midnight; viewers vote YES/NO in the comments; her thoughts in bubbles ("think":1). Day 6 (user's pick for Jan 3): THE WRONG SEND: she sends her practice recording to the whole class instead of her best friend; "delete it or own it?". It must first answer the YES/NO vote. Liked for later: "Caught" (family in the door). Not liked much: weekly first-try rating. Chicken + label stories: dropped (drafts/).
Before rendering a new Annie story: give the user ideas, let them pick.
CLARITY RULES (user: "really short, really fast, you don't get the message"): one message per video; SHOW the cause, don't mention it; cause -> reaction -> goal; max 2 places; one thought per beat, normal speaking speed, at least 0.4 s pause after each line; no extra twists or characters that need explaining. Somebody who never saw Annie must understand it.
No silent gaps (music keeps running; 'stop' only for the long note), and the narrator SAYS that she trains with TraineeTrail and what for.

## The 4 walls (user, Jan 2, rule of thumb from a creator video)
<100 views: app can't tell who it is for -> name the viewer in line 1. <1,000: people swipe before it gets good -> best part first. <10,000: they start but don't finish -> cut everything that drags. <100,000: nobody sends it -> make one they text to a friend.
Ours: tips (~170), quiz (267), Annie (385-630) = wall 2. Hold-a-note and rap (2,500-3,400, avg 12 s watched) = wall 3: shorten the lead-in before "Go", finish right after the challenge.

## Annie now has TWO storylines (user, Jan 2) - always make one episode for each
INSTAGRAM + FACEBOOK: Day 5 = story 84 (sings right after Mia, can cancel until midnight, YES/NO vote). Day 6 = the wrong send, starts with the vote result.
YOUTUBE: Day 5 = the old one (screams at the milk in the shop; "if she fails, she sings it as a chicken"; 664 views on Jan 2). YouTube viewers do NOT know Mia, the vote or the quiet bet. Day 6 there must continue the chicken line: she only wears the costume if she fails. Costume: look {"chicken":1}. Old scripts: drafts/78, drafts/79.
