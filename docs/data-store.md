# The data store

`~/ledger/data_store.py` knows where each data file is, where it came from, and whether it is still the same. The agents use it by themselves. These are the commands for doing it by hand.

## Add data

```bash
python3 ~/ledger/ledger_add.py experiment --title "24 pots, two light levels" --raw-path ~/Downloads/pots.csv
python3 ~/ledger/data_store.py add ~/Downloads/pots.csv --tier 1 --origin "measured on 4 March, bench 1 and 2" --exp-id E01
```

The first command prints the number of the experiment, here `E01`. The second copies the file or folder into the store, compares the copy with the original and makes it read-only. The original stays where it is.

- `--in-place` registers a file where it is, without a copy. This is for large data. The path must be below your home folder.
- `--move` deletes the original after the copy was checked. It works only for tier 3, and it refuses a file that is registered already or has the content of a tier 1 or 2 file.
- When a file is registered already with other content, `add` stops. It is replaced only with `--decision` and the number of a decision with the effect `corrected`. The old file is kept in `~/shared_data/replaced/`, but not for a file registered with `--in-place`, because there you have overwritten it yourself. Results of the experiment that were registered before become provisional until they are computed again.
- A file can belong to several experiments. Add it again with the other `--exp-id`.
- Links inside a folder are left out, and their names are shown.

**Always give `--exp-id`.** It is the link from the file to the results. Without it a changed file is reported, but no result changes its status.

## Which tier

Ask what happens when the file is lost. Can nobody give it back? Tier 1. Could a company or colleague perhaps still have it? Tier 2. Can it be downloaded again? Tier 3. Can a script make it again? Tier 4, and it stays in the project. When it is not clear, take 1.

## Check

```bash
python3 ~/ledger/data_store.py check           # reads every file and compares the checksum
python3 ~/ledger/data_store.py check --quick   # compares only size and time
```

Both bring the status of the results up to date. The quick check cannot see a change that kept size and time, and it does not clear a change that a full check found.

Nothing checks by itself in the background. The data engineer is told to run the quick check before an analysis. For a full check every Sunday at noon, add this line with `crontab -e`:

```
0 12 * * 0 python3 $HOME/ledger/data_store.py check > $HOME/ledger/last_check.txt
```

## Backup

```bash
mkdir -p /media/disk/kandra        # once, with the disk connected
python3 ~/ledger/data_store.py backup /media/disk/kandra
```

Copies tiers 1 and 2 and the register, and compares each copy with the checksum. It never deletes anything there. A file that no longer has its registered content is not copied, so a good older copy survives. Files that are not registered are not in the backup, and neither are the project folders with scripts and figures, the replaced files and the log of your messages.

## What the guard stops

A hook refuses to write, move or delete registered files and the folders `raw`, `provider` and `external`. It sees the commands of the AI as text. It knows many common ways to delete or overwrite, but not all. A script or program that changes a file from inside is not seen, but the next full check finds the change. When you delete `~/ledger` by hand, the guard is off.
