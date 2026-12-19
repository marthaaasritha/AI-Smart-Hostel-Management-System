# Smart Hostel 5.5 — Five Professional Themes

## Run in VS Code

Open this `hostel_dashboard_interactive` folder in VS Code.

```powershell
& "C:\Users\HP\Downloads\hostel_dashboard_interactive_updated\.venv\Scripts\python.exe" -m pip install -r requirements.txt
& "C:\Users\HP\Downloads\hostel_dashboard_interactive_updated\.venv\Scripts\python.exe" -m streamlit run dashboard.py
```

Open http://localhost:8501.

## Themes

The **🎨 THEME** dropdown in the SR University navigation bar contains **exactly five** professional choices: SR University Blue (default), Campus Teal, Executive Slate, Classic Maroon, and Midnight Dark. Choose a theme and click **Apply theme**. The selection is saved to `theme_preferences.json` and reused on restart. Custom colors, color pickers, and separate display-mode controls have been removed.

The dashboard keeps its same-tab navigation and all existing management modules. Theme preferences do not affect SQLite data. Back up and copy your previous `hostel.db` into this folder if you need your earlier students, rooms, payments, complaints, and food-token records.

## Tests

```powershell
python -m pytest -q
```

## Copilot prompting-mode correction (5.6)
- **Zero-shot**: a direct, short answer from current records.
- **Few-shot**: a structured field-based report that simulates an example-guided answer format.
- **Prompt chaining**: visible interpret → retrieve → evaluate → explain stages.
All three modes use the same SQLite data and deterministic room-selection rules; the numerical facts and selected room remain consistent. No external language model is used.
