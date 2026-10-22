"""Explicit synthetic experiment configuration and isolated output roots."""
import json
from pathlib import Path
import pytest
from quant_research.experiments.config import parse_config
from quant_research.experiments.runner import synthetic_policy


@pytest.fixture
def config_value():
    root=Path(__file__).resolve().parents[2]
    return json.loads((root/"configs/acceptance/close_sma96_sign_synthetic.json").read_text())


@pytest.fixture
def config(config_value):
    return parse_config(config_value)


@pytest.fixture
def policy(config):
    return synthetic_policy(config)
