"""Five approved university dashboard themes with persistent local preferences."""
import json
from pathlib import Path

SETTINGS_FILE = Path(__file__).with_name('theme_preferences.json')
PRESETS = {
    'SR University Blue': {'nav':'#244881','accent':'#0B7775','background':'#FFFFFF','cards':'#EFF6FF','text':'#17324B','mode':'Light'},
    'Campus Teal': {'nav':'#125C63','accent':'#078A83','background':'#F6FBFB','cards':'#E4F4F3','text':'#183B42','mode':'Light'},
    'Executive Slate': {'nav':'#293B52','accent':'#3975B7','background':'#F7F9FC','cards':'#E8EEF5','text':'#243247','mode':'Light'},
    'Classic Maroon': {'nav':'#723C50','accent':'#AE6C7F','background':'#FFF9FA','cards':'#F6E9EE','text':'#422936','mode':'Light'},
    'Midnight Dark': {'nav':'#142443','accent':'#39BFC3','background':'#0C1626','cards':'#18283F','text':'#ECF4FF','mode':'Dark'},
}
DEFAULT_NAME = 'SR University Blue'

def load_theme_name():
    """Read a saved approved theme, reverting old custom values to the default.

    >>> 'SR University Blue' in PRESETS
    True
    """
    try:
        saved=json.loads(SETTINGS_FILE.read_text(encoding='utf-8'))
        if isinstance(saved,dict):
            name=saved.get('name')
            if name in PRESETS:
                return name
            # Compatible with the prior version's saved full-palette format.
            for label,palette in PRESETS.items():
                if all(saved.get(k) == v for k,v in palette.items()):
                    return label
    except (OSError, ValueError, TypeError):
        pass
    return DEFAULT_NAME

def load_theme():
    return dict(PRESETS[load_theme_name()])

def save_theme(name):
    """Only allow one of the five preset names.

    >>> save_theme.__name__
    'save_theme'
    """
    if name not in PRESETS:
        raise ValueError('Select one of the five approved themes.')
    SETTINGS_FILE.write_text(json.dumps({'name':name},indent=2),encoding='utf-8')
    return dict(PRESETS[name])

def contrasting_text(color):
    """Use contrasting text on the navigation bar and metric cards.

    >>> contrasting_text('#FFFFFF')
    '#13263D'
    >>> contrasting_text('#000000')
    '#FFFFFF'
    """
    r,g,b=(int(color[i:i+2],16) for i in (1,3,5))
    brightness=(r*299+g*587+b*114)/1000
    return '#13263D' if brightness>160 else '#FFFFFF'
