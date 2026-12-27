# Working rules for agents

## Long jobs on Richard's PC

Claude and Codex share one processor and one GPU. Richard sets the thread limit for all agent jobs together (12 at the start) and can change it at any time.

* On the PC use the installed copy, `C:\Python314\python.exe D:\Projects\pcshare\pcshare.py`, called `pcshare.py` below. Do not start jobs with `tools/pcshare.py` of a clone. It can be another version, and all wrappers must follow the same rules.
* Look first: `pcshare.py status`.
* The tool writes to `D:\Projects\.pcshare`. If you may not write there, ask Richard for permission instead of starting a job without it.
* Start every job that runs longer than a minute or uses more than two threads through the wrapper, with `--owner claude` or `--owner codex`:
  `pcshare.py run --owner codex --threads 12 --name peaks -- ./peaks.exe 12`
  Any other model joins in under its own name, for example `--owner gemini`. The wrapper accepts any name, and these rules hold for every owner.
* Ask for the threads the job can use. The wrapper gives the whole limit to an owner who is alone and equal shares when several have jobs. It moves running jobs to fewer or more processors by itself.
* If something is already running outside the wrapper, record it before you start anything: `pcshare.py claim --owner codex --threads 12 --name peaks --pid PID`.
* A search with its own processor mask, such as `MixedEight.exe`, still counts: claim it, or start it through the wrapper.
* Never end or squeeze another agent's process directly. `pcshare.py stop ID` is for your own jobs, or when Richard asks.
* Every job that uses the GPU needs `--gpu`, also with `claim`. One GPU job runs at a time and the owners take turns, so keep each GPU job under about an hour and start the next part as a new job.
* Change the limits (`limit`, `at`, `forget`, `gpu`) only when Richard asks. The window `pcshare_window.py` shows and changes them too.
* Write jobs so that they can stop and continue: small parts, and finished parts are skipped.
* Never edit the files in `D:\Projects\pcshare` directly. Change the tool in the repository `richardms/superperm-search` first, by a pull request. The installed copy is replaced only when Richard agrees, both scripts together.

## Pause, restart and consoles

* All commands, tests and launchers of the tool must be able to see the PC's processes. In Codex use `exec_command` with `sandbox_permissions="require_escalated"`. A status check from inside a sandbox finds no jobs and drops their entries. Their wrappers put them back within seconds, but until then the list is wrong and a second GPU job can start. A claimed job has no wrapper and must be claimed again.
* Respect Richard's restart hold and individual pauses or stops. Before an automatic start check `pcshare.py blocked --owner OWNER --name NAME` with the job's usual owner and name. Exit code 4 means held. Defer the launch, keep its logs and do not retry under another name. A paused or saving wrapper remains registered. Never launch a duplicate.
* Only on Richard's instruction use **Prepare for restart** in the window or `pcshare.py restart prepare`. This blocks new starts, drains checkpoint jobs and cancels queued jobs. Ordinary running jobs require explicit confirmation of possible lost work. Externally claimed jobs need their owners. Wait for **Ready for restart**. The tool leaves Windows running. The hold survives sign-in. **Allow new jobs** or `pcshare.py restart clear` releases only that hold and requires Richard's instruction. Preserve any separate pause files.
* Use the buttons or `pause ID`, `resume ID` and `stop ID` for your managed jobs only. Respect a user pause until Richard asks to resume. **Stop** on a checkpoint job leaves a named hold. **Allow again** or `resume ID` on a held row permits a later launch. Check any interrupted or failed save first. Ordinary paused jobs remain in memory and keep a reserved GPU. **Open console** shows recent output and sends no input.
* For a resumable command add `--checkpoint` before `--` on `run`. Its worker must check for the file named by the environment variable `PCSHARE_REQUEST` between bounded units of work, save and validate its progress, then exit 0 on success or nonzero on error. The wrapper manages this file. The same command must safely resume saved work. A paused checkpoint job releases its allocation. On GPU resume it rejoins the queue with a fresh ID. Look up the current ID in the status. Keep the usual GPU time limit and owner rotation.
* The tool saves a rolling copy of each job's output in `D:\Projects\.pcshare\console`. Keep secrets out of job output. The window opens at Windows sign-in. Closing it does not stop jobs or lift holds.
