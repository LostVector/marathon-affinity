# Marathon affinity watcher

An experimental Windows utility for hybrid AMD and Intel processors. It looks for a busy Marathon thread with an unusual CPU restriction and gives it access to the fastest CPU class reported by Windows. It leaves other threads alone.

## Compatibility

Windows CPU Sets report a relative EfficiencyClass for each logical CPU. The watcher selects all logical CPUs in the highest class, including sibling threads. It does not assume an ordering, vendor, core count, or fixed class number. This selects a class, not the fastest individual core.

Use one processor group with at least two distinct classes. The watcher declines unsupported or inconsistent layouts and skips applying changes when the game process already has restricted affinity. There is no fallback to guessing CPU numbers. Check the detected layout without changing settings by running

    python Watch.py topology

Live topology detection was checked on a Legion Go 2 with Ryzen Z2 Extreme. Intel-style layouts were tested with simulated CPU sets only. The game's thread signature and performance impact on Intel remain unknown. Run the included checks with python test_watch.py.

## Run

Use 64-bit Python 3.10 or newer on Windows 11. No third-party packages or drivers are required. Keep the files together in a trusted writable folder. From that folder in PowerShell run

    python Watch.py

Leave the terminal open and start Marathon through Steam. The watcher handles repeated launches until stopped. It does not register at sign-in. Check Marathon-watch.log for a verified match. If Windows requires elevation, use an administrator terminal only after reviewing the source. Respect game and anti-cheat policies. If access is blocked, stop. Do not disable protections.

## Pause, stop or undo

Run Watcher-controls.cmd to pause, resume or stop. Stopping leaves any existing affinity change in place. Exiting Marathon clears it. To pause detection and restore the saved affinity while the game is running, run this in a second terminal in the same folder

    python Watch.py undo

Keep Marathon-session.json until the game closes. Use only one watcher copy. The target is a heuristic and an incorrect match could lower performance or cause stutter.

## How it selects a thread

On one handheld across four sessions, a thread's affinity mask numerically matched its Windows thread ID. No cause or specific thread role has been established. The original mask sometimes excluded every faster core. Other machines and game builds may behave differently.

The watcher polls once per second. It requires one unique matching restricted thread with at least 50% of one logical CPU in each of three successive two-second intervals. It checks process and thread creation times, saves the original mask and verifies the new affinity. It skips ambiguous matches. No injection, game-file changes, memory inspection, voltage adjustments or clock changes are involved.

This is an unofficial community experiment. The underlying watcher was tested on one system. This standalone edition still needs live testing. No performance gain or anti-cheat compatibility is guaranteed. Please omit private logs and user paths from reports.
