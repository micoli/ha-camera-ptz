import pytest
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.pan_tilt_camera.const import DOMAIN


@pytest.fixture(autouse=True)
def auto_enable_custom_integrations(enable_custom_integrations):
    yield


@pytest.fixture
def mock_config_entry():
    return MockConfigEntry(
        domain=DOMAIN,
        title="Test Camera",
        data={
            "host": "192.168.1.100",
            "token": "a26fd13f65c32b91",
            "name": "Test Camera",
        },
        unique_id="192.168.1.100",
    )
