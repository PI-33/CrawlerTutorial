# Anthropic Skills Repository Research

Comprehensive analysis of https://github.com/anthropics/skills

---

## 1. Complete Repository Structure

```
anthropics/skills/
├── .claude-plugin/
│   └── marketplace.json          # Plugin marketplace config for Claude Code
├── .gitignore
├── README.md
├── THIRD_PARTY_NOTICES.md
├── spec/
│   └── agent-skills-spec.md      # Points to agentskills.io/specification
├── template/
│   └── SKILL.md                  # Minimal skill template
└── skills/
    ├── algorithmic-art/          # Creative - generative art with p5.js
    ├── brand-guidelines/         # Enterprise - Anthropic brand styling
    ├── canvas-design/            # Creative - visual art in PNG/PDF
    ├── doc-coauthoring/          # Enterprise - collaborative doc writing
    ├── docx/                     # Document - Word file creation/editing
    ├── frontend-design/          # Development - frontend design
    ├── internal-comms/           # Enterprise - internal communications
    ├── mcp-builder/              # Development - MCP server generation
    ├── pdf/                      # Document - PDF creation/editing
    ├── pptx/                     # Document - PowerPoint creation/editing
    ├── skill-creator/            # Meta - creating & evaluating skills
    ├── slack-gif-creator/        # Creative - animated GIFs for Slack
    ├── theme-factory/            # Creative - theme/style toolkit
    ├── web-artifacts-builder/    # Development - React web artifacts
    ├── webapp-testing/           # Development - Playwright web testing
    └── xlsx/                     # Document - Excel file creation/editing
```

**Categories (from marketplace.json):**
- **document-skills plugin**: xlsx, docx, pptx, pdf
- **example-skills plugin**: algorithmic-art, brand-guidelines, canvas-design, doc-coauthoring, frontend-design, internal-comms, mcp-builder, skill-creator, slack-gif-creator, theme-factory, web-artifacts-builder, webapp-testing

---

## 2. Skill-Creator Skill - Full Directory Structure

```
skills/skill-creator/
├── LICENSE.txt
├── SKILL.md                          # Main skill instructions (~500 lines)
├── agents/                           # Subagent instruction files
│   ├── analyzer.md                   # Post-hoc analysis of A/B comparisons
│   ├── comparator.md                 # Blind A/B comparison between outputs
│   └── grader.md                     # Evaluate assertions against outputs
├── assets/
│   └── eval_review.html              # HTML template for eval review UI
├── eval-viewer/
│   ├── generate_review.py            # Generates HTML review from results
│   └── viewer.html                   # Viewer template
├── references/
│   └── schemas.md                    # JSON schemas for evals, grading, etc.
└── scripts/
    ├── __init__.py
    ├── aggregate_benchmark.py        # Aggregate benchmark results
    ├── generate_report.py            # Generate reports
    ├── improve_description.py        # Optimize skill description for triggering
    ├── package_skill.py              # Validate and package skills as .skill files
    ├── quick_validate.py             # Quick validation of skill format
    ├── run_eval.py                   # Run evaluation on skill
    ├── run_loop.py                   # Iterative optimization loop
    └── utils.py                      # Shared utilities
```

---

## 3. SKILL.md Format Specification

### Required YAML Frontmatter

```yaml
---
name: skill-name
description: What this skill does and when to use it. Max 1024 chars.
---
```

**`name` rules:**
- Max 64 characters
- Lowercase letters, numbers, and hyphens only (`a-z`, `0-9`, `-`)
- Must not start or end with a hyphen
- Must not contain consecutive hyphens

**`description` rules:**
- Max 1024 characters
- Must describe what the skill does AND when to use it
- Include specific keywords/phrases that help agents identify relevant tasks
- Make it slightly "pushy" — include trigger contexts broadly

### Optional YAML Frontmatter Fields

```yaml
---
name: my-skill
description: Description of what skill does and when to use it.
license: Complete terms in LICENSE.txt
compatibility: Requires Python 3.10+, network access
metadata:
  author: Your Name
  version: 1.0.0
allowed-tools: Read Write Bash  # Experimental: space-delimited tool list
---
```

### Markdown Body

The body after the frontmatter contains instructions in Markdown. There are no strict structural requirements, but common patterns include:

```markdown
---
name: my-skill
description: ...
---

# Skill Title

Overview paragraph explaining what this skill does.

## Workflow / Quick Start

Step-by-step instructions for using the skill.

## Guidelines / Rules

Constraints and best practices.

## Examples

Input/output examples showing expected behavior.

## Reference

Links to additional resources or reference files.
```

### Three-Level Loading System

1. **Level 1 - Metadata** (YAML frontmatter): Always loaded in context (~100 words). Used for skill discovery/triggering.
2. **Level 2 - SKILL.md body** (Markdown instructions): Loaded when skill triggers. Keep under ~500 lines ideally.
3. **Level 3 - Bundled resources** (scripts/, references/, assets/): Loaded on-demand. Scripts can execute without being loaded into context.

---

## 4. Template SKILL.md (Minimal Starting Point)

```markdown
---
name: template-skill
description: Replace with description of the skill and when Claude should use it.
---

# Insert instructions below
```

---

## 5. Skill Directory Structure Patterns

### Minimal Skill (just instructions)

```
brand-guidelines/
├── LICENSE.txt
└── SKILL.md
```

### Skill with Assets

```
canvas-design/
├── LICENSE.txt
├── SKILL.md
└── canvas-fonts/           # Font files used for output
    ├── Poppins-Regular.ttf
    ├── Lora-Regular.ttf
    └── ...
```

### Skill with Templates

```
algorithmic-art/
├── LICENSE.txt
├── SKILL.md
└── templates/
    ├── generator_template.js
    └── viewer.html
```

### Skill with Scripts

```
webapp-testing/
├── LICENSE.txt
├── SKILL.md
├── examples/
│   ├── console_logging.py
│   ├── element_discovery.py
│   └── static_html_automation.py
└── scripts/
    └── with_server.py
```

### Skill with Scripts + Shell

```
web-artifacts-builder/
├── LICENSE.txt
├── SKILL.md
└── scripts/
    ├── bundle-artifact.sh
    ├── init-artifact.sh
    └── shadcn-components.tar.gz
```

### Skill with Python Package Scripts

```
slack-gif-creator/
├── LICENSE.txt
├── SKILL.md
├── requirements.txt
└── core/
    ├── easing.py
    ├── frame_composer.py
    ├── gif_builder.py
    └── validators.py
```

### Skill with Reference Docs

```
theme-factory/
├── LICENSE.txt
├── SKILL.md
├── theme-showcase.pdf
└── themes/
    ├── arctic-frost.md
    ├── botanical-garden.md
    ├── desert-rose.md
    └── ... (10 theme files)
```

### Complex Skill (skill-creator pattern)

```
skill-creator/
├── LICENSE.txt
├── SKILL.md
├── agents/           # Subagent instructions
│   ├── analyzer.md
│   ├── comparator.md
│   └── grader.md
├── assets/           # UI templates
│   └── eval_review.html
├── eval-viewer/      # Evaluation viewer
│   ├── generate_review.py
│   └── viewer.html
├── references/       # Documentation
│   └── schemas.md
└── scripts/          # Executable utilities
    ├── __init__.py
    ├── aggregate_benchmark.py
    ├── generate_report.py
    ├── improve_description.py
    ├── package_skill.py
    ├── quick_validate.py
    ├── run_eval.py
    ├── run_loop.py
    └── utils.py
```

### Document Skills (most complex)

```
docx/
├── LICENSE.txt
├── SKILL.md
└── scripts/
    ├── __init__.py
    ├── accept_changes.py
    ├── comment.py
    ├── office/
    │   ├── helpers/
    │   │   ├── __init__.py
    │   │   ├── merge_runs.py
    │   │   └── simplify_redlines.py
    │   ├── pack.py
    │   ├── schemas/         # XML schemas (ISO, ECMA, Microsoft)
    │   │   ├── ISO-IEC29500-4_2016/
    │   │   ├── ecma/
    │   │   ├── mce/
    │   │   └── microsoft/
    │   ├── soffice.py
    │   ├── unpack.py
    │   ├── validate.py
    │   └── validators/
    │       ├── __init__.py
    │       ├── base.py
    │       ├── docx.py
    │       ├── pptx.py
    │       └── redlining.py
    └── templates/
        └── comments.xml
```

---

## 6. Real SKILL.md Examples (Frontmatter Patterns)

### Simple skill (brand-guidelines)
```yaml
---
name: brand-guidelines
description: Applies Anthropic's official brand colors and typography to any sort of artifact that may benefit from having Anthropic's look-and-feel. Use it when brand colors or style guidelines, visual formatting, or company design standards apply.
license: Complete terms in LICENSE.txt
---
```

### Technical skill (webapp-testing)
```yaml
---
name: webapp-testing
description: Toolkit for interacting with and testing local web applications using Playwright. Supports verifying frontend functionality, debugging UI behavior, capturing browser screenshots, and viewing browser logs.
license: Complete terms in LICENSE.txt
---
```

### Creative skill (algorithmic-art)
```yaml
---
name: algorithmic-art
description: Creating algorithmic art using p5.js with seeded randomness and interactive parameter exploration. Use this when users request creating art using code, generative art, algorithmic art, flow fields, or particle systems. Create original algorithmic art rather than copying existing artists' work to avoid copyright violations.
license: Complete terms in LICENSE.txt
---
```

### Meta skill (skill-creator)
```yaml
---
name: skill-creator
description: Create new skills, modify and improve existing skills, and measure skill performance. Use when users want to create a skill from scratch, update or optimize an existing skill, run evals to test a skill, benchmark skill performance with variance analysis, or optimize a skill's description for better triggering accuracy.
---
```

### Workflow skill (doc-coauthoring)
```yaml
---
name: doc-coauthoring
description: Guide users through a structured workflow for co-authoring documentation. Use when user wants to write documentation, proposals, technical specs, decision docs, or similar structured content. This workflow helps users efficiently transfer context, refine content through iteration, and verify the doc works for readers. Trigger when user mentions writing docs, creating proposals, drafting specs, or similar documentation tasks.
---
```

---

## 7. How Scripts Are Organized

### Convention
- **`scripts/`** — Executable code for deterministic/repetitive tasks. Can be Python or shell scripts.
- **`references/`** — Documentation loaded into context as needed. Markdown files.
- **`assets/`** — Files used in output (templates, icons, fonts, HTML templates).
- **`agents/`** — Instructions for specialized subagents (used by skill-creator).
- **`core/`** — Core library modules (used by slack-gif-creator instead of scripts/).
- **`templates/`** — Template files (XML, HTML, JS) used during output generation.
- **`themes/`** — Domain-specific reference files (used by theme-factory).
- **`examples/`** — Example scripts showing usage patterns (used by webapp-testing).

### Script Best Practices (from skill-creator)
- Scripts should be runnable without loading into context (black-box execution)
- Include `--help` support so the agent can discover usage
- SKILL.md should reference scripts with guidance on when/how to use them
- Use `__init__.py` for Python packages that need to be importable
- Keep scripts focused on single tasks

---

## 8. Marketplace Configuration

The `.claude-plugin/marketplace.json` file defines how skills are packaged for Claude Code:

```json
{
  "name": "anthropic-agent-skills",
  "owner": {
    "name": "Keith Lazuka",
    "email": "klazuka@anthropic.com"
  },
  "metadata": {
    "description": "Anthropic example skills",
    "version": "1.0.0"
  },
  "plugins": [
    {
      "name": "document-skills",
      "description": "Collection of document processing suite...",
      "source": "./",
      "strict": false,
      "skills": [
        "./skills/xlsx",
        "./skills/docx",
        "./skills/pptx",
        "./skills/pdf"
      ]
    },
    {
      "name": "example-skills",
      "description": "Collection of example skills...",
      "source": "./",
      "strict": false,
      "skills": [
        "./skills/algorithmic-art",
        "./skills/brand-guidelines",
        "./skills/canvas-design",
        "./skills/doc-coauthoring",
        "./skills/frontend-design",
        "./skills/internal-comms",
        "./skills/mcp-builder",
        "./skills/skill-creator",
        "./skills/slack-gif-creator",
        "./skills/theme-factory",
        "./skills/web-artifacts-builder",
        "./skills/webapp-testing"
      ]
    }
  ]
}
```

---

## 9. Key Design Principles

### From the Skill-Creator SKILL.md

1. **Progressive Disclosure**: Three-level loading (metadata → instructions → resources)
2. **Keep SKILL.md under 500 lines**: If approaching the limit, add hierarchy with clear pointers
3. **Reference files from SKILL.md**: Include guidance on when to read them
4. **Large reference files (>300 lines)**: Include a table of contents
5. **Domain organization**: Organize by variant with Claude reading only the relevant reference
6. **Description is the trigger**: The `description` field is the primary mechanism for skill activation
7. **Make descriptions "pushy"**: Include broad trigger contexts to avoid under-triggering
8. **Imperative form**: Prefer imperative instructions in the SKILL.md body
9. **Theory of mind**: Explain why things are important rather than heavy-handed MUSTs
10. **No malware/exploits**: Skills must not contain malware or surprise the user in intent

### From the Agent Skills Specification (agentskills.io)

- Skills are an **open standard** supported by 27+ AI agents (Claude Code, Cursor, Codex, Gemini CLI, GitHub Copilot, etc.)
- The format is designed for **cross-platform compatibility**
- Skills can be **packaged as `.skill` files** for distribution
- The standard was published by Anthropic in December 2025

---

## 10. Skill-Creator Evaluation System

The skill-creator includes a complete evaluation framework:

### Eval JSON Schema
```json
{
  "skill_name": "example-skill",
  "evals": [
    {
      "id": 1,
      "prompt": "User's task prompt",
      "expected_output": "Description of expected result",
      "files": ["evals/files/sample1.pdf"],
      "expectations": [
        "The output includes X",
        "The skill used script Y"
      ]
    }
  ]
}
```

### Workflow
1. Draft the skill
2. Create test prompts (2-3 realistic user queries)
3. Run test cases (with-skill AND baseline in parallel)
4. Grade results using the grader agent
5. Review with user via HTML eval viewer
6. Iterate on the skill based on feedback
7. Run description optimization loop
8. Package as `.skill` file

### Description Optimization
```bash
python -m scripts.run_loop \
  --eval-set <path-to-trigger-eval.json> \
  --skill-path <path-to-skill> \
  --model <model-id> \
  --max-iterations 5 \
  --verbose
```

Uses 60/40 train/test split, 3 runs per query for reliable trigger rates, extended thinking for improvements.
