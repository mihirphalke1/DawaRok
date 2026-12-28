# Video script, under 3 minutes

`submission/dawa-rok.mp4` is this script already recorded from the real app, with captions and no sound. Play it and read the words below over it, or record your own screen with the same steps.

**Before recording your own:** open the public demo, press **Start again**, make the window about 1280 wide, and close other tabs. Everything on screen is synthetic. Say that Patram's saved reply is being replayed. Do not say it is live.

| Time | On screen | Say |
|---|---|---|
| 0:00 | Title | This is Dawa Rok, a medicine stock register that fills itself from paper bills, and finds failed medicines after they have reached the ward. |
| 0:05 | The problem | Every month, India's drug regulator lists batches that failed testing. The last three months added about 960. A small hospital store has its batch numbers only on paper, so nobody can check them all. |
| 0:16 | Bills, then **Sample 4** | A purchase bill comes in. You photograph it, and Patram 1.5 reads every row. Here we replay its real saved reply to a poor photo. |
| 0:25 | Row 1, expiry. Press **Use 08/2028** | Patram read 2026. Shown the row enlarged, it read 2028. The strip of paper settles it. |
| 0:33 | Row 2, batch. Press **Use I00J772** | In a batch number, one character matters. |
| 0:39 | Row 5, amount. Type **926.73**, **Save change**, then **It is printed like this** | Here both reads agree, and both are wrong. But 25 times 39.02 is not 2,177. Plain arithmetic catches it. The five percent left over is a real discount, so I confirm it. |
| 0:58 | Total. Click row 4 in the table, type **2177.82**, **Save changes**, then **It is printed like this** | The rows still do not add up to the printed total. So one more amount is wrong, and I fix it from the paper. |
| 1:12 | **Save 6 rows to stock** | One batch on this bill is on the government's failed list. It goes on hold and cannot be issued. |
| 1:20 | Recall. Press **Load the newest CDSCO list** | Now the part paper cannot do. This store last checked in August. A newer list is out, so everything ever received is checked again. Four batches, bought and issued in good faith, have since failed. |
| 1:35 | Open **NON09** | This injection is already in three wards. The app shows who has it, how many packs, and which bill it came on. |
| 1:44 | The hold notice | One press opens a notice in WhatsApp. The person sends it, never the app. |
| 1:50 | Expiry | And what must go back becomes a return note for each distributor. |
| 1:56 | How it works | Patram does all the reading. Python makes every decision. We never ask the model how sure it is. Doubt comes from evidence, and a person settles it beside the paper. |
| 2:08 | Results | On 36 unseen bills, Patram alone let 11.4 percent of values through wrong and missed 11 of 50 failed batches. With the app, that was 3.6 percent and 5. No good batch was stopped. |
| 2:23 | Second test | The test found two faults. We fixed them, and tested again on 36 new bills. Patram alone missed 9 of 49 failed batches. With the app, 1. One of the two fixes was never needed, so it is still unproven. |
| 2:33 | Self-hosted | It runs on one small GPU: 57 seconds a page, about five and a half dollars per thousand pages. |
| 2:43 | Limits | The bills are synthetic, and no store has used it yet. Every reply behind these results is in the repository, and every mistake is listed. |
