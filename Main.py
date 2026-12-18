from pathlib import Path

_BASE = Path(__file__).resolve().parent
_PARTS = [
    "01_setup.py",
    "02_world.py",
    "03_ui.py",
    "04_entities.py",
    "05_menus_and_generation.py",
    "06_network_base_client.py",
    "07_server_and_pickups.py",
    "08_screens_and_gameplay.py",
    "09_game_objects.py",
    "10_main_loop.py",
]

for _part in _PARTS:
    _source = (_BASE / _part).read_text(encoding="utf-8")
    exec(compile(_source, str(_BASE / _part), "exec"), globals())
