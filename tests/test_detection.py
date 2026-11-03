import pytest
from src import config
from src.pipeline import run, SourceError


def test_missing_video_raises():
    with pytest.raises(SourceError):
        next(run("does_not_exist.mp4", 1, 0.3, config.DEFAULTS))


def test_config_validation():
    assert config.validate({})["conf"] == 0.35
    for bad in ({"conf": 2}, {"op_start": "25:00"}, {"store_video": True}, {"dwell": 0}):
        with pytest.raises(ValueError):
            config.validate(bad)
