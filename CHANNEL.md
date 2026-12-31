# First Minute Guide - production notes

Channel: https://www.youtube.com/@firstminuteguide (US audience, English, not made for kids)
Format: vertical 1080x1920 Short, about 40s: hook, 4 steps, recap. What to do first, what not to do, when to call for help.

## Rules
- Check every safety step against a reliable source and list the sources in the description.
- No medical treatment advice. Say in the description that animation and voice are AI-assisted.
- Each video needs its own scenes and script, not a re-skin of the last one.
- Upload as private. Publish only after the owner approves.

## Tools
- Voice: kokoro-onnx, voice af_heart. Model files: github.com/thewh1teagle/kokoro-onnx releases, tag model-files-v1.0
- Drawing: skia-python, Poppins font. Encode: ffmpeg.
- studio/burst_pipe.py renders the first video (edit the model paths before running).
- Upload: push the mp4 to this repo (branch "videos"), give the raw URL to Zapier's YouTube Upload Video action.

## Published
- e1cHCiZBznI - A Pipe Just Burst (2026-12-31)

## Ideas
Grease fire in the pan; tire blowout on the highway; power outage at night; car stalls on railroad tracks; flooded road ahead; tornado warning.
