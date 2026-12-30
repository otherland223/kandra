# Adapt it to your subject

1. **`~/ledger/FIELD.md`** is the only file that has to be changed. It holds names and spellings, what counts as an independent replicate, preferred methods, and the confounds that come back in your subject. Every agent reads it first. The examples in it come from an invented greenhouse study. An update never overwrites your copy.
2. **`~/ledger/STANDARDS.md`** has the rules for statistics, figures and claims. An update overwrites it, so change it in your copy of the repository and install again.
3. **Agents** are text files in `claude/agents/`. The first lines name the model and the allowed tools. Change them in the repository and install again. The installer backs up a file that was changed in `~/.claude`.
4. **`~/ledger/config.json`** names the folders that are hidden from other projects, projects that may see everything (`synthesis_projects`), and projects that continue an older one (`linked_projects`). `"greeting": false` switches off the greeting at the start. `cues` adds words of your language to the hooks, as regular expressions. The kinds are `decision`, `expect`, `pushback`, `yes`, `where` and `critic`. A German example: `"cues": {"decision": ["ausschlie(ß|ss)en", "zählt nicht"], "critic": ["erwartet"]}`.

`version_commands` lists programs whose version `env_snapshot.py` should note, for example `["Rscript --version"]`.

One project is one folder directly in your home folder, for example `~/plants_light`, with `data/`, `analysis/`, `findings/` and `reports/`.

After a change of a script or hook run the tests:

```bash
tests/check.sh && tests/all.sh
```
