from strictdoc.core.project_config import ProjectConfig


def create_config():
    return ProjectConfig(
        project_title="Kandra",
        project_features=["TABLE_SCREEN", "TRACEABILITY_SCREEN", "DEEP_TRACEABILITY_SCREEN", "TRACEABILITY_MATRIX_SCREEN", "REQUIREMENT_TO_SOURCE_TRACEABILITY", "PROJECT_STATISTICS_SCREEN"],
        include_doc_paths=["docs/requirements/**"],
        include_source_paths=["ledger/**", "claude/**", "tests/**", "demo/**", "docs/img/**.py", "docs/site/**.sh", "docs/requirements/**.sh", "docs/requirements/**.py", "install.sh", "uninstall.sh"],
    )
