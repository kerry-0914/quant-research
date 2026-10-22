"""Task 11B synthetic-only research CLI. No historical mode or trading flags."""
import argparse
from pathlib import Path
import sys

from quant_research.experiments.artifacts import _regular, safe_root
from quant_research.experiments.momentum_config import parse_research_config,synthetic_research_policy
from quant_research.experiments.momentum_runner import project_directory,run_research,ResearchFailure


def main(argv: list[str] | None=None, *, project_root: Path | None=None) -> int:
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config",required=True)
    parser.add_argument("--validate-only",action="store_true")
    args=parser.parse_args(argv)
    root=safe_root(project_root if project_root is not None else project_directory())
    try:
        path=Path(args.config)
        path=path if path.is_absolute() else root/path
        if path.suffix!=".json" or not path.is_relative_to(root/"configs"):
            raise PermissionError("Explicit research config under project configs required")
        if path!=path.resolve(strict=True) or path.stat().st_size>65536:
            raise PermissionError("Regular nonsymlink config <=64 KiB required")
        config=parse_research_config(_regular(path))
        if args.validate_only:
            print("VALID: synthetic-only research plan; no dataset/output access")
            return 0
        result=run_research(config,synthetic_research_policy(config),project_root=root)
        print(result.status.upper()+": "+str(result.path))
        print("STATISTICAL INFERENCE VALIDITY: UNESTABLISHED; ECONOMIC ALPHA VALIDATION: NOT PERFORMED")
        return 0
    except ResearchFailure as exc:
        print(str(exc),file=sys.stderr)
        return 1
    except (ValueError,OSError) as exc:
        print(type(exc).__name__+": "+str(exc),file=sys.stderr)
        return 2


if __name__=="__main__":
    raise SystemExit(main())
