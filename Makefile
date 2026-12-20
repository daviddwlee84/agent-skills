.PHONY: sync sync-check add-vendor kanban add-todo start-todo promote-todo sweep-inbox docs-serve docs-build docs-deploy test-skill test-mkdocs-skill test-source-sync test-vectorbt-skill test-nautilus-trader-skill test-superproject-skill test-living-architecture-skill test-private-context-hub-skill test-catch-up-skill architecture-serve architecture-validate architecture-build architecture-readme marketplace native-marketplace-smoke native-claude-smoke native-codex-smoke lint-frontmatter validate install-hooks

SYSTEM_BASH ?= /bin/bash
TEST_GIT_CONFIG_GLOBAL ?= /dev/null

sync:
	./scripts/sync-vendor.sh

sync-check:
	./scripts/sync-vendor.sh --check

# Offline fixtures with a fake GitHub CLI; requires Python 3 and mikefarah/yq.
test-source-sync:
	python3 -m unittest discover -s scripts/tests -p test_source_sync.py -v

# Usage: make add-vendor SOURCE=owner/repo/path/to/skill
add-vendor:
	./scripts/add-vendor.sh $(SOURCE)

kanban:
	./scripts/todo-kanban.sh

# Validate skills/.claude-plugin/marketplace.json — the catalog manifest
# read by `npx skills@latest add daviddwlee84/agent-skills/skills`.
marketplace:
	./scripts/validate-marketplace.sh

# Exercise both native marketplace loaders in isolated config state. Kept
# separate from `validate` so contributors without either CLI can run the
# portable publish gates.
native-marketplace-smoke: native-claude-smoke native-codex-smoke

native-claude-smoke:
	./scripts/smoke-claude-marketplace.sh
	NATIVE_SMOKE_PLUGIN=quantitative-finance ./scripts/smoke-claude-marketplace.sh

native-codex-smoke:
	./scripts/smoke-codex-marketplace.sh
	NATIVE_SMOKE_PLUGIN=quantitative-finance ./scripts/smoke-codex-marketplace.sh

# YAML-parse every skills/**/SKILL.md frontmatter. A skill whose frontmatter
# does not parse is silently SKIPPED by `npx skills add` (and by Claude Code /
# Cursor), so this gate runs before publishing. Uses yq, PyYAML, or the js
# "yaml" package — whichever is installed.
lint-frontmatter:
	./scripts/lint-frontmatter.sh skills

# Portable publish gates and the set run by the pre-push hook. CI runs these
# plus `native-marketplace-smoke`; both CLI dependencies stay optional locally.
validate:
	./scripts/lint-frontmatter.sh --quiet skills
	./scripts/validate-marketplace.sh
	./scripts/todo-kanban.sh --validate-only

# Symlink scripts/git-hooks/pre-push into .git/hooks so `git push` runs
# `make validate` first. Bypass a single push with `git push --no-verify`.
install-hooks:
	@ln -sf "$$(git rev-parse --show-toplevel)/scripts/git-hooks/pre-push" "$$(git rev-parse --git-dir)/hooks/pre-push"
	@echo "installed: $$(git rev-parse --git-dir)/hooks/pre-push -> scripts/git-hooks/pre-push"

# Convenience wrappers around scripts/add-todo.sh, start-todo.sh, promote-todo.sh, sweep-inbox.sh.
# For full flags use the scripts directly.
# Usage: make add-todo ARGS="--priority P3 --effort M --title 'X' --description 'Y'"
add-todo:
	./scripts/add-todo.sh $(ARGS)

# Usage: make start-todo ARGS="--title 'substring'"   (td bridge; no-op without td)
start-todo:
	./scripts/start-todo.sh $(ARGS)

# Usage: make promote-todo ARGS="--title 'substring' --summary 'shipped summary'"
promote-todo:
	./scripts/promote-todo.sh $(ARGS)

sweep-inbox:
	./scripts/sweep-inbox.sh $(ARGS)

# Docs site: MkDocs Material + mkdocs-llmstxt + mkdocs-copy-to-llm.
# Requires `uv sync --extra docs` once.
docs-serve:
	uv run mkdocs serve

docs-build:
	uv run python scripts/build-docs-site.py

# Manual one-shot deploy (CI handles this on push to main).
docs-deploy: docs-build
	uv run mkdocs gh-deploy --dirty --force

# Test agent-history-hygiene, git-workflow's commit contract, and
# forge-native-dev's GitLab paths (stub glab; needs jq): pytest
# (unit + corpus) + bash exit-code/metadata/message contracts. Requires
# `uv sync --extra dev` once, plus
# `gitleaks` on PATH for the corpus + shell tests (they skip gracefully
# if missing).
test-skill: test-mkdocs-skill
	GIT_CONFIG_GLOBAL=$(TEST_GIT_CONFIG_GLOBAL) uv run --extra dev pytest skills/local/agent-history-hygiene/tests/ -q
	GIT_CONFIG_GLOBAL=$(TEST_GIT_CONFIG_GLOBAL) $(SYSTEM_BASH) skills/local/agent-history-hygiene/tests/test_scan_staged.sh
	GIT_CONFIG_GLOBAL=$(TEST_GIT_CONFIG_GLOBAL) $(SYSTEM_BASH) skills/local/agent-history-hygiene/tests/test_find_session.sh
	GIT_CONFIG_GLOBAL=$(TEST_GIT_CONFIG_GLOBAL) $(SYSTEM_BASH) skills/local/agent-history-hygiene/tests/test_stage_agent_artifacts.sh
	GIT_CONFIG_GLOBAL=$(TEST_GIT_CONFIG_GLOBAL) $(SYSTEM_BASH) skills/local/agent-history-hygiene/tests/test_agent_commit_metadata.sh
	GIT_CONFIG_GLOBAL=$(TEST_GIT_CONFIG_GLOBAL) $(SYSTEM_BASH) skills/local/agent-history-hygiene/tests/test_post_session_finalize.sh
	GIT_CONFIG_GLOBAL=$(TEST_GIT_CONFIG_GLOBAL) $(SYSTEM_BASH) skills/local/git-workflow/tests/test_check_commit_msg.sh
	GIT_CONFIG_GLOBAL=$(TEST_GIT_CONFIG_GLOBAL) $(SYSTEM_BASH) skills/local/forge-native-dev/tests/test_forge_gitlab.sh

# Isolated Zensical scaffold safety and pinned native-export tests.
.PHONY: test-zensical-skill
test-zensical-skill:
	ZENSICAL_INTEGRATION=1 python3 -I -m unittest discover -s skills/local/zensical-site-bootstrap/tests -v

# MkDocs bootstrap behavior: linked worktrees, existing-doc navigation, and
# generated-site strict builds. Uses the docs extra for PyYAML + MkDocs plugins.
test-mkdocs-skill:
	GIT_CONFIG_GLOBAL=$(TEST_GIT_CONFIG_GLOBAL) $(SYSTEM_BASH) skills/local/mkdocs-site-bootstrap/tests/test_init_docs_site.sh
	GIT_CONFIG_GLOBAL=$(TEST_GIT_CONFIG_GLOBAL) $(SYSTEM_BASH) skills/local/mkdocs-site-bootstrap/tests/test_i18n_llmstxt.sh

# Offline VectorBT skill fixtures; no PRO membership or external packages required.
test-vectorbt-skill:
	python3 -m unittest discover -s skills/local/vectorbt/tests -v

# Offline NautilusTrader skill fixtures: local git remotes, fake packages, PyPI JSON.
test-nautilus-trader-skill:
	GIT_CONFIG_GLOBAL=$(TEST_GIT_CONFIG_GLOBAL) python3 -m unittest discover -s skills/local/nautilus-trader/tests -v

# Offline superproject-workspace fixtures: throwaway local superprojects and bare remotes.
test-superproject-skill:
	GIT_CONFIG_GLOBAL=$(TEST_GIT_CONFIG_GLOBAL) python3 -m unittest discover -s skills/local/superproject-workspace/tests -v

# Offline catch-up sweep fixtures: throwaway repos and stub CLIs.
test-catch-up-skill:
	GIT_CONFIG_GLOBAL=$(TEST_GIT_CONFIG_GLOBAL) python3 -m unittest discover -s skills/local/catch-up/tests -v

# Offline private-context-hub fixtures (catalog cases need uv for jsonschema).
test-private-context-hub-skill:
	GIT_CONFIG_GLOBAL=$(TEST_GIT_CONFIG_GLOBAL) python3 -m unittest discover -s skills/local/private-context-hub/tests -v

# Offline living-architecture fixtures: throwaway git repos, no LikeC4 needed.
test-living-architecture-skill:
	GIT_CONFIG_GLOBAL=$(TEST_GIT_CONFIG_GLOBAL) python3 -m unittest discover -s skills/local/living-architecture/tests -v

# This repo's own LikeC4 model (architecture/). Needs Node >= 22.23.3.
# Pages serves the docs site at /agent-skills/, the viewer at /agent-skills/architecture/;
# hash history keeps deep links working (Pages only serves the root 404.html).
LIKEC4 ?= npx -y likec4@1.61.1
ARCH_AUDIT = python3 skills/local/living-architecture/scripts/arch_audit.py --model architecture \
	--expect 'skills/*' --expect '.github/workflows/*'
ARCH_BASE ?= /agent-skills/architecture/

architecture-serve:
	$(LIKEC4) start architecture

architecture-validate:
	$(LIKEC4) validate architecture
	$(ARCH_AUDIT)
	$(LIKEC4) export markdown architecture
	git diff --exit-code -- architecture/README.md || { echo "architecture/README.md is stale: run make architecture-readme and commit" >&2; exit 1; }

architecture-build:
	$(LIKEC4) build architecture --use-hash-history --base $(ARCH_BASE) --title 'agent-skills architecture' -o site/architecture

architecture-readme:
	$(LIKEC4) export markdown architecture
