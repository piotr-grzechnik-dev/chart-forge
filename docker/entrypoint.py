"""Container-only demo convenience; the installed application CLI is unchanged."""

import sys
from pathlib import Path
from tempfile import TemporaryDirectory

from chartforge.cli import main


def container_main(argv=None):
    args = list(sys.argv[1:] if argv is None else argv)
    if args[:1] != ["render"] or "--demo" not in args[1:]:
        return main(args)
    if args.count("--demo") != 1:
        print("chartforge: error: use --demo only once", file=sys.stderr)
        return 2
    args.remove("--demo")
    with TemporaryDirectory(prefix="chartforge-demo-") as temporary:
        source = str(Path(temporary) / "demo.csv")
        status = main(["demo", "--bars", "7200", "--seed", "13", "--out", source])
        if status:
            return status
        return main(["render", source, *args[1:]])


if __name__ == "__main__":
    raise SystemExit(container_main())
