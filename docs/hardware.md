# Hardware

Nothing has to be built. Dash comes assembled, and the phone is held on with rubber bands.

| Part | Used here | Needed for |
|---|---|---|
| Wonder Workshop Dash | One robot, unchanged | Everything except the simulator |
| Computer with Bluetooth LE | Fedora; the software also runs on Ubuntu 24.04 | Everything except the simulator |
| Phone | iPhone 13, which has no LiDAR | Phone pose, camera |
| Rubber bands | | Holding the phone |
| Tape measure, painter's tape | | Every experiment that claims a distance |
| Printed AprilTags | Family 36h11, meant to be 80 mm wide; nobody has measured the prints. Number 5 tried in one close-up clip | [Seeing obstacles](obstacles.md), so far only simulated; loop closure, planned |

Dash measures its wheels, heading, rotation rate, acceleration, reflected infrared (two sensors
in front, one behind), buttons and head angles. It has no camera and no range sensor beyond
about 25 cm. That is what the phone is for.

## Mount the phone

![A phone held sideways against the back of Dash by two rubber bands](assets/phone-mount.jpg)

Tried with one phone, as in the picture of 2026-12-25:

1. Lay the phone sideways against the back of the robot, above the tail. The screen faces
   backward and the rear camera forward.
2. Hold it with rubber bands. It must not move when you shake the robot gently.
3. Look at the camera picture. The robot's head must not fill it. In our first test,
   mounted as in the picture, ARKit missed about 0.4 m of motion. A covered camera is the likely
   cause, but not proven.
4. Drive 0.3 m and turn half round. Check that nothing slipped and that the robot doesn't
   tip.

Good to know:

- The phone hangs in front of the rear infrared sensor. In five of six exploration runs that
  sensor read 47 or less, in one it went up to its maximum of 255. Do not rely on it.
- The position is a little different every time, so measure it again each time you mount it.
- Dash weighs 0.8 kg and many phones 0.2 kg, so it tips over more easily. Keep the phone low
  and near the middle, and start with `max_linear: 0.1`.
- Weight changes how far the robot rolls on after a stop. Measure the distances again.
- Leave the front infrared sensors, the main button and the head free.

## Phone app

We used [iMuninn](https://github.com/Bardreamaster/imuninn), a free and open-source app by
others. It sends the phone's pose, motion sensors and video over Wi-Fi. We received about
60 poses a second.

- Keep the app open and the screen on. In the background or locked, it refuses connections.
- Phone and computer must be on the same network. The phone's address can change; find it
  with `imuninn list`.
- `imuninn record -o run.mcap` records everything the phone sends. Do this in every run.
- It has its own ROS 2 package. We haven't tried it with this driver yet.
- **Use a private network.** We saw no password: anyone on the same network may be able to
  watch the camera. Close the app when you are done.

An iPhone without LiDAR gives pose and video, not depth. ARKit's axes point wherever the phone
did when the app started, so the angle to the robot's axes is different in every run and has to
be measured.

## A sturdier holder

Rubber bands are enough to try things out, but the camera position isn't repeatable. The
building brick connectors, an accessory for Dash, take LEGO® Technic parts. Both kinds of hole
were tried with real parts and fit: the cross-shaped ones and the round ones. So a holder needs
no change to the robot: Technic beams on the connectors, and a printed phone clip pinned to the
beams. **It has not been designed or tried yet.**

To use the phone's camera in ROS, measure where it sits and publish that as a static transform
from `base_link`.
