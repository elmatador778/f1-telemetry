"""Tests unitaires — telemetry_parser.py"""
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "../dashboard"))

import struct
from telemetry_parser import (
    parse_header, ms_to_str,
    HEADER_FMT, HEADER_SIZE, PACKET_CAR_TELEMETRY,
)

HEADER_SAMPLE = struct.pack(
    "<HBBBBBQfIBB",
    2023, 23, 1, 0, 1, PACKET_CAR_TELEMETRY,
    0xDEADBEEF12345678, 42.5, 1000, 0, 255,
)

def test_parse_header_packet_id():
    hdr = parse_header(HEADER_SAMPLE)
    assert hdr is not None
    assert hdr.packet_id == PACKET_CAR_TELEMETRY

def test_parse_header_rgpd_uid_truncation():
    hdr = parse_header(HEADER_SAMPLE)
    # RGPD : l'UID doit être tronqué à 32 bits
    assert hdr.session_uid == (0xDEADBEEF12345678 & 0xFFFFFFFF)

def test_parse_header_too_short():
    assert parse_header(b"\x00" * 5) is None

def test_ms_to_str_zero():
    assert ms_to_str(0) == "--:--.---"

def test_ms_to_str_lap():
    assert ms_to_str(83_456) == "1:23.456"

def test_ms_to_str_over_minute():
    assert ms_to_str(125_999) == "2:05.999"
