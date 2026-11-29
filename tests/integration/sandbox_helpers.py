"""Shared FlagSync sandbox CLI helpers for live integration tests."""

from __future__ import annotations

import subprocess

SOURCE_KEY = "jv9ivDTKGrvKWsaD82KrkK"
TARGET_KEY = "Rez8y9jXxHiSFghPFGHwUj"


def ensure_payment_v2_empty_all_drift(env: dict[str, str]) -> None:
    """Source segment on, Target segment off — required for non-idempotent segment plans."""
    subprocess.run(
        [
            "flagsmith",
            "-e",
            SOURCE_KEY,
            "flag",
            "update",
            "payment_v2",
            "--segment",
            "flagsync_empty_all",
            "--enable",
            "--yes",
        ],
        env=env,
        capture_output=True,
        check=False,
    )
    subprocess.run(
        [
            "flagsmith",
            "-e",
            TARGET_KEY,
            "flag",
            "update",
            "payment_v2",
            "--segment",
            "flagsync_empty_all",
            "--disable",
            "--yes",
        ],
        env=env,
        capture_output=True,
        check=False,
    )