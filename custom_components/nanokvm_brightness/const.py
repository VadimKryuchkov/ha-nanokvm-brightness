"""Constants for the NanoKVM Desk Brightness integration."""

from __future__ import annotations

from typing import Final

DOMAIN: Final = "nanokvm_brightness"

CONF_HOST: Final = "host"
CONF_PORT: Final = "port"
CONF_TOKEN: Final = "token"
CONF_GAMMA: Final = "gamma"
CONF_SCAN_INTERVAL: Final = "scan_interval"

DEFAULT_PORT: Final = 8099
DEFAULT_SCAN_INTERVAL: Final = 30
DEFAULT_GAMMA: Final = True
MIN_SCAN_INTERVAL: Final = 5
MAX_SCAN_INTERVAL: Final = 600

# The bridge is a shared-secret HTTP endpoint, keep the timeout short so a dead
# device shows up as "unavailable" instead of freezing the poller.
REQUEST_TIMEOUT: Final = 10

# What the NanoKVM app calls 100 % brightness, used by turn_on without a level.
DEFAULT_ON_LEVEL: Final = 51
