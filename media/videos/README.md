# README videos

The demo films in [`../demos`](../demos) are [HyperFrames](https://github.com/heygen-com/hyperframes)
compositions: HTML and GSAP, rendered frame by frame to MP4, so the same sources always give the same video.

| Project | Video | Length |
| --- | --- | --- |
| [`walkthrough/`](walkthrough/index.html) | `solo setup` → `solo robo --calibrate / --teleop / --record / --train / --inference` | 28 s |
| [`skills-demo/`](skills-demo/index.html) | An LLM plan executed by `solo skills` on an SO-101 | 22 s |

The arm is drawn by [`shared/arm.js`](shared/arm.js) from data that [`make_assets.py`](make_assets.py) gets from
`solo.skills` itself (`so101_execute_plan`, 126 IK waypoints, digest `6d9f7451…`). The training-loss curve in the
walkthrough is illustrative and labelled as such.

## Re-render

Needs Node.js 22.19+ and FFmpeg.

```bash
python media/videos/make_assets.py                      # regenerate the arm data from solo.skills
cd media/videos/skills-demo
npx hyperframes preview                                 # edit live in the browser
npx hyperframes render --quality looks -o ../../demos/solo-skills-demo.mp4

# README previews (autoplaying GIFs)
cd ../../demos
ffmpeg -i solo-skills-demo.mp4 -vf "fps=12,scale=960:-1:flags=lanczos,palettegen=max_colors=128:stats_mode=diff" pal.png
ffmpeg -i solo-skills-demo.mp4 -i pal.png -lavfi "fps=12,scale=960:-1:flags=lanczos[x];[x][1:v]paletteuse=dither=bayer:bayer_scale=4:diff_mode=rectangle" solo-skills-demo.gif
```
