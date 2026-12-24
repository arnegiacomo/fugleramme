# Tests

- **A test never touches the machine it runs on.** The suite has deleted its developer's release tags, drawn on a real panel and started the Wi-Fi thread on ci, where sudo asks for no password.
  - Every command of an update that changes something goes through `updates._run`, which the tests replace, never `subprocess` directly. The stale `index.lock` and the database copy are changed as files, so a test that reaches them points `REPO_ROOT` or `DEFAULT_DB_PATH` at `tmp_path`.
  - `conftest.py` stubs `service.init_panel` only. `cli` and `giftform` import `init_panel` under their own names, so a test that reaches one of those stubs it there, as `test_hitboxes.py` does.
  - A test that calls `service.run` goes in `test_service.py`, where the autouse `no_wifi_setup` fixture keeps the Wi-Fi thread from starting.
- **Nor does it depend on that machine.** Set `TZ` to a zone that is neither the station's nor yours, switch off git's `commit.gpgsign` and `tag.gpgsign`, put process-wide state back, and never read a gitignored file.
- **A new module-level cache is cleared by an autouse fixture** in `conftest.py`, as `_no_cached_layouts` does, or one test's detector answers the next.
- **Take the fix out and see the new test fail** before calling it a regression test. A bug that depends on the platform is reproduced by setting that platform's default, as `windows_encoding` does, since ci is Linux only.
- **A change for speed or memory moves no pixel.** `tests/expected/` holds the halo and the dither, and is rewritten (`uv run python tests/test_golden.py`) only for a change meant to alter the picture, then looked at. It has no packing, labels or border: for those, draw the same page before and after and compare the pixels. The memory ceilings run on glibc only, so a pass on a Mac says nothing about them.
- **Never test elapsed time**, which fails at random on shared runners. Count the work: folders listed, sprites made, pages drawn.
