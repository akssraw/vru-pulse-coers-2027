"""Unit tests for open dataset credits manifest and filename helpers."""

from __future__ import annotations

from vru_pulse import data_fetcher


def test_sanitize_filename_removes_file_prefix_only() -> None:
    assert data_fetcher._sanitize_filename("File:Street in Mumbai (01).webm") == "Street_in_Mumbai_01_.webm"
    assert data_fetcher._sanitize_filename("India_traffic.mp4") == "India_traffic.mp4"


def test_write_credits_manifest_outputs_markdown_and_json(tmp_path, monkeypatch) -> None:
    monkeypatch.setattr(data_fetcher, "DATA_DIR", tmp_path)
    monkeypatch.setattr(data_fetcher, "CREDITS_MD_PATH", tmp_path / "DATA_CREDITS.md")

    md_path = data_fetcher.write_credits_manifest(
        csv_credits=[
            {
                "title": "sample_csv",
                "source": "https://example.org/sample.csv",
                "license": "MIT",
                "type": "CSV",
            }
        ],
        video_credits=[
            {
                "filename": "street.webm",
                "size_mb": 4.2,
                "author": "Test Author",
                "license": "CC-BY-SA-4.0",
                "source_url": "https://commons.wikimedia.org/wiki/File:Street.webm",
            }
        ],
        osm_count=6,
    )
    assert md_path.exists()
    content = md_path.read_text(encoding="utf-8")
    assert "OpenStreetMap contributors (ODbL)" in content
    assert "CC-BY-SA-4.0" in content
    assert (tmp_path / "credits.json").exists()
