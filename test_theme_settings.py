import json
import pytest
import theme_settings as t

def test_exactly_five_approved_themes():
    assert len(t.PRESETS) == 5
    assert t.DEFAULT_NAME in t.PRESETS
    assert all(p['mode'] in ('Light','Dark') for p in t.PRESETS.values())

def test_contrast():
    assert t.contrasting_text('#FFFFFF') == '#13263D'
    assert t.contrasting_text('#000000') == '#FFFFFF'

def test_theme_settings_persist(tmp_path, monkeypatch):
    monkeypatch.setattr(t, 'SETTINGS_FILE', tmp_path / 'prefs.json')
    assert t.load_theme_name() == t.DEFAULT_NAME
    assert t.save_theme('Executive Slate') == t.PRESETS['Executive Slate']
    assert t.load_theme_name() == 'Executive Slate'
    assert t.load_theme() == t.PRESETS['Executive Slate']
    assert json.loads(t.SETTINGS_FILE.read_text()) == {'name':'Executive Slate'}
    t.SETTINGS_FILE.write_text('{not json')
    assert t.load_theme_name() == t.DEFAULT_NAME

def test_custom_theme_rejected(tmp_path, monkeypatch):
    monkeypatch.setattr(t, 'SETTINGS_FILE', tmp_path / 'prefs.json')
    with pytest.raises(ValueError):
        t.save_theme('Custom')
    t.SETTINGS_FILE.write_text(json.dumps({'name':'Custom','nav':'#123456'}))
    assert t.load_theme_name() == t.DEFAULT_NAME
