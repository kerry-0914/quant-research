"""Thin CLI; Development is open; OOS modes are unavailable."""
import argparse
from pathlib import Path
import sys

from quant_research.experiments.config import parse_config,OUTPUT_ROOT
from quant_research.experiments.artifacts import safe_root,_regular
from quant_research.experiments.runner import project_directory,preflight,synthetic_policy,run_experiment,ExperimentFailure


def _read_config(path: str,root: Path) -> bytes:
    p=Path(path)
    p=p if p.is_absolute() else root/p
    configs=root/"configs"
    if p.suffix!=".json" or not p.is_relative_to(configs) or p!=p.resolve(strict=True):
        raise PermissionError("Config must be an explicit nonsymlink JSON under project configs")
    safe_root(p.parent)
    if p.stat().st_size>65536: raise ValueError("Configuration exceeds 64 KiB")
    return _regular(p)


def main(argv: list[str] | None=None,*,project_root: Path | None=None) -> int:
    parser=argparse.ArgumentParser(description="Strict synthetic experiments and open Development experiments.")
    parser.add_argument("--config",required=True)
    parser.add_argument("--mode",required=True,choices=("synthetic","development"))
    parser.add_argument("--validate-only",action="store_true")
    args=parser.parse_args(argv)
    root=safe_root(project_root if project_root is not None else project_directory())
    try:
        config=parse_config(_read_config(args.config,root))
        if args.mode!=config.mode: raise PermissionError("CLI/config mode disagreement")
        if config.mode=="development":
            try:
                policy=None
                check=preflight(config,policy,mode=args.mode,project_root=root)
            except (ValueError,OSError) as exc:
                print("BLOCKED: "+str(exc))
                return 3
            if check["status"]!="ready":
                print("BLOCKED: "+check["reason"])
                return 3
            if args.validate_only:
                print("VALID: Development configuration; no market-data or execution IO")
                return 0
        else:
            policy=None
        if args.validate_only:
            safe_root(root/OUTPUT_ROOT)
            print("VALID: configuration schema and synthetic mode; no dataset or output IO")
            return 0
        if config.mode=="synthetic": policy=synthetic_policy(config)
        result=run_experiment(config,policy,project_root=root,mode=args.mode)
        print(result.status.upper()+": "+str(result.path))
        print("HTML reporting: "+result.reporting_status)
        return 0
    except ExperimentFailure as exc:
        print(str(exc),file=sys.stderr)
        return 1
    except (ValueError,OSError) as exc:
        print(type(exc).__name__+": "+str(exc),file=sys.stderr)
        return 2


if __name__=="__main__":
    raise SystemExit(main())
