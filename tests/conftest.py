"""Make custom_components/mattress_rotation loadable in the HA test harness."""

import os
import sys
from pathlib import Path

import pytest_homeassistant_custom_component as phcc

sys.path.insert(0, os.path.join(os.path.dirname(phcc.__file__), "testing_config"))
import custom_components  # noqa: E402

custom_components.__path__.append(str(Path(__file__).resolve().parents[1] / "custom_components"))
