# v0.13.19

- Correct Clips4Sale relocation destination to `%PRN%\accounts\<studio>@clips4sale`,
  with `%PRN1%` and `M:\p` fallback when no preferred variable is set.
- Recover history-tracked files already placed in preview-side studio folders
  by v0.13.18, along with files still in the flat preview root or DONE folders.
- Ask where to create the accounts repository when the preferred folder is absent.
- Include the accounts repository when checking saved media before `--later`.

Relocation remains opt-in. Every source is hash-verified before copying, the
new copy is hash-verified before the ledger path changes, and the old copy is
sent to the Recycle Bin. Existing target names receive collision suffixes.
