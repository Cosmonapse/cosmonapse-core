# Official TypeScript SDK — proposed implementation plan

Status: planning; implementation not started. Python reference: ceee0c48d725f8913db12b5f20e3652b6ceea2d6. Working branch: feat/typescript-sdk.

## Mandatory owner rules — applies across conversations

Read this plan before resuming any SDK work, including in a new conversation. These are hard rules, not recommendations, and apply to all work on Cosmonapse organization repositories.

- Actively inspect the existing Python SDK for bugs, protocol inconsistencies, concurrency defects, missing tests and architectural gaps throughout TypeScript development.
- Discuss findings and perform read-only analysis and isolated synthetic reproduction. Distinguish suspected defects from confirmed bugs; keep a separate candidate register. Do not blindly reproduce bugs in TypeScript.
- Obtain explicit owner confirmation before ANY repository mutation or external action, including creating branches, commits, issues, pull requests, applying fixes, changing settings or triggering workflows. Approval for an audit is not approval for a write. Approval for one action does not authorize another.
- Never create GitHub issues or PRs without explicit confirmation. Propose the exact scope and target first. Python fixes should be separate from the TypeScript implementation and separately approved.
- Never commit directly to main or the default branch, never merge PRs, and never force push or perform destructive operations. Verify repository, default branch and target branch before every approved write; stop on ambiguity.
- If a new conversation lacks context, recover this plan and these rules before proceeding. Do not assume prior approval extends to new actions.

## Goals
First-class general-purpose TypeScript SDK at packages/typescript-sdk alongside Python. Preserve the open Signal protocol and behavioral parity; no breaking Python changes or application-specific dependencies. Target Node.js and compatible Web/Workers runtimes with explicit capability profiles. No mandatory database or model provider.

## Milestones
- [ ] A1 — Audit protocol spec, public exports, implementation, tests, dependencies, runtime constraints and roadmap; produce feature parity matrix.
- [ ] A2 — Package structure, build, exports, type checking, lint and test tooling; review dependencies and licensing.
- [ ] A3 — Signal envelope, validation, IDs, serialization, tracing and protocol guards.
- [ ] A4 — Synapse interface, MemorySynapse, Neurons, Axons, Dendrites and Pathways; lifecycle, dispatch and concurrency tests.
- [ ] A5 — Effectors, Receptors, tool contracts, retries and timeouts; evaluate HTTP/MCP and provider adapters.
- [ ] A6 — Glia policies, permissions and audit behavior.
- [ ] A7 — Align registry storage and Engram contracts; memory adapters; evaluate optional persistence adapters.
- [ ] A8 — Shared Python/TypeScript wire fixtures, behavioral conformance and mixed-language interoperability.
- [ ] A9 — Validate Node.js and Workers profiles; separately validate ChatGPT Sites compatibility in an approved reference application. Document transport and process lifecycle limitations.
- [ ] A10 — Documentation, synthetic examples, compatibility matrix, CI and review preparation; request approval before opening PR.

## Scope decisions
Audit TCP, NATS, Kafka, SQLite, Postgres, CLI, model adapters, Genesis and Prism for parity and runtime-specific support. Distinguish initial release from follow-up milestones; do not silently drop features. Portable core with optional runtime adapters. Package name, versioning, dependency selection and publication remain review decisions. No npm publication without approval. Generic storage adapters may be evaluated separately; no personal workflow or data in this repository.

## Acceptance criteria
Protocol-valid interoperable Signals; shared behavioral tests; documented supported and unsupported features; synthetic workflows pass on supported runtimes; Python tests, ruff and mypy remain green; TypeScript build, lint, types and tests pass. Distinguish executed checks from source review. No live credentials or personal data in tests.

## Git and review safeguards
All implementation commits exclusively on feat/typescript-sdk. Before every write verify repository, current default branch and explicit target ref; stop if target is default or branch state is unexpected. No direct default-branch commits, force pushes, destructive operations, automatic merge or PR creation without explicit owner approval. Follow CONTRIBUTING.md: nontrivial approach agreement (issue before implementation; obtain approval before creating one), focused commits, tests, human-authored issue/PR description and AI-use disclosure. Owner reviews and controls merge. Keep this plan updated on the feature branch.
