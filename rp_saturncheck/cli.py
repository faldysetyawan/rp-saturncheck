"""Command-line interface: readiness and liquidity reports."""

import argparse
import json
import sys

from .liquidity import build_snapshot, render_csv, render_html
from .liquidity import render_markdown as render_liquidity_markdown
from .readiness import build_report, render_markdown
from .resolver import NETWORKS
from .rpc import FixtureRpcClient, RpcClient


def _add_common(parser):
    parser.add_argument("--network", choices=sorted(NETWORKS), default="mainnet")
    parser.add_argument("--rpc", default=None,
                        help="JSON-RPC endpoint (default: public endpoint)")
    parser.add_argument("--block", type=int, default=None,
                        help="Pin reads to this block number")
    parser.add_argument("--out", default=None,
                        help="Write JSON report to this path (default: stdout)")
    parser.add_argument("--markdown", default=None,
                        help="Write Markdown report to this path")
    parser.add_argument("--fixture", default=None,
                        help="Replay a recorded fixture instead of live RPC")
    parser.add_argument("--record", default=None,
                        help="Record live RPC responses to this fixture path")


def _open_rpc(args, note):
    if args.fixture:
        rpc = FixtureRpcClient(args.fixture)
        return rpc, rpc.block_number()
    rpc = RpcClient(args.rpc or NETWORKS[args.network]["default_rpc"])
    block = args.block if args.block is not None else rpc.block_number()
    if args.record:
        rpc.start_recording(path=args.record, block=block, note=note)
    return rpc, block


def _write(path, text):
    with open(path, "w", encoding="utf-8") as handle:
        handle.write(text)


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(
        prog="rp-saturncheck",
        description="Read-only Saturn-era Rocket Pool reports: node "
                    "readiness and rETH liquidity snapshots.")
    sub = parser.add_subparsers(dest="command", required=True)

    readiness = sub.add_parser(
        "readiness", help="Build a node readiness report (JSON + Markdown)")
    readiness.add_argument("node", help="Node operator address (0x...)")
    _add_common(readiness)

    liquidity = sub.add_parser(
        "liquidity", help="Build an rETH liquidity snapshot "
                          "(JSON + HTML + CSV + Markdown)")
    liquidity.add_argument("--html", default=None,
                           help="Write the static HTML snapshot to this path")
    liquidity.add_argument("--csv", default=None,
                           help="Write the CSV export to this path")
    _add_common(liquidity)

    args = parser.parse_args(argv)

    if args.command == "readiness":
        note = f"readiness report for {args.node} on {args.network}"
        rpc, block = _open_rpc(args, note)
        report = build_report(rpc, args.network, args.node, block=block)
        if args.record:
            rpc.save_recording(args.record, block, note=note)
        payload = json.dumps(report, indent=2)
        if args.out:
            _write(args.out, payload + "\n")
        else:
            print(payload)
        if args.markdown:
            _write(args.markdown, render_markdown(report))
        return 0

    note = f"rETH liquidity snapshot on {args.network}"
    rpc, block = _open_rpc(args, note)
    snapshot = build_snapshot(rpc, args.network, block=block)
    if args.record:
        rpc.save_recording(args.record, block, note=note)
    payload = json.dumps(snapshot, indent=2)
    if args.out:
        _write(args.out, payload + "\n")
    else:
        print(payload)
    if args.markdown:
        _write(args.markdown, render_liquidity_markdown(snapshot))
    if args.html:
        _write(args.html, render_html(snapshot))
    if args.csv:
        _write(args.csv, render_csv(snapshot))
    return 0


if __name__ == "__main__":
    sys.exit(main())
