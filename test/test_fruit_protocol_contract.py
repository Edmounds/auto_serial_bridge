from pathlib import Path

import yaml


REPO_ROOT = Path(__file__).resolve().parents[1]


def _messages():
    protocol = yaml.safe_load(
        (REPO_ROOT / "config" / "protocol.yaml").read_text(encoding="utf-8")
    )
    return {message["name"]: message for message in protocol["messages"]}


def test_protocol_exposes_only_active_fruit_robot_messages():
    messages = _messages()

    assert "FruitDetection" not in messages
    assert {name: message["id"] for name, message in messages.items()} == {
        "StateMachineCommand": 0x11,
        "ExecutionCallback": 0x12,
        "ArmTarget": 0x13,
        "VelocityCommand": 0x14,
    }


def test_state_machine_command_documents_ac_pick_directions():
    message = _messages()["StateMachineCommand"]

    assert message["reliable"] is True
    assert "| 2 | A/C automatic pick | left | right | both |" in message["notes"]


def test_callbacks_separate_ac_pick_from_arm_target():
    messages = _messages()

    callback_notes = messages["ExecutionCallback"]["notes"]
    assert "| 2 | A/C automatic pick |" in callback_notes
    assert "| 3 | arm target |" in callback_notes
    assert "callback_id = 3" in messages["ArmTarget"]["notes"]
