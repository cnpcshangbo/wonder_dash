"""
Bluetooth link: runs bleak in its own thread and event loop.

The ROS side only touches thread-safe calls: ``send`` and ``set_velocity`` hand
packets over, ``poll`` collects notifications.
"""
from __future__ import annotations

import asyncio
from collections import deque
import importlib
import re
import threading
import time

from . import protocol
from .link import Event, EventKind, Link


class BleLink(Link):
    """Keeps one robot connected and reconnects when the link drops."""

    # The driver refreshes the drive command ten times a second. If it goes quiet
    # for this long while the robot moves, the driver has hung: stop.
    DEADMAN = 0.6
    MAX_PENDING = 32

    def __init__(self, address='', name='Dash', scan_timeout=8.0, max_backoff=10.0,
                 bleak=None):
        """
        Use ``address`` if given, otherwise the best-matching robot.

        With several robots nearby, a known Dash name beats a renamed
        robot and the strongest signal wins within each group; set
        ``address`` to choose one yourself. A robot named Dot or Cue is
        skipped unless ``address`` or ``name`` asks for it: Dash and Dot
        advertise the same service, and this driver drives a Dash.
        """
        if bleak is None:
            import bleak
        self._bleak = bleak
        self._address = address.strip().upper()
        self._name = name
        self._scan_timeout = scan_timeout
        self._max_backoff = max_backoff
        self._packets = deque(maxlen=512)       # drops the oldest if the driver hangs
        self._changes = deque()     # connected or disconnected: the driver has to hear of all
        self._pending = deque(maxlen=self.MAX_PENDING)
        self._velocity = None
        self._velocity_stamp = 0.0
        self._closing = False
        self._loop = asyncio.new_event_loop()
        self._wake = None
        self._thread = threading.Thread(target=self._run, name='dash-ble', daemon=True)
        self.detail = 'not started'
        self._several = ''   # note when a scan found more than one robot
        self.device_address = ''    # of the robot found last

    # --- called from the driver thread ---

    def start(self):
        """Start the Bluetooth thread."""
        self._thread.start()

    def close(self, timeout=5.0):
        """Send stop, disconnect and join the thread."""
        self._closing = True
        self._notify()
        if self._thread.is_alive():
            self._thread.join(timeout)

    def poll(self, now=None):
        """Return the events received since the last call."""
        events = []
        # In this order no packet is returned before the connection it came over.
        for queue in (self._packets, self._changes):
            while queue:
                events.append(queue.popleft())
        return sorted(events, key=lambda event: event.stamp)

    def send(self, packet):
        """Queue a command. Dropped while disconnected."""
        if self.connected:
            self._pending.append(bytes(packet))
            self._notify()

    def set_velocity(self, packet):
        """Replace the drive command. Dropped while disconnected."""
        if self.connected:
            self._velocity_stamp = time.monotonic()
            self._velocity = bytes(packet)
            self._notify()

    def _notify(self):
        try:
            self._loop.call_soon_threadsafe(lambda: self._wake and self._wake.set())
        except RuntimeError:
            pass    # the loop has already closed

    # --- Bluetooth thread ---

    def _run(self):
        asyncio.set_event_loop(self._loop)
        try:
            self._loop.run_until_complete(self._main())
        finally:
            self._loop.close()

    async def _main(self):
        self._wake = asyncio.Event()
        backoff = 0.5
        while not self._finished():
            sessions = self.sessions
            try:
                await self._session()
            except Exception as error:     # noqa: B902 - bleak backends raise many types
                self.detail = f'Bluetooth error, will retry: {type(error).__name__}: {error}'
            self._mark_disconnected(self.detail)
            connected_once = self.sessions > sessions
            backoff = 0.5 if connected_once else min(backoff * 2, self._max_backoff)
            await self._pause(backoff)
        self.detail = 'closed'

    def _finished(self):
        return self._closing or (self.sessions > 0 and not self.reconnect)

    def _mark_disconnected(self, reason):
        if self.connected:
            self.connected = False
            self._emit(EventKind.DISCONNECTED, reason.encode())

    async def _pause(self, seconds):
        deadline = self._loop.time() + seconds
        while not self._finished() and self._loop.time() < deadline:
            await asyncio.sleep(min(0.1, seconds))

    # Names of Wonder robots that are not a Dash. They advertise the same
    # service as Dash (Dot does; Cue is unverified), so matching the
    # service alone could connect to one and send it drive commands.
    NOT_DASH = ('Dot', 'Cue')
    # 'Dashet' is the name some Dash units advertise.
    DASH_NAMES = {'Dash', 'Dashet'}

    def _is_not_dash(self, names):
        return any(name and re.fullmatch(r'(?i)(dot|cue)([\s\-_].*)?', name)
                   for name in names)

    def _rank(self, device, advertisement):
        """
        How well a scanned device matches, best first, or None.

        The robot connected to before ranks first, so a reconnect does
        not switch robots. Then a known Dash name, then any robot found
        by its service, then a name match without the service. Within a
        group the strongest signal wins; it is usually the nearest.
        An explicit ``name`` other than the default selects by name only.
        """
        if self._address:
            return (0, 0) if device.address.upper() == self._address else None
        names = {device.name, advertisement.local_name}
        by_name = bool(self._name) and any(
            name and name.startswith(self._name) for name in names)
        if self._name not in ('', 'Dash'):
            if not by_name:
                return None
        elif self._is_not_dash(names):
            return None
        uuids = [u.lower() for u in advertisement.service_uuids or ()]
        by_service = protocol.SERVICE_UUID in uuids
        if not (by_service or by_name):
            return None
        if device.address == self.device_address:
            group = 0
        elif names & self.DASH_NAMES:
            group = 1
        elif by_service:
            group = 2
        else:
            group = 3
        rssi = advertisement.rssi
        return group, -(rssi if rssi not in (None, 127) else -999)

    def _select(self, scanned):
        """Pick one robot from a scan; note in ``detail`` if there were several."""
        ranked = sorted(
            ((rank, device) for device, adv in scanned.values()
             if (rank := self._rank(device, adv)) is not None),
            key=lambda pair: (pair[0], pair[1].address))
        self._several = ''
        if not ranked:
            return None
        if len(ranked) > 1:
            found = ', '.join(f'{d.name or "unnamed"} ({d.address})'
                              for _, d in ranked)
            self._several = (f'{len(ranked)} robots found: {found}; '
                             'set address to choose another')
        return ranked[0][1]

    async def _scan(self):
        """
        Collect advertisements, stopping early once a Dash is in sight.

        Ranking several robots needs a look at all of them, but waiting
        the whole scan timeout on every connect would slow startup and
        reconnects. A known Dash name plus a short grace period to hear
        the others is enough; a renamed robot may take the full timeout.
        """
        scanned = {}
        seen_dash_at = None

        def heard(device, advertisement):
            nonlocal seen_dash_at
            scanned[device.address] = (device, advertisement)
            names = {device.name, advertisement.local_name}
            if seen_dash_at is None and names & self.DASH_NAMES:
                seen_dash_at = self._loop.time()

        deadline = self._loop.time() + self._scan_timeout
        async with self._bleak.BleakScanner(heard):
            while not self._finished() and self._loop.time() < deadline:
                if seen_dash_at is not None \
                        and self._loop.time() - seen_dash_at > 1.0:
                    break
                await asyncio.sleep(0.05)
        return scanned

    async def _find(self):
        """Return the robot to connect to, or None and say why in ``detail``."""
        left_open = await self._left_open()
        if left_open and self._address:
            return left_open
        self.detail = 'scanning'
        if self._address:
            device = await self._bleak.BleakScanner.find_device_by_address(
                self._address, timeout=self._scan_timeout)
        else:
            scanned = await self._scan()
            device = self._select(scanned)
            if device is None and any(
                    self._is_not_dash({d.name, adv.local_name})
                    for d, adv in scanned.values()):
                self.detail = ('only a Dot or Cue found, not connecting to it: '
                               'set name or address to override')
                return None
        if device is None and left_open:
            # It may belong to another program, so do not take it without being told to.
            self.detail = (f'no free robot found, but {left_open.address} is still connected to '
                           'this computer: close the other program, or set address to take over')
        elif device is None:
            self.detail = 'no robot found: is it on, and is no other app connected?'
        return device

    async def _left_open(self):
        """
        Return a robot that this computer is still connected to, or None.

        BlueZ keeps the connection when the program that opened it crashes. The robot
        may still be driving then, and a scan cannot find it: it does not advertise.
        """
        try:
            devices = await self._system_connections()
        except Exception:     # noqa: B902 - not BlueZ, or a bleak that cannot tell
            return None
        return next((d for d in devices if self._address in ('', d.address.upper())), None)

    async def _system_connections(self):
        if hasattr(self._bleak, 'BleakAdapter'):
            adapter = await self._bleak.BleakAdapter.get()
            return await adapter.get_connected_devices([protocol.SERVICE_UUID])
        # Older versions, such as 0.21 in Ubuntu 24.04, have no public call for it.
        backends = self._bleak.__name__ + '.backends.'
        manager = await importlib.import_module(
            backends + 'bluezdbus.manager').get_global_bluez_manager()
        make = importlib.import_module(backends + 'device').BLEDevice
        found = []
        for path, interfaces in manager._properties.items():
            props = interfaces.get('org.bluez.Device1', {})
            if props.get('Connected') and protocol.SERVICE_UUID in props.get('UUIDs', ()):
                details = {'path': path, 'props': props}
                found.append(make(props['Address'], props['Alias'], details, rssi=0))
        return found

    async def _session(self):
        """Find the robot, connect, and carry commands until the link ends."""
        device = await self._find()
        if device is None:
            return
        if self._finished():
            return
        self.device_address = device.address
        self.detail = f'connecting to {device.address}'
        lost = asyncio.Event()

        def on_lost(_client):
            lost.set()
            self._wake.set()
            # At once, not after bleak has cleaned up. Bleak also calls this when we
            # disconnect, but then the first reason stands.
            self._mark_disconnected('connection lost')

        async with self._bleak.BleakClient(device, disconnected_callback=on_lost) as client:
            # The robot may still be moving from before a drop, so stop it first.
            await self._write(client, protocol.STOP_PACKET)
            await client.start_notify(protocol.DOT_SENSOR_UUID, self._receiver(EventKind.DOT))
            await client.start_notify(protocol.DASH_SENSOR_UUID, self._receiver(EventKind.DASH))
            self._pending.clear()
            self._velocity = None
            self.detail = f'connected to {device.address}'
            if self._several:
                self.detail += f' ({self._several})'
            self.sessions += 1
            self._emit(EventKind.CONNECTED)
            self.connected = True
            try:
                await self._pump(client, lost)
            except Exception as error:
                self._mark_disconnected(f'write failed: {type(error).__name__}: {error}')
                raise
            finally:
                if not lost.is_set():
                    await self._write(client, protocol.STOP_PACKET)
                    self._mark_disconnected('closed by the driver')
        if lost.is_set():
            self.detail = 'connection lost'

    async def _pump(self, client, lost):
        """Write commands until the link drops or the driver closes."""
        moving = False
        while not (lost.is_set() or self._closing):
            try:
                await asyncio.wait_for(self._wake.wait(), self.DEADMAN / 3)
            except asyncio.TimeoutError:
                pass
            self._wake.clear()
            packet, self._velocity = self._velocity, None
            if packet is not None:
                await self._write(client, packet)
                moving = packet != protocol.STOP_PACKET
            elif moving and time.monotonic() - self._velocity_stamp > self.DEADMAN:
                await self._write(client, protocol.STOP_PACKET)
                moving = False
            if self._pending and not lost.is_set():
                await self._write(client, self._pending.popleft())
                if self._pending:
                    self._wake.set()     # look at the velocity again in between

    async def _write(self, client, packet):
        # Let bleak pick the write type the robot advertises.
        start = time.monotonic()
        try:
            await client.write_gatt_char(protocol.COMMAND_UUID, packet)
            self.last_written = packet
        finally:
            self._emit(EventKind.WRITTEN, packet, time.monotonic() - start)

    def _receiver(self, kind):
        def receive(_characteristic, data):
            self._emit(kind, bytes(data))
        return receive

    def _emit(self, kind, data=b'', took=0.0):
        change = kind in (EventKind.CONNECTED, EventKind.DISCONNECTED)
        queue = self._changes if change else self._packets
        queue.append(Event(time.monotonic(), kind, data, took))
