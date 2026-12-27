# v0.13.23

- Record every FetLife job's completed, error, paused, or failed state in the
  portable private run database. Completed jobs have a durable caught-up date.
- Resolve each scope from its newest run record before showing the resume menu
  or `--jobs`; completed jobs no longer expose older queued entries.
- Treat case, `www`, and trailing-slash variations of FetLife vanity URLs as
  one logical job when displaying the queue.
- Check completion history before `--later` queues a new scan, regardless of
  whether saved media files still exist.
- Add M in the resume menu to mark legacy jobs caught up without browsing,
  after explicit job selection and a typed YES confirmation.
- Add pause choices: P resume, F mark caught up, N next selected job, Q stop
  and keep resumable. Clips4Sale also retains Ctrl+R restart.

The database lives under `private/history` and moves with the tool. Older
FetLife jobs cannot safely be inferred complete from a count of saved files;
use M for jobs you know were fully scanned before this release.
