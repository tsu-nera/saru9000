from voice import is_headphones

# iiyama の内蔵（ALC245）。差し込み口は同じ sink で active_port だけが変わる
INTERNAL = {"properties": {"device.bus": "pci", "device.form_factor": "internal"}}


def test_internal_speaker_is_not_headphones():
    assert not is_headphones({**INTERNAL, "active_port": "analog-output-speaker"})


def test_jack_headphones():
    assert is_headphones({**INTERNAL, "active_port": "analog-output-headphones"})


def test_bluetooth_headphones():
    assert is_headphones({"active_port": None, "properties": {"device.bus": "bluetooth"}})


def test_usb_headset():
    assert is_headphones({"properties": {"device.bus": "usb", "device.form_factor": "headset"}})


def test_hdmi_is_not_headphones():
    assert not is_headphones({"active_port": "hdmi-output-0", "properties": {"device.bus": "pci"}})
