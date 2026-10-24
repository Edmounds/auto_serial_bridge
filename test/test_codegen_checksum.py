"""Check protocol algorithms without inspecting generated source text."""

import copy
import importlib.util
from pathlib import Path
import subprocess
import sys

import pytest
import yaml


REPO_ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location('codegen', REPO_ROOT / 'scripts/codegen.py')
codegen = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(codegen)


@pytest.fixture
def protocol():
    fixture = REPO_ROOT / 'test/fixtures/protocol_test.yaml'
    return yaml.safe_load(fixture.read_text(encoding='utf-8'))


def test_crc8_lookup_matches_polynomial_division():
    table = codegen.generate_crc8_table()
    assert len(table) == 256
    for value in range(256):
        remainder = value << 8
        for bit in range(15, 7, -1):
            if remainder & (1 << bit):
                remainder ^= 0x131 << (bit - 8)
        assert table[value] == remainder


@pytest.mark.parametrize('field_type, size', [
    ('uint8_t', 1), ('uint16_t', 2), ('uint32_t', 4), ('int32_t', 4), ('float', 4),
])
@pytest.mark.parametrize('reliable', [False, True])
def test_wire_payload_size_includes_reliable_sequence(field_type, size, reliable):
    message = {
        'fields': [{'type': 'sample'}, {'type': 'uint8_t'}],
        'reliable': reliable,
    }
    assert codegen.message_payload_size(message, {'sample': field_type}) == size + 1
    assert codegen.message_wire_payload_size(message, {'sample': field_type}) == (
        size + 1 + int(reliable)
    )


def test_protocol_hash_ignores_message_order(protocol):
    reordered = copy.deepcopy(protocol)
    reordered['messages'].reverse()
    assert codegen.calculate_protocol_hash(protocol) == codegen.calculate_protocol_hash(reordered)


def test_protocol_hash_ignores_non_wire_properties(protocol):
    modified = copy.deepcopy(protocol)
    modified['serial_controller']['ros__parameters'].update(
        port='/dev/test_only', baudrate=921600, debug_raw_frame=True,
    )
    modified['config'].update(qos_depth=42, heartbeat_interval_ms=500)
    modified['messages'][0].update(
        sub_topic='renamed/command', ros_msg='std_msgs/msg/Int32', notes='test note',
    )
    assert codegen.calculate_protocol_hash(protocol) == codegen.calculate_protocol_hash(modified)


@pytest.mark.parametrize('field, value', [
    ('id', 0x42), ('direction', 'rx'), ('reliable', True),
])
def test_protocol_hash_changes_with_wire_contract(protocol, field, value):
    modified = copy.deepcopy(protocol)
    modified['messages'][0][field] = value
    assert codegen.calculate_protocol_hash(protocol) != codegen.calculate_protocol_hash(modified)


def test_protocol_hash_changes_with_field_type(protocol):
    modified = copy.deepcopy(protocol)
    modified['messages'][0]['fields'][0]['type'] = 'u16'
    assert codegen.calculate_protocol_hash(protocol) != codegen.calculate_protocol_hash(modified)


def test_protocol_hash_resolves_type_aliases(protocol):
    expanded = copy.deepcopy(protocol)
    for message in expanded['messages']:
        for field in message['fields']:
            field['type'] = expanded['type_mappings'].get(field['type'], field['type'])
    assert codegen.calculate_protocol_hash(protocol) == codegen.calculate_protocol_hash(expanded)


@pytest.mark.parametrize('path, invalid_value', [
    (('config', 'checksum'), 'MD5'),
    (('config', 'enable_heartbeat'), False),
    (('config', 'heartbeat_timeout_ms'), 0),
    (('messages', 0, 'name'), 'ACK'),
    (('messages', 0, 'id'), 0xFD),
    (('messages', 0, 'debug_log_mode'), 'on_change'),
    (('messages', 0, 'fields'), []),
    (('messages', 0, 'fields', 0, 'proto'), '__reserved'),
    (('messages', 0, 'fields', 0, 'type'), 'invalid_type'),
])
def test_codegen_rejects_invalid_protocol_input(protocol, tmp_path, path, invalid_value):
    target = protocol
    for key in path[:-1]:
        target = target[key]
    target[path[-1]] = invalid_value
    input_path = tmp_path / 'invalid.yaml'
    input_path.write_text(yaml.safe_dump(protocol), encoding='utf-8')
    result = subprocess.run(
        [sys.executable, str(REPO_ROOT / 'scripts/codegen.py'), str(input_path), str(tmp_path)],
        capture_output=True, text=True,
    )
    assert result.returncode != 0
    assert result.stderr or result.stdout
