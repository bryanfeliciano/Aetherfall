# Alpha 0.8 development preview verification

- 40 Python gameplay and HTTP integration tests pass, including all four mythic boss spawn paths, five head targets, phylactery protection, destroyed head checkpoint, bounded Lich summons, finite dragon stock, forge validation and migration, and regional counterplay.
- Node synthetic Gamepad mapping test passes.
- Python and JavaScript syntax checks pass.
- Four native Canvas2D boss fixture previews render using the actual runtime sprites. Development-machine frame averages over five frames: Manticore 11.03 ms, Hydra 9.91 ms, Lich 8.30 ms and Dragon 8.40 ms.
- Live browser, Windows and physical Xbox hardware playtesting remain pending. The prior environment's Chromium launcher lacked its executable. Player confirmed the preceding Alpha 0.7.1 on Windows.

Tests: python -m unittest -v test_game test_simulation; node tools/test_input.js. No user save data was changed.
