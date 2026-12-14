"""Exercise real Home Assistant config flow and FireTV entities with a fake ADB transport."""
import asyncio
import ast
import base64
import os
import tempfile
from importlib.metadata import version
from unittest.mock import AsyncMock, patch

import androidtv
from androidtv import constants as c
from androidtv.firetv.firetv_async import FireTVAsync
from homeassistant import bootstrap
from homeassistant.runner import RuntimeConfig, create_event_loop
from pathlib import Path
from homeassistant.components import androidtv as integration

APP = "com.amazon.firetv.youtube"
OTHER = "com.amazon.alexamediaplayer.runtime.ftv"
LAUNCHER = "com.amazon.tv.launcher"
HOST = "192.0.2.107"


def session(app, state=None):
    return f" package={app}\n active=true\n" + (
        f" state=PlaybackState {{state={state}, position=102699, speed=1.0}}\n" if state is not None else ""
    )


class Replay:
    available = True
    app = APP
    media = session(APP, 3) + session(OTHER, 0)
    power = "11Wake Locks: size=4"
    commands = []

    async def close(self):
        self.available = False

    async def connect(self, *args, **kwargs):
        self.available = True
        return True

    async def screencap(self):
        self.commands.append('screencap')
        return base64.b64decode(
            'iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+aZ1sAAAAASUVORK5CYII='
        )

    async def shell(self, cmd):
        self.commands.append(cmd)
        if cmd == c.CMD_SCREEN_ON_AWAKE_WAKE_LOCK_SIZE:
            return self.power
        if cmd == c.CMD_CURRENT_APP_MEDIA_SESSION_STATE11:
            window = (
                f"mInputMethodTarget in display# 0 Window{{3593915 u0 {self.app}/dev.cobalt.app.MainActivity}}\n"
                f"mInputMethodInputTarget in display# 0 Window{{3593915 u0 {self.app}/dev.cobalt.app.MainActivity}}\n"
            )
            media = "Sessions Stack - have sessions:\n" + self.media + "Session2Tokens:\n"
            fake = 'dumpsys() { case "$1" in window) printf "%s" "$WINDOW";; media_session) printf "%s" "$MEDIA";; *) return 1;; esac; }; '
            proc = await asyncio.create_subprocess_exec(
                "sh", "-c", fake + cmd,
                env=dict(os.environ, WINDOW=window, MEDIA=media),
                stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.PIPE,
            )
            stdout, stderr = await proc.communicate()
            assert proc.returncode == 0 and not stderr, (proc.returncode, stderr)
            return stdout.decode().strip()
        if cmd == c.CMD_RUNNING_APPS:
            return ""
        if cmd == c.CMD_HDMI_INPUT11:
            return ""
        if cmd.startswith("input keyevent ") or cmd in (c.CMD_TURN_ON_FIRETV, c.CMD_TURN_OFF_FIRETV):
            return ""
        raise AssertionError(f"Unexpected ADB command: {cmd}")


async def main():
    print("Installed androidtv:", version("androidtv"), androidtv.__file__, flush=True)
    assert version("androidtv") == "0.0.75+tido.7"
    replay = Replay()
    device = FireTVAsync(HOST)
    device._adb = replay
    device.device_properties = {
        "manufacturer": "Amazon", "model": "Replay Fire TV", "sw_version": "11",
        "product_id": "replay", "wifimac": "02:00:00:00:00:01",
    }
    assert device._cmd_current_app_media_session_state() == c.CMD_CURRENT_APP_MEDIA_SESSION_STATE11

    with tempfile.TemporaryDirectory() as config:
        Path(config, "configuration.yaml").write_text("homeassistant: {}\n", encoding="utf-8")
        hass = await bootstrap.async_setup_hass(RuntimeConfig(config_dir=config))
        assert hass is not None
        assert not hass.config.recovery_mode
        try:
            await hass.async_start()
            async def connect_device(*args, **kwargs):
                replay.available = True
                return device, None

            connect = AsyncMock(side_effect=connect_device)
            # Config flow imports its own reference to the connector.
            with patch.object(integration, "async_connect_androidtv", connect), patch(
                "homeassistant.components.androidtv.config_flow.async_connect_androidtv", connect
            ):
                flow = await hass.config_entries.flow.async_init("androidtv", context={"source": "user"})
                assert flow["type"] == "form", flow
                result = await hass.config_entries.flow.async_configure(
                    flow["flow_id"],
                    {"host": HOST, "port": 5555, "device_class": "firetv", "more_options": {}},
                )
                assert result["type"] == "create_entry", result
                await hass.async_block_till_done()
                entry = result["result"]
                assert entry.state.value == "loaded", entry.state
                assert version("androidtv") == "0.0.75+tido.7"
                players = hass.states.async_entity_ids("media_player")
                remotes = hass.states.async_entity_ids("remote")
                assert len(players) == len(remotes) == 1, (players, remotes)
                player = players[0]
                print("PASS config flow and entities", players, remotes, flush=True)
                async def refresh():
                    await hass.services.async_call("homeassistant", "update_entity", {"entity_id": player}, blocking=True)
                    state = hass.states.get(player)
                    assert state is not None and state.state != "unavailable", (state, replay.commands[-10:])
                    return state
                async def properties():
                    response = await hass.services.async_call(
                        "androidtv", "adb_command",
                        {"entity_id": player, "command": "GET_PROPERTIES"},
                        blocking=True, return_response=True,
                    )
                    return ast.literal_eval(response[player]["adb_response"])

                for name, app, media, power, expected_state, expected_session in [
                    ("playing", APP, session(APP, 3), "11Wake Locks: size=4", "playing", 3),
                    ("paused", APP, session(APP, 2), "11Wake Locks: size=4", "paused", 2),
                    ("cross-session", APP, session(APP) + session(OTHER, 3), "11Wake Locks: size=4", "paused", None),
                    ("launcher", LAUNCHER, session(OTHER, 3), "11Wake Locks: size=4", "idle", None),
                    ("off", APP, session(APP, 3), "00Wake Locks: size=0", "off", None),
                ]:
                    replay.app, replay.media, replay.power = app, media, power
                    state = await refresh()
                    props = await properties()
                    assert state.state == expected_state, (name, state)
                    assert props["media_session_state"] == expected_session, (name, props)
                    expected_app = None if expected_state == "off" else app
                    assert props["current_app"] == expected_app, (name, props)
                    if expected_app:
                        assert state.attributes.get("app_id") == app, (name, state)
                    print("PASS", name, state.state, props["current_app"], props["media_session_state"], flush=True)
                replay.power = "11Wake Locks: size=4"
                await refresh()
                for service, command in [
                    ("media_pause", f"input keyevent {c.KEY_PAUSE}"),
                    ("media_play", f"input keyevent {c.KEY_PLAY}"),
                    ("turn_off", c.CMD_TURN_OFF_FIRETV),
                    ("turn_on", c.CMD_TURN_ON_FIRETV),
                ]:
                    before = len(replay.commands)
                    await hass.services.async_call("media_player", service, {"entity_id": player}, blocking=True)
                    assert command in replay.commands[before:], (service, replay.commands[before:])
                    print("PASS", service, flush=True)
                print("PASS real Home Assistant config flow, integration setup and service calls", flush=True)
        finally:
            await hass.async_stop(force=True)


if __name__ == "__main__":
    with asyncio.Runner(loop_factory=create_event_loop) as runner:
        runner.run(main())
