---
name: autonomous-improvement
description: >-
  Autonomous continuous improvement and modernization loop for tech blog posts.
  Combines AGY Goal mode, OMC Ralph/Sisyphus loop, and CCG tri-model enhancement
  to systematically raise post quality scores above 90+.
---

# Autonomous Continuous Post Improvement Runbook (AGY + OMC + CCG)

This skill orchestrates autonomous, long-running quality modernization loops across the Jekyll blog post library.

```
┌────────────────────────────────────────────────────────────────────────┐
│                   AGY Orchestrator (/goal mode)                        │
└───────────────────────────────────┬────────────────────────────────────┘
                                    │
                                    ▼
┌────────────────────────────────────────────────────────────────────────┐
│  Phase 1: Discovery & Quality Scoring (validate_post_quality.py)       │
│  - Filter posts with Score < 85 or missing checklists / tables / SVGs  │
└───────────────────────────────────┬────────────────────────────────────┘
                                    │
                                    ▼
┌────────────────────────────────────────────────────────────────────────┐
│  Phase 2: OMC Ralph / Sisyphus Loop Execution                          │
│  - Promise: POSTS_IMPROVED                                             │
│  - Subagent Lanes: Explore -> Writer -> Critic -> Verifier             │
└───────────────────────────────────┬────────────────────────────────────┘
                                    │
         ┌──────────────────────────┼──────────────────────────┐
         ▼                          ▼                          ▼
┌──────────────────┐       ┌──────────────────┐       ┌──────────────────┐
│  Gemini 1M Ctx   │       │  Claude (OMC)    │       │  Codex Rigor     │
│  - Upstream RFCs │       │  - Technical RCA │       │  - AST Code      │
│  - 2026 Updates  │       │  - Mermaid Diags │       │  - Regex & Pytest│
└────────┬─────────┘       └────────┬─────────┘       └────────┬─────────┘
         │                          │                          │
         └──────────────────────────┼──────────────────────────┘
                                    │
                                    ▼
┌────────────────────────────────────────────────────────────────────────┐
│  Phase 3: Verification & Atomic Gate                                   │
│  - check_posts.py + fix_links_unified.py + verify_images_unified.py    │
│  - .venv/bin/pytest scripts/tests/ --cov-fail-under=40                 │
│  - Atomic commit without Co-Authored-By                                │
└────────────────────────────────────────────────────────────────────────┘
```

## Quality Score Criteria

Every improved post MUST satisfy the following thresholds:
| Metric | Target Threshold | Description |
|---|---|---|
| **Content Length** | >= 3,000 chars | Comprehensive technical depth |
| **Tables** | >= 2 tables | Comparison, configuration, or checklist tables |
| **Code Blocks** | >= 1 block | Validated syntax with language tags |
| **Checklist** | >= 1 checklist | Actionable production verification steps |
| **Visual / Mermaid** | >= 1 diagram | Architecture or flow visualization |
| **Front Matter** | Valid | Date (HH >= 09:00), category, English image |
| **No FAQ Section** | 100% compliant | Absolutely NO FAQ or FAQPage schema |

## Step-by-Step Execution Scenario

### 1. AGY Task Initiation
When running autonomous multi-post modernization, recommend or trigger the `/goal` slash command:
```bash
# Scan and identify candidate posts needing improvement
python3 scripts/validate_post_quality.py --all --threshold 85
```

### 2. Multi-Model Enhancement (CCG)
- **Gemini Phase**: Check latest upstream specifications (e.g. CNCF, AWS, Kubernetes, NIST) and replace outdated practices.
- **Claude Phase**: Refactor post structure, add Mermaid architecture diagrams, write in natural professional Korean DevSecOps tone.
- **Codex Phase**: Audit YAML/Python/Bash snippets for syntax validity and modernize CLI commands (e.g. kubectl, terraform, docker).

### 3. Single-Topic Detailed Image & Cover Architecture
- Every single-topic post MUST have an English-only SVG cover at `/assets/images/YYYY-MM-DD-English_Title.svg` that focuses deeply on **1 single topic (`1개 주제 심층 아키텍처`)** rather than generic multi-topic summaries or empty geometric placeholders:
  - **Left Hero Panel**: Topic domain badge, clear 1-topic title & technical subtitle, a **Technical Code/Config/Policy Spec Box** (showing real YAML/JSON/CLI/kernel hook syntax from the post), and **3 Core Control Badges**.
  - **Right Control Tower Panel**:
    1. **Top Card (4-Stage Mechanism & Control-Flow Diagram)**: Concrete step-by-step component boxes (`1 -> 2 -> 3 -> 4`) with directional arrows and a blocked-threat/enforcement callout banner.
    2. **Bottom Card (Quantitative Security & Runtime Impact)**: 2 high-signal quantitative KPIs with technical descriptions.
- **Protected Cover Rules**:
  - Do NOT overwrite the 32 visual baseline canary covers (`TARGET_SVGS` in `scripts/svg_visual_baseline.py`), the 33 spec-driven digest covers (`_data/digest_covers/*.yml`), or the 7 rollup covers (`_data/rollup_covers/*.yml`).
- Run image and SVG compliance verification:
```bash
.venv/bin/python scripts/generate_post_images.py _posts/YYYY-MM-DD-English_Title.md --svg-only
.venv/bin/python scripts/check_svg_quality.py --ci assets/images/
.venv/bin/python scripts/lint_svg_compliance.py --report
.venv/bin/python scripts/check_svg_title_ascii.py
.venv/bin/python scripts/check_svg_size_gate.py --all --strict --baseline scripts/svg_size_gate_baseline.txt
.venv/bin/python scripts/score_cover_honesty.py --all --baseline scripts/cover_honesty_baseline.txt --strict
.venv/bin/python scripts/verify_images_unified.py --all
```

### 4. Zero-Regression Gate, Anti-Boilerplate & Baseline Sync
- Every post's Mermaid diagram and checklist MUST be 100% unique to its single topic (`scripts/check_post_boilerplate.py` forbids duplicate Mermaid blocks or duplicate checklists across `_posts/*.md`).
- Whenever post quality scores change, regenerate `scripts/tests/fixtures/quality_baseline.json`:
```bash
# Run structural, link, and anti-boilerplate validation
.venv/bin/python scripts/check_posts.py
.venv/bin/python scripts/check_post_boilerplate.py --all
.venv/bin/python scripts/fix_links_unified.py --fix
.venv/bin/python scripts/check_kst_midnight.py
.venv/bin/python scripts/regen_quality_baseline.py

# Run unit tests
.venv/bin/pytest scripts/tests/ --cov-fail-under=40
```

### 5. Git Commit Protocol
- Atomic commit per improved batch:
```bash
git add _posts/ assets/images/
git commit -m "perf(posts): improve technical depth, architecture diagrams and quality scores for batch"
```
- **Rule**: Never include `Co-Authored-By: Claude` or unmasked secrets.
