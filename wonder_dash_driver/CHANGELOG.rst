^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
Changelog for package wonder_dash_driver
^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^

Forthcoming
-----------
* First version: driver for the Dash robot over Bluetooth LE, and a simulated robot.
* ``cmd_vel``, odometry, IMU, infrared ranges, buttons, joint states, diagnostics, lights and
  sounds, and actions to drive a distance and turn an angle.
* Stops when ``cmd_vel`` pauses, when the robot is lifted, on an emergency stop, and first of
  all after every connection. Sends only stops for 3 s after connecting.
* ``wait_for_pause``: follow ``cmd_vel`` only after it has paused once, however late it is heard.
  It always applies when the launch file starts a crashed driver again.
* Warns when Bluetooth drops: the robot may keep moving until the driver has reconnected.
* Default scales from measurements on one robot. The wheel size rests on a single one.
