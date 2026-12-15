"""Command line interface: ``gleif-openapi``."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from . import __version__
from .pipeline import apply_fixes, dump_spec, load_spec
from .profiles import ProfileError, bundled_profile_names, load_profile
from .registry import all_fixes


def _build(args) -> int:
    profile = load_profile(args.profile, enable=args.enable, disable=args.disable)
    spec = apply_fixes(load_spec(args.input), profile.enabled)
    name = profile.name if not (args.enable or args.disable) else f"{profile.name} (modified)"
    text = dump_spec(spec, name, profile.enabled)
    if args.output == "-":
        sys.stdout.write(text)
    else:
        Path(args.output).parent.mkdir(parents=True, exist_ok=True)
        Path(args.output).write_text(text, encoding="utf-8")
        print(f"Wrote {args.output} ({len(profile.enabled)} fixes, profile {name})", file=sys.stderr)
    return 0


def _build_all(args) -> int:
    out = Path(args.output_dir)
    out.mkdir(parents=True, exist_ok=True)
    spec = load_spec(args.input)
    for name in bundled_profile_names():
        profile = load_profile(name)
        filename = "openapi.yaml" if name == "default" else f"openapi.{name}.yaml"
        (out / filename).write_text(
            dump_spec(apply_fixes(spec, profile.enabled), name, profile.enabled), encoding="utf-8"
        )
        print(f"Wrote {out / filename}", file=sys.stderr)
    return 0


def _list(args) -> int:
    for f in all_fixes():
        requires = f"  (requires: {', '.join(f.requires)})" if f.requires else ""
        print(f"{f.id:<28} {f.category:<13} {f.summary}{requires}")
    return 0


def _profiles(args) -> int:
    for name in bundled_profile_names():
        p = load_profile(name)
        print(f"{name:<16} {len(p.enabled):>2} fixes  {p.description}")
    return 0


def _docs(args) -> int:
    from .docs import render_fixes_markdown

    text = render_fixes_markdown()
    if args.output == "-":
        sys.stdout.write(text)
    else:
        Path(args.output).write_text(text, encoding="utf-8")
        print(f"Wrote {args.output}", file=sys.stderr)
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="gleif-openapi",
        description="Build a corrected OpenAPI specification of the GLEIF API, choosing which fixes to apply.",
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    sub = parser.add_subparsers(dest="command", required=True)

    b = sub.add_parser("build", help="build one specification")
    b.add_argument(
        "-p",
        "--profile",
        default="default",
        help="bundled profile name or path to a profile YAML (default: default)",
    )
    b.add_argument(
        "--enable",
        action="append",
        default=[],
        metavar="FIX",
        help="also apply this fix, category:<name> or all; repeatable",
    )
    b.add_argument(
        "--disable",
        action="append",
        default=[],
        metavar="FIX",
        help="do not apply this fix or category:<name>; repeatable",
    )
    b.add_argument("-i", "--input", help="upstream spec to start from (default: the bundled copy)")
    b.add_argument("-o", "--output", default="-", help="output file, or - for stdout (default)")
    b.set_defaults(func=_build)

    a = sub.add_parser("build-all", help="build every bundled profile into a directory")
    a.add_argument("-i", "--input", help="upstream spec to start from (default: the bundled copy)")
    a.add_argument("-o", "--output-dir", default="dist")
    a.set_defaults(func=_build_all)

    sub.add_parser("list", help="list all fixes").set_defaults(func=_list)
    sub.add_parser("profiles", help="list bundled profiles").set_defaults(func=_profiles)

    d = sub.add_parser("docs", help="write the fix catalogue as Markdown")
    d.add_argument("-o", "--output", default="-")
    d.set_defaults(func=_docs)

    args = parser.parse_args(argv)
    try:
        return args.func(args)
    except ProfileError as e:
        parser.exit(2, f"gleif-openapi: error: {e}\n")


if __name__ == "__main__":
    raise SystemExit(main())
