"""One source of truth for the register columns and status words.

@relation(R-REG-4, R-REG-7, scope=file)
"""

RESULTS = ["result_id", "ts", "project", "line", "claim", "source", "exp_ids", "definition_id", "script_path",
           "figure_paths", "doc_path", "status", "builds_on", "contradicts", "critical_open",
           "criterion_decision_id", "review_path", "review_model", "same_model_review", "origin_id", "notes"]
DECISIONS = ["decision_id", "date", "decided_by", "quote", "source_file", "source_line", "scope", "affects_findings",
             "affects_samples", "affects_outcomes", "effect", "still_holds", "notes", "applies_to"]
EXPERIMENTS = ["exp_id", "title", "date", "n_bio", "n_tech", "raw_path", "sample_sheet_path", "sample_sheet_state",
               "excluded_samples", "exclusion_decision", "validity", "caveats", "source_files", "prov", "pi_confirmed_on", "notes"]
OUTPUTS = ["output_id", "type", "title", "file", "date", "status", "cites_findings", "cites_text", "extraction", "notes"]
CATALOGUE = ["path", "tier", "exp_id", "origin", "bytes", "mtime", "sha256", "added", "decision_id", "notes"]
CAPTURED = ["ts", "session", "cwd", "project", "tool", "path"]
PROMPTS = ["ts", "session", "cwd", "prompt"]

# worst first: effective status = the earliest in this list among all that apply
ORDER = ["withdrawn", "not_reproduced", "superseded", "rejected", "broken-link", "provisional", "no-source", "loose",
         "critic_accepted", "bench_confirmed"]
RESULT_STATUS = set(ORDER) - {"broken-link"}          # broken-link is computed, never written
AT_RISK_BELOW = "critic_accepted"                     # an output citing anything worse than this is at risk
DECISION_EFFECTS = {"definition", "excluded", "withdrawn", "provisional", "corrected", "bench_confirmed",
                    "not_reproduced", "expectation", "info", "premise-open"}
WORDS = {"withdrawn": "withdrawn", "not_reproduced": "not reproduced", "superseded": "superseded",
         "rejected": "rejected by the critic",
         "broken-link": "script or input missing", "provisional": "provisional", "no-source": "no source",
         "loose": "not reviewed", "critic_accepted": "critic-reviewed", "bench_confirmed": "confirmed at the bench"}


def rank(s):
    return ORDER.index(s) if s in ORDER else ORDER.index("loose")      # unknown/empty status counts as not reviewed


def worse(a, b):
    """Return the worse of two statuses."""
    return a if rank(a) <= rank(b) else b


def at_risk(status):
    return rank(status) < ORDER.index(AT_RISK_BELOW)
