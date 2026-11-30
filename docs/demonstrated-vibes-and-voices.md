# Vibes and voice-provider walkthrough — 2026-11-30

Observed by Codex in the selected existing Dhrumil Chrome window, continuing the Flow scene demonstration. No API credentials were read, created or copied. This documents real actions and limits; it is not an autonomous Hermes/Telegram acceptance test. The user authorized continuing with Vibes, Google AI Studio and ElevenLabs.

## Inputs and boundaries

Use the complete downloaded opening image, not separate character/background plates. The demonstrated Hindi speech was **मीरा ने मेज़ से चाबी उठाई।** The motion was an empty right hand contacting, grasping and raising the single key from the tabletop while the red thread stayed untouched. This sample tests provider operation; it is not a newly approved full production script.

One Vibes Generate submission was made, producing four alternative result cards. One speech-generation submission was made in each voice provider; ElevenLabs automatically displayed Generation 1 and Generation 2. No video regeneration, new subscription, voice cloning or provider switch was performed. Existing subscriptions/credits were used through the UI.

## Vibes: create, configure and submit

1. Open `https://vibes.ai/` in the saved browser/profile. The signed-in Projects page had **Create new**. Activate once and wait for a distinct `/projects/<id>` URL. Save that URL immediately; never recreate a project because its name did not save.
2. **Edit project name** exposes a name textbox and **Save project name**. Ordinary input/paste is important: accessibility SetValue appeared to change text but it reverted later in this React interface. Even after a normal paste/Enter, the site explicitly reported **Could not save project name. Please try again.** The actual demo remains at its recorded project ID; do not claim a persisted title.
3. Open **Advanced** and choose **720p**. Inspect current options after rerenders; available choices were 480p/720p. No model/duration selection was exposed in this simple mode, so do not invent one.
4. Open **Start, end frame**. Sometimes the first activation merely dismissed another open settings popover; inspect the resulting UI before activating it again. The expanded composer exposes **Add start frame** and **Add end frame**.
5. **Add start frame → Upload → Click to add or drag and drop media** opens the Windows file picker. Enter the exact original PNG path. In this run, element-index file-picker edits failed with a stale-cache error. The normal File name shortcut **Alt+N**, paste path, Enter worked. Confirm the expected filename thumbnail before pressing Upload. Wait for upload completion, select that uploaded image and click **Add to video**.
6. Verify **Start frame** shows the correct image and **Add end frame** is still empty. The Ingredients control becomes disabled with the explanation **Cannot add ingredients when a start frame is selected**. This is expected: the complete scene already contains the character and room.
7. Enter the motion using the active **Describe a video...** field. In this run direct SetValue did not persist. Screenshot-grounded clicking in the correct browser image followed by normal paste did; re-read the entire field before submission. Native screenshot output contained a small secondary image and a full browser image. Coordinate actions had to use the matching screenshotId; otherwise click bounds could be wrong. Do not reuse coordinates from this demonstration.
8. Activate **Generate** once. Observe disabled **Generating...**, a matching prompt and four pending slots. Wait/reconcile that batch rather than submitting again. After completion, each take has a distinct `/content/batch-...-content-0` through `content-3` URL. Preserve all four identities in local review state.

## Vibes review and actual blocker

Open each take's dedicated editor/player, not just its thumbnail. A five-second player was visible. Takes 0 and 1 played and visible motion was observed; take 1's later frame showed a closer view and a raised key, departing from the requested locked camera. Take 3 also started playback. Take 2's dedicated page explicitly exposed **Unable to play media** and the video was not rendered. The gallery also exposed that warning on other cards even when a dedicated player could play, so distinguish gallery preview failure from verified output failure.

**Full-playback quality review of all four takes is incomplete. No winner, passing review or video download is recorded.** A few snapshots or an accepted Generate request do not establish clean hand/prop continuity, absence of brief freezes or correct audio. The current native-only computer tools did not provide a sufficient complete playback review in this run. Do not download all alternatives or choose an arbitrary winner to make this stage look complete. Resume the existing batch when supported playback inspection is available. Do not regenerate on a playback/network warning alone.

Only after all actual playback observations exist: select the clearest concept-preserving take, tolerate small cosmetic flaws, reject major wrong action/hand, then use its **Download** control. Do not add music, Extend, Auto extend or Add to timeline merely because those controls are available.

## Google AI Studio speech

1. Open `https://aistudio.google.com/`; in this signed-in session it led to `/generate-speech`. **Create new dialog** produced a speech block. Current default was Fola; the demonstrated model was **Gemini 3.8 Flash TTS**. These are observations, not permanent requirements.
2. Click the speech block's speaker button. In **Speaker settings**, use **Search voices** to find Riko, select the actual Riko result and verify **Current voice Riko**. Searching avoids scrolling through 2,000+ options and using offscreen target geometry. No new voice was created or remixed.
3. Close the panel, enter the exact Hindi in **Speech block text**, and verify **Speaker 1 - Riko**. **Run** became enabled after entering text even though the UI said **No API key selected**. Run worked in this session without supplying a key; do not infer a missing-key failure solely from that label.
4. Activate Run once. A player appeared, initially disabled/0:00 while generating; later it showed Play, **0:02** and enabled Download. Click Download and verify the actual file, not only the button result.
5. The downloaded WAV decoded to one 24,000 Hz audio stream and **2.060 seconds**. Store the exact speech, observed voice/model, file digest and duration locally. Listening/text accuracy was not independently verified by these native screenshot tools; do not fabricate a listening pass.

## ElevenLabs speech

1. Open `https://elevenlabs.io/app/` in the same saved profile, then **Text to Speech**. It was already signed in. Reject nonessential cookies if presented; no account or key creation was needed.
2. Preserve any existing draft before replacing its text for a demo. In this session the existing voice was **Niraj - Cinematic Horror Storyteller**, model **Eleven Multilingual v2**, speed 1. Reuse that real available selection; do not invent voice IDs or copy account credentials.
3. In **Main textarea**, normal select-all/paste the exact Hindi test line. Verify it before **Generate speech**. One activation produced **Generation 1** and **Generation 2** automatically, each with Play/Download. This was not two separate submissions by Codex.
4. Download one narration sample using its specific generation Download. The resulting MP3 decoded to **1.906938 seconds**. Preserve provider/voice/model/text/digest/duration. Do not claim waveform decoding proves spoken wording or voice quality.
5. Restore the original draft through ordinary paste and re-read it. This was done. No regenerate or voice change followed.

## Handoff to Hermes

Use these operation goals and observed labels, not the example title, browser indexes, coordinates or hard-coded voice inventories. Reinspect after a website update. A timeout may mean accepted generation or successful download; inspect pending cards and actual files before retrying. Keep routine checks silent in Telegram. Report only persistent blockers, completed-stage updates, required choices and final delivery.

Current automation code still has only Flow-specific composite routines. This walkthrough adds operating knowledge for the agent; it does **not** imply that Python Vibes/voice adapters or a complete autonomous video pipeline were implemented and verified here. Existing studio commands still own hash-bound speech registration and reviewed-take selection. Real generation samples live only under ignored `.local/codex-demonstration/`; no media, private draft or browser account data is committed.
