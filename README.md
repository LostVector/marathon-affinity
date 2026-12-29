# Marathon affinity watcher

This experimental Windows utility looks for a single Marathon thread whose CPU affinity mask is narrower than the game's process mask. On hybrid CPUs, the watcher can move that thread to the fastest CPU class Windows reports. On single-class CPUs, it reports the match in observation mode.

**Live-tested on one Lenovo Legion Go 2 with a Ryzen Z2 Extreme.** Intel-style CPU layouts passed simulation only. There is no confirmed performance result for Intel hardware.

## Quick start

Use Windows 11 with 64-bit Python 3.10 or newer. The watcher uses the Python standard library and Windows APIs. It needs no extra packages or drivers.

1. [Download the source ZIP](https://github.com/LostVector/marathon-affinity/archive/refs/heads/main.zip) and extract it into a trusted, writable folder.
2. Open PowerShell in the folder containing `Watch.py`. Preview the logical CPUs the watcher would use.

   ```powershell
   python Watch.py topology
   ```

3. Start the watcher manually and leave the terminal open.

   ```powershell
   python Watch.py
   ```

4. Launch Marathon normally. You can close and reopen the game while the watcher stays running. It does not start automatically at sign-in.

Check `watch.status` for the latest message or `Marathon-watch.log` for the history. A **Verified thread** entry means the watcher read back the new affinity. A scanning message means it is still looking for a qualifying thread. You can follow the log in a second PowerShell window.

```powershell
Get-Content .\Marathon-watch.log -Tail 10 -Wait
```

Use one copy of the watcher at a time. If Windows requires elevation, review the source before running PowerShell as administrator. Follow the game's rules. If anti-cheat blocks access, stop and leave protections enabled.

## Pause, stop, or undo

| Goal | Action |
| --- | --- |
| Pause or resume detection | Open `Watcher-controls.cmd` and press P or R. |
| Stop monitoring | Open `Watcher-controls.cmd` and press S. Restart with `python Watch.py`. |
| Restore the original affinity during play | Run `python Watch.py undo` in another PowerShell window in the same folder. This also pauses detection. |
| Clear the session change | Exit Marathon. The thread and its affinity end with the game. |

Pausing or stopping leaves an existing change in place. Keep `Marathon-session.json` until the game closes so undo can verify the saved thread and restore its original mask. The watcher applies at most one change per detected session while it stays running.

## How detection works

Windows represents the logical CPUs a thread may run on as a bit mask. Across five launches on the same handheld, one busy thread's original mask had the same numeric value as its thread ID. The ID changed across launches. We have not established why the values matched or whether the thread handles simulation.

The watcher checks about once a second from launch. One thread must have a nonempty strict subset of the process affinity mask, and it must remain the only match with the same mask for at least six seconds. Missing, ambiguous, or changed matches restart the check. Detection uses affinity masks without comparing the mask to the thread ID or sampling CPU usage.

Before applying, the watcher checks the process and thread identities, CPU layout, and current affinity. It saves the original mask and verifies the new one. It does not change priority, power limits, voltage, GPU clocks, or game files.

## Compatibility and validation

The watcher reads [Windows CPU Sets](https://learn.microsoft.com/en-us/windows/win32/api/winnt/ns-winnt-system_cpu_set_information) and selects all logical CPUs in the highest reported `EfficiencyClass`, including sibling threads. Windows chooses among those CPUs. The script does not rank individual cores by clock speed.

- **Supported layout:** one Windows processor group. If Windows reports a single efficiency class, the watcher continues scanning and logs the matching thread and its mask. It also reports matches without applying changes when the game process already has restricted affinity or the matching thread is already confined to the fastest class.
- **Live verification:** the published standalone watcher detected logical CPUs 0 through 5 on the Z2 Extreme. On the fifth observed launch, it detected Marathon immediately and verified the matching thread's new affinity about two minutes later. A separate Windows query confirmed the result. Earlier sessions used development versions.
- **Simulation:** tests cover Intel-style hybrid layouts, nonconsecutive CPU numbers, wide masks, missing samples, thread identity changes, pause and resume, and repeated launches. Run `python test_watch.py` from the repository folder.
- **Limits:** the live test confirmed placement. It did not establish a repeatable FPS gain. The heuristic could miss a thread or select the wrong one on other systems or game versions. Undo the change if performance worsens.

This is an unofficial community project. Anti-cheat compatibility is not guaranteed. Omit personal paths, session files, and private logs from public reports.

[MIT license](LICENSE)
