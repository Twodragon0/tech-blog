#!/usr/bin/env bash
# Vercel "Ignored Build Step": exit 0 skips the build, any other exit builds.
#
# Skip preview builds only when every changed file is developer documentation
# that Jekyll excludes from _site (see `exclude:` in _config.yml). Anything
# else, including blog posts under _posts/ and _drafts/, always builds.
set -u

# Production deployments always build.
[ "${VERCEL_ENV:-}" = "production" ] && exit 1

# Vercel leaves this empty on a branch's first deployment. Comparing against
# HEAD^ then would only see the last commit, so build instead.
base="${VERCEL_GIT_PREVIOUS_SHA:-}"
[ -n "$base" ] || exit 1

# Shallow clones may lack the base commit; build when we cannot compare.
git cat-file -e "${base}^{commit}" 2>/dev/null || exit 1
changed="$(git diff --no-renames --name-only "$base" HEAD)" || exit 1
[ -n "$changed" ] || exit 1

# Root docs listed in _config.yml `exclude:`, Markdown under docs/ and scripts/,
# and GitHub metadata (dot-directories are never published by Jekyll).
skip_re='^((README|AGENTS|CLAUDE|MEMORY|OPENCODE|SECURITY|IMPLEMENTATION_SUMMARY)\.md|docs/.*|scripts/.*\.md|\.github/.*)$'

if printf '%s\n' "$changed" | grep -qvE "$skip_re"; then
  exit 1
fi
echo "vercel-ignore-build: docs-only change, skipping preview build"
exit 0
