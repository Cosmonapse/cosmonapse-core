# Python SDK compatibility contracts

Initial contracts are copied from the existing finalization regression suite on main (ceee0c48), independently of candidate SDK tests. The same contracts run against the pinned published release and candidate in isolated jobs. Run from the repository root with `python -m pytest compatibility/python` after installing the desired SDK and pytest.

These tests protect documented behavior, not every historical bug. Changes to this directory or the compatibility workflow require explicit maintainer review; branch protection must be configured separately. Do not weaken assertions to accommodate a candidate. Document intentional breaking changes and migration plans before changing contracts. Initial scope is dispatch, finalization, lineage, errors, clarification and routing; retry and multi-step completion coverage remain follow-ups.
