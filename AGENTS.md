# Working rules for agents

## Long jobs on Richard's PC

Claude and Codex share one processor and one GPU. Richard sets the thread limit for all agent jobs together (12 at the start) and can change it at any time.

* Look first: `python tools/pcshare.py status`.
* Start every job that runs longer than a minute or uses more than two threads through the wrapper, with `--owner claude` or `--owner codex`:
  `python tools/pcshare.py run --owner codex --threads 12 --name peaks -- ./peaks.exe 12`
  Any other model joins in under its own name, for example `--owner gemini`. The wrapper accepts any name, and these rules hold for every owner.
* Ask for the threads the job can use. The wrapper gives the whole limit to an owner who is alone and equal shares when several have jobs. It moves running jobs to fewer or more processors by itself.
* If something is already running outside the wrapper, record it before you start anything: `python tools/pcshare.py claim --owner codex --threads 12 --name peaks --pid PID`.
* A search with its own processor mask, such as `MixedEight.exe`, still counts: claim it, or start it through the wrapper.
* Never end or squeeze another agent's process directly. `pcshare.py stop ID` is for your own jobs, or when Richard asks.
* Every job that uses the GPU needs `--gpu`, also with `claim`. One GPU job runs at a time and the owners take turns, so keep each GPU job under about an hour and start the next part as a new job.
* Change the limits (`limit`, `at`, `forget`, `gpu`) only when Richard asks. The window `pcshare_window.py` shows and changes them too.
* Write jobs so that they can stop and continue: small parts, and finished parts are skipped.
