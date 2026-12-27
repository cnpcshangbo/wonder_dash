# Pictures and videos

What each file must show, for whoever makes it. **Keep the file names: the README and the
documents link to them.** A file that still says `WONDER_DASH_PLACEHOLDER` hasn't been made yet.

| File | Shows | Size | Status |
|---|---|---|---|
| `banner.png` | Robot with phone, next to its map | 1600 × 500, under 500 kB | Done. Photo of 2026-12-25, map of 2026-12-26 |
| `phone-mount.jpg` | The phone in its rubber bands | 800 × 500 | Done, 2026-12-25 |
| `demo-fixed-camera.gif` | Robot with phone, driving and turning on command | 480 × 270, 8 to 12 s, under 5 MB | Done, 2026-12-25. To be replaced by a video of an exploration run |
| `demo-phone-onboard.gif` | The phone's view of a printed tag, close up | 480 × 360, 10 s, 2 MB | Done. To be replaced by the view during a run |
| `demo-replay.gif` | The map growing, with both paths | 480 wide, 10 to 17 s, under 5 MB | Done, from the recording of the run at 19:28 on 2026-12-26 |
| `map-run2.png` | Finished map of the run | 1280 × 1472 | Done, from the recording |
| `architecture.svg` | Parts and connections, with planned ones marked | About 1200 wide | Done |

Full-length videos stay out of git. Attach `demo-fixed-camera.mp4`, `demo-phone-onboard.mp4` and
`demo-replay.mp4` to a release: H.264, 1280 × 720 or larger, no sound.

## Before any file goes in

- [ ] People: nobody recognisable. No children, not even from behind, without the parents'
      permission.
- [ ] Home: no letters, photos, addresses, screens or views from a window.
- [ ] Sound removed. Conversations are easy to miss.
- [ ] Data about the file removed: place, device and names. `exiftool -all= picture.png`, and
      `-map_metadata -1` for ffmpeg.
- [ ] Watched to the end by someone who didn't make it.
- [ ] Honest: real speed, or the speed-up is written in the picture. No cut hides a failure. A
      simulation says "simulation".
- [ ] No logo of the robot's maker added, and nothing that looks like an official product.
- [ ] Text description in the README matches what is really to be seen.

## Banner

- Left half: photo of Dash with the phone held on by rubber bands, from the side and slightly
  above, on an empty floor. The rubber bands must be visible, because they are the point.
- Right half: the map from `map-run2.png`, without its caption.
- Its own plain background, so that it works in light and dark mode. Nothing important in the
  outer 5%.
- Text: only `wonder_dash`. No "SLAM", since the project doesn't do that yet.

## Fixed camera

The present file shows a drive on command, not an exploration. For the video that replaces it:

- Source: the camera on a stand that filmed the exploration run of 2026-12-26.
- Part: one turn towards a new goal and the drive there, in one piece. The whole explored area
  is visible, and the camera doesn't move.
- Written in the picture: `Real run, 2026-12-26` and the speed, such as `2x`.
- Full video: the complete run, from before the start until after the stop.
- Text description: "The robot exploring the floor, filmed by a fixed camera".

## Phone on the robot

The present file shows tag 5 from close up, at about six times real speed, while the robot stands
still. The video it comes from has a file date of 2026-12-26 and belongs to no recorded run. For the
video that replaces it:

- Source: the phone's own recording of a run. If there is none for the run of 2026-12-26, use
  a later run and write its date in the picture, not that of the other two.
- Part: the same seconds as the fixed camera, if it is the same run.
- **Check this one most carefully.** The camera is low and turns all the way round, so it sees the
  whole room.
- Written in the picture: `Phone view. Not used for steering`.
- Text description: "The view from the phone on the robot".

## Replay

- Source: the recording, not a video of a screen.
- Shows: covered cells appearing, current goal, robot with its direction, path by odometry
  (blue) and by phone (orange), time since the start, number of cells.
- The phone's path is drawn as the program's page showed it: in ARKit's own axes, moved to the
  same start and not turned. The picture says `ARKit trajectory, not aligned`. If a path is turned
  to fit, as in `map-run2.png`, the picture has to say that instead.
- Written in the picture: date and time of the run, `Phone: recorded, not fused`, and the speed.
- Colours as in `map-run2.png`, so that readers learn them once.
- Text description: "The map growing as the robot explores, with the paths from wheels and
  phone".

## Architecture

- Boxes: Dash, ROS 2 driver, simulated robot, exploration program, phone app.
- Solid lines for what works. Dashed lines and the word "planned" for AprilTags, loop closure
  and fusion.
- The arrow from tag finder to map is dashed, because it has only been simulated. Exploration
  program and ROS 2 driver both talk to the robot, but never at once: Dash accepts one connection.

## From video to GIF

```bash
ffmpeg -ss 00:00:20 -t 10 -i full.mp4 -an -map_metadata -1 -filter_complex \
  "fps=10,scale=480:-1:flags=lanczos,split[a][b];[a]palettegen=max_colors=128[p];[b][p]paletteuse" \
  demo-fixed-camera.gif
```

Too large? First fewer seconds, then `fps=8`, then `max_colors=64`.
