from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]


def test_motion_trial_count():
    assert len(pd.read_csv(ROOT / "data/processed/motion_trials.csv")) == 10


def test_voice_trial_count():
    assert len(pd.read_csv(ROOT / "data/processed/voice_trials.csv")) == 20


def test_user_trial_count_and_anonymization():
    data = pd.read_csv(ROOT / "data/processed/user_trials.csv")
    assert len(data) == 13
    assert data["participant_id"].is_unique
    assert "name" not in {column.lower() for column in data.columns}
