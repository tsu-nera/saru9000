import blink


def test_beats_alternate_off_and_the_next_color():
    commands = [blink.beat_commands(i) for i in range(8)]
    assert commands[0::2] == [[("turnOff", "default")]] * 4
    assert [c[0] for c in commands[1::2]] == [("setColor", c) for c in blink.COLORS + blink.COLORS[:1]]


def test_only_the_first_light_up_sets_brightness():
    assert ("setBrightness", "100") in blink.beat_commands(1)
    assert all(name != "setBrightness" for i in range(2, 20) for name, _ in blink.beat_commands(i))


def test_blink_runs_from_start_to_end_then_turns_off(monkeypatch):
    import asyncio

    sent = []
    monkeypatch.setattr(blink, "keys", lambda: ("t", "s"))
    monkeypatch.setattr(blink, "bulbs", lambda k: ["a"])
    monkeypatch.setattr(blink, "command", lambda k, b, name, p="default": sent.append(name))

    async def run():
        now = asyncio.get_running_loop().time()
        await blink.blink(now + 0.05, now + 0.25, 0.05)

    asyncio.run(run())
    assert sent[0] == "turnOff" and sent[-1] == "turnOff"
    assert sent.count("setColor") == 2
