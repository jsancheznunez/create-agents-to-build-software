"""Production Django settings. Importing this module reads the real environment.

It fails fast, with a message that never echoes a value, when the environment is invalid.
"""

from incident_reporting.config.env import load_config
from incident_reporting.config.settings_base import build_settings

globals().update(build_settings(load_config()))
