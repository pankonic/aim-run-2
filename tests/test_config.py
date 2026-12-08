from aim_run2_pdk.config import load_config


def test_env_overrides_file(tmp_path, monkeypatch):
    f = tmp_path / "c.toml"
    f.write_text('KLAYOUT_EXE = "from_file"\nAIM_PDK_ROOT = "pdk_file"\n')
    monkeypatch.setenv("KLAYOUT_EXE", "from_env")
    monkeypatch.delenv("AIM_PDK_ROOT", raising=False)
    cfg = load_config(f)
    assert cfg["KLAYOUT_EXE"] == "from_env"
    assert cfg["AIM_PDK_ROOT"] == "pdk_file"
