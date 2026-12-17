# Record the real app: a 6–8 minute route

This is a recording script, not a prerecorded video. The supplied course pages require at least
3 minutes, preferably 5–10, audible narration, a clear tool/audience explanation and a concrete
agentic workflow with correctness verification. Software footage must show the actual running app.

## Prepare once

Follow README installation, then run `prepare`, `analyze --demo`, and `monte-carlo --product 85123A`.
Open the default workspace in Streamlit, choose **85123A** and **2011-12-05**, and visit each view once.
Saved compatible results reopen without refits. The Monte Carlo panel can restore its completed
experiment. Keep this actual Codex conversation ready for the agentic-workflow segment.

Record and listen to a 30-second microphone test. Use a readable browser size and zoom.
For an upload rehearsal, open a **separate workspace** such as `workspaces/upload-demo` so that you do
not replace your real-data recording workspace. `examples/upload_raw.csv` is explicitly synthetic:
it contains negative quantities, a cancellation and a zero-price row for trying the Yes/No branches.

## Suggested narration and actions

| Time | Actual screen/action | Explain |
|---|---|---|
| 0:00–0:45 | Overview | Retail analysts need a next-week forecast and cost-aware stock decision. UK data/defaults are the development focus; each uploaded dataset is fitted separately. |
| 0:45–1:30 | Expand intake, show Yes/No and cleaning options, then collapse | Optional cleaning changes the supplied source. Mandatory target validation still prevents returns from becoming negative demand. The built-in file is the requested cleaned CSV. |
| 1:30–2:15 | Forecast | Show the cutoff, seven daily points and weekly uncertainty. This historical last week remains unscored because its outcome is incomplete in the file. |
| 2:15–3:15 | Model comparison and SARIMA diagnostics | Eight candidates compete on validation MAE; test outcomes do not select the winner. L-BFGS passed the initial-training SARIMA checks. Optimizer selection and forecasting-model selection are different. |
| 3:15–4:15 | Inventory lab, change costs and apply | Exact quantile optimization responds without refitting forecasts. Historical policy differences can be negative and remain visible. These are simulated costs, not verified savings. |
| 4:15–4:45 | Completed Monte Carlo panel | Paired seeded draws estimate quantities also known exactly. Explain numerical SE and exact-model regret. More draws do not fix a bad forecasting model. |
| 4:45–6:15 | Actual Codex chat and test evidence | Show requirements → implementation → testing. A real UI failure was an invalid Streamlit notification icon; AppTest caught it and the code was fixed. Show the numerical/leakage checks and actual outputs. |
| 6:15–7:00 | Recording guide / limitations | The cleaned file has one year, so the compact 13-week blocks are exploratory. Sales proxy demand, tails are coarse, and there is no inventory-availability information. |

## Keep actual findings visible

The three initial-history-ranked products are `85123A`, `85099B`, and `22693`.
Seasonal naive won validation for `85123A`; test MAE was about **441.8 units/week**.
For `85099B`, additive-trend smoothing was selected: test MAE **486.8** versus baseline **659.1**.
For `22693`, the selected model's test MAE was **121.8**, worse than baseline **93.7**.
Do not change examples because they look unfavorable, or mix in the older two-year notebook results.

Describe this as one Codex coding agent using tools and iterative verification, not an invented
multi-agent team. Distinguish automated tests from any review you personally perform. The automated
browser file chooser stalled; manually rehearse uploads before claiming that recording path is verified.

## Record, host and submit

QuickTime/OBS/Zoom or narrated slides are acceptable. Your face is optional. Enable captions and
check statistical terms. Editing real takes is allowed; generated mockups of the app are not.
Host on **public/unlisted YouTube**, or an MP4 on **U-M Drive → University of Michigan → Viewer**.
Test access in incognito (YouTube) or with a U-M classmate (Drive). Keep the link accessible through
**December 31, 2026**. Submit the video URL and repository URL to their separate Canvas Website URL
assignments. The supplied deadline is **December 17, 2026, 3:30 PM Eastern**. The build does not
record narration, host a video, change sharing, or submit to Canvas for you.

For a 13–51-week upload, follow the short-mode Recording guide: demonstrate a point-only baseline, the small/unavailable rolling-check count, and withheld intervals/inventory. Do not narrate full eight-model evaluation for a short-mode example.
